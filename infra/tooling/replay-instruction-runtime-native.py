"""Replay six native Runtime source effects and the original Go policy tuples."""

import copy
import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

TEST = "8e7c50ded7fe0185a0a5967f3895af98a1fbca875bb3253e5ae23c0b123e4e0a"
GROUP_NATIVE = "1b13e82776479e011dfc839135146a7f9db34c39cbfc56a8b7a6f2ee81e35906"
NAMES = ("binary.cue", "r.cue", "group.cue", "runtime.cue", "right.cue")
HELPERS = ("BinaryTables", "RightOperand", "OperandCases", "BinaryRuntime", "RightField")
RIGHT_DATA = {"field": "right"}
INDEX = b'index:       "index"'
DIFFERENCE = b'difference:       "difference"'
SWAPPED_INDEX = b'difference:       "index"'
SWAPPED_DIFFERENCE = b'index:       "difference"'


def variants(src, tables, once):
    for number, label in enumerate(("unchanged", "open-space", "left-reference", "difference-method",
                                    "swap-keys", "group-field", "r-reference")):
        binary, operand, group, owner = (src[k] for k in ("BINARY", "OPERAND", "GROUP", "OWNER"))
        tab = copy.deepcopy(tables)
        methods = tab["select"]["cases"]
        group_left, runtime_left, right, punctuation = "left", "left", "right", "("
        if number == 1:
            owner = once(owner, b'value: "("', b'value: "( "')
            punctuation = "( "
        elif number == 2:
            owner = once(owner, b"#InstructionOperandCases.leftOperand", b"#InstructionRightOperand")
            runtime_left = "right"
        elif number == 3:
            binary = once(binary, DIFFERENCE, b'difference:       "sum"')
            methods["difference"]["value"] = "runtime::sum"
        elif number == 4:
            binary = once(once(binary, INDEX, SWAPPED_INDEX), DIFFERENCE, SWAPPED_DIFFERENCE)
            assert INDEX not in binary and DIFFERENCE not in binary
            assert binary.count(b"index:       ") == binary.count(b"difference:       ") == 1
            assert once(once(binary, SWAPPED_INDEX, INDEX), SWAPPED_DIFFERENCE, DIFFERENCE) == src["BINARY"]
            methods["index"]["value"] = "runtime::difference"
            methods["difference"]["value"] = "runtime::index"
        elif number == 5:
            group = once(group, b'field: "left"', b'field: "right"')
            group_left = runtime_left = "right"
        elif number == 6:
            operand = once(operand, b"#InstructionRightField.field", b'"left"')
            right = "left"
        yield label, (binary, operand, group, owner), (tab, group_left, runtime_left, right, punctuation)


def runtime_tree(tables, left, right, punctuation, wrap):
    def text(value):
        return {"op": "text", "value": value}

    return {"op": "concat", "parts": [tables["select"], text(punctuation), wrap(left),
                                      text(", "), wrap(right), text(")")]}


def materialize(cli, api, case, src, inputs, want, *, baseline=False):
    binary, operand, group, runtime = inputs

    def pair(r, phase, owner, adapter, reverse=False):
        files = {"unrelated-owner.cue": owner, "other-input.cue": adapter}
        names = list(files)
        if reverse:
            names.reverse()
        assert len(owner) + len(adapter) <= 65536, (case, phase)
        out = r.run(case, phase, [], names, overrides=files)
        assert len(out) <= 65536, (case, phase)
        return out

    def produce(phase, owner, adapter):
        data = pair(api, phase, owner, adapter)
        assert pair(cli, phase, owner, adapter) == data
        return data

    right = produce("Right", src["RIGHT"], src["RIGHT_ROOT"])
    r_data = produce("R", operand, src["OPERAND_ROOT"] + b"\n#InstructionRightField: " + right)
    g_data = produce("Group", group, src["GROUP_ROOT"] + b"\n#InstructionRightOperand: " + r_data)
    # Cargo calls the API package-first for Binary; CLI compares both orders.
    b_data = pair(api, "Binary-package-first", binary, src["PACKAGE"], True)
    assert pair(cli, "Binary-package-first", binary, src["PACKAGE"], True) == b_data
    assert pair(cli, "Binary-owner-first", binary, src["PACKAGE"]) == b_data
    assert tuple(map(json.loads, (b_data, r_data, g_data, right))) == (*want[:3], RIGHT_DATA)
    if baseline:
        return (b_data,)
    # Runtime's adapter order is Binary, Group, R (unlike the Go tuple).
    adapter = (src["ROOT"] + b"\n#InstructionBinaryTables: " + b_data
               + b"\n#InstructionOperandCases: " + g_data + b"\n#InstructionRightOperand: " + r_data)
    out = produce("Runtime-forward", runtime, adapter)
    assert out == pair(cli, "Runtime-reverse", runtime, adapter, True)
    assert json.loads(out) == want[3]
    placed_right = produce("Right-for-import", src["RIGHT"], src["RIGHT_ROOT"])
    assert placed_right == right
    return b_data, r_data, g_data, out, placed_right


def placed(r, label, data):
    out = {}
    for name, helper, blob in zip(NAMES[:len(data)], HELPERS[:len(data)], data, strict=True):
        assert blob
        out[name] = r.run(label, helper + "-import", ["import", "-p", "bootstrap", "-l", "#Instruction" + helper + ":", "--outfile", "-"],
                          ["data.json"], overrides={"data.json": blob})
    return out


def policy(r, src, meet, lib, case, providers, reverse, expected):
    def invoke(phase, flags, files, **checks):
        names = list(files)
        if reverse:
            names.reverse()
        return r.run(case, phase, flags, names, overrides=files, **checks)

    orig = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    for helper, names, target in (
        ("RightField", ("right.cue",), RIGHT_DATA),
        ("RightOperand", ("right.cue", "r.cue"), expected[1]),
        ("OperandCases", ("right.cue", "r.cue", "group.cue"), expected[2]),
        ("BinaryTables", ("binary.cue",), expected[0]),
        ("BinaryRuntime", ("right.cue", "r.cue", "group.cue", "binary.cue", "runtime.cue"), expected[3]),
    ):
        files = orig | {name: providers[name] for name in names}
        got = invoke(helper, ["export", "-e", "#Instruction" + helper], files)
        assert json.loads(got) == target, (r.lane, case, helper)
    core = {"core.cue": src["CORE"]}
    invoke("Core", ["export"], {"shape.cue": src["SHAPE"]} | core)
    module = {k.lower() + ".cue": src[k] for k in ("MODULE", "TEXT", "FIRST", "STEP")}
    for key in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
        invoke(key, ["export", "-e", "#Instruction" + key], {"module-shape.cue": src["MODULE_SHAPE"]} | module)
    assert set(providers) == set(NAMES)
    files = orig | core | {k: providers[k] for k in NAMES} | {"unary.cue": src["UNARY"]}
    files |= {k: module[k] for k in ("text.cue", "module.cue", "first.cue", "step.cue")}
    files["context.cue"] = src["SELECTOR"]
    phase = "raw-full"
    if r.lane == "candidate":
        invoke(phase, ["export"], files, refuse=lib["ALIAS"])
        files = {(lib["STAGED"] if k == "bridge.cue" else k): (meet if k == "bridge.cue" else v) for k, v in files.items()}
        phase = "staged-full"
    return json.loads(invoke(phase, ["export"], files))


def replay(driver, home, pins, native, api, src, meet, tables, owners, lib):
    cli = driver["Replay"](native, home / "native", {}, "native")
    library = driver["Replay"](api, home / "api", {}, "native-api")
    lanes = [driver["Replay"](cue, home / lane, {}, lane) for lane, cue in pins]
    wrap, group_tree = owners["wrapper"], lib["expected"]
    source = list(variants(src, tables, lib["once"]))

    def values(effect):
        binary, group_left, runtime_left, right, punctuation = effect
        return (binary, wrap(right), group_tree(owners, group_left, right),
                runtime_tree(binary, runtime_left, right, punctuation, wrap))

    def live(imported, inputs):
        _, operand, group, runtime = inputs
        return {"binary.cue": imported["binary.cue"], "r.cue": operand, "group.cue": group,
                "runtime.cue": runtime, "right.cue": src["RIGHT"]}

    _, base_inputs, base_effect = source[0]
    baseline_want = values(base_effect)
    baseline_binary = materialize(cli, library, "baseline", src, base_inputs, baseline_want, baseline=True)
    baseline = None
    for r in lanes:
        value = policy(r, src, meet, lib, "baseline", live(placed(r, "baseline", baseline_binary), base_inputs), False, baseline_want)
        assert lib["sha"](driver["encoded"](value)) == lib["CANONICAL"]
        if baseline is None:
            baseline = value
        assert baseline == value
    for case, inputs, effect in source:
        want = values(effect)
        data = materialize(cli, library, case, src, inputs, want)
        predicted = copy.deepcopy(baseline)
        predicted["cases"]["binaryRuntime"] = want[3]
        predicted["cases"].update(want[2]["cases"])
        assert (predicted == baseline) == (case == "unchanged"), case
        for r in lanes:
            selected = placed(r, case, data)
            raw = live(selected, inputs)
            for reverse in (False, True):
                order = "reverse" if reverse else "forward"
                for route, providers in (("live", raw), ("placed", selected)):
                    tag = f"{case}-{route}-{order}"
                    assert policy(r, src, meet, lib, tag, providers, reverse, want) == predicted, (r.lane, tag)
    assert [r.count for r in lanes] == [355, 384] and (cli.count, library.count) == (61, 46)
    return cli.rows + library.rows + [row for r in lanes for row in r.rows]


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, owners, group, probe, reviewed, candidate, native, api, out = (Path(p).resolve() for p in sys.argv[1:])
    assert hashlib.sha256(group.read_bytes()).hexdigest() == GROUP_NATIVE
    lib = runpy.run_path(str(group))
    sha = lib["sha"]
    tools = (reviewed, candidate, native, api)
    assert len(set(tools)) == len(tools) and all(p.is_file() for p in tools)
    assert tuple(sha(p.read_bytes()) for p in (core, tables, owners)) == lib["LOCKS"]
    test = (root / "spec-export/tests/instruction_binary_runtime_native.rs").read_bytes()
    assert sha(test) == TEST
    src = {key: (root / path).read_bytes() for key, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 21 and sha(src["BRIDGE"]) == lib["BRIDGE"]
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert sha(meet) == lib["MEET"]
    driver = runpy.run_path(str(core))
    table = runpy.run_path(str(tables))["expected"]()
    pins = (("reviewed", reviewed), ("candidate", candidate))
    with tempfile.TemporaryDirectory() as tmp:
        rows = replay(driver, Path(tmp), pins, native, api, src, meet, table, runpy.run_path(str(owners)), lib)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Native Runtime source effects: 355 reviewed, 384 candidate, 61 native CLI and 46 API calls")


if __name__ == "__main__":
    main()
