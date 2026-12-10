"""Replay the two actual Group/R source effects through native and Go consumers."""

import copy
import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

TEST = "e5bad7e350f81f9b83e1e44050b0a2575ce794c97c57c28366d5614b22ba4d9d"
LOCKS = (
    "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e",
    "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161",
    "28c7d33d1ec998f5dc7f6dc0b61e046ef46bb5e00f5c3b3a3bb63505545654c5",
)
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
STAGED = "instruction-verifier-meet.cue"
GROUP = "#InstructionOperandCases"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def once(data, old, new):
    assert data.count(old) == 1, old
    return data.replace(old, new, 1)


def expected(owners, left, right):
    wrap = owners["wrapper"]
    # The independent expected tree is never an adapter input.
    group = owners["group_value"]()
    group["leftOperand"] = wrap(left)
    for key, body in group["cases"].items():
        call = body["parts"][1] if key == "unify" else body
        call["args"] = [wrap(left), wrap(right)]
    return group


def cases(src):
    return (
        ("unchanged", src["GROUP"], src["OPERAND"], "left", "right"),
        ("group-left-to-right", once(src["GROUP"], b'field: "left"', b'field: "right"'), src["OPERAND"], "right", "right"),
        ("r-right-to-left", src["GROUP"], once(src["OPERAND"], b"#InstructionRightField.field", b'"left"'), "left", "left"),
    )


def materialize(driver, native, api, home, src, owners):
    home.mkdir()
    cli = driver["Replay"](native, home / "cli", {}, "native")
    library = driver["Replay"](api, home / "api", {}, "native-api")
    out = {}

    def pair(r, case, phase, owner, root, reverse=False):
        inputs = {"ordinary-input.cue": owner, "unrelated-root.cue": root}
        argv = list(inputs)
        if reverse:
            argv.reverse()
        assert sum(len(v) for v in inputs.values()) <= 65536, (case, phase)
        return r.run(case, phase, [], argv, overrides=inputs)

    for case, group, operand, left, right in cases(src):
        data = pair(library, case, "Right", src["RIGHT"], src["RIGHT_ROOT"])
        assert len(data) == 23 and json.loads(data) == {"field": "right"}
        assert data == pair(cli, case, "Right", src["RIGHT"], src["RIGHT_ROOT"])
        adapter = src["OPERAND_ROOT"] + b"\n#InstructionRightField: " + data
        native_r = pair(library, case, "R", operand, adapter)
        assert len(native_r) <= 65536 and json.loads(native_r) == owners["wrapper"](right)
        assert native_r == pair(cli, case, "R", operand, adapter)
        group_adapter = src["ROOT"] + b"\n#InstructionRightOperand: " + native_r
        group_data = pair(library, case, "Group-forward", group, group_adapter)
        assert len(group_data) <= 65536 and json.loads(group_data) == expected(owners, left, right)
        a = pair(cli, case, "Group-forward", group, group_adapter)
        b = pair(cli, case, "Group-reverse", group, group_adapter, True)
        assert a == b == group_data
        if case == "unchanged":
            assert len(native_r) == 120 and len(group_data) == 4549
        out[case] = group_data  # Import the API bytes, not a matching CLI result.
    assert (cli.count, library.count) == (12, 9)
    return cli.rows + library.rows, out


def policy(r, encode, src, meet, tables, owners, label, operand, group, reverse, left, right):
    tag = label + ("-reverse" if reverse else "-forward")

    def invoke(phase, flags, inputs, *, fixed=False, **checks):
        argv = list(inputs)
        if reverse and not fixed:
            argv.reverse()
        return r.run(tag, phase, flags, argv, overrides=inputs, **checks)

    def gate(name, inputs):
        return invoke(name, ["export", "-e", "#Instruction" + name], inputs)

    orig = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    rf = {"right.cue": src["RIGHT"]}
    ro = rf | {"r.cue": operand}
    providers = ro | {"group.cue": group}
    module = {f"{k.lower()}.cue": src[k] for k in ("MODULE", "TEXT", "FIRST", "STEP")}
    runtime = {"runtime.cue": src["RUNTIME"]}
    core = {"core.cue": src["CORE"]}
    want = expected(owners, left, right)
    assert json.loads(gate("RightField", orig | rf)) == {"field": "right"}
    assert json.loads(gate("RightOperand", orig | ro)) == owners["wrapper"](right)
    assert json.loads(gate("OperandCases", orig | providers)) == want
    invoke("Core", ["export"], {"shape.cue": src["SHAPE"]} | core)
    raw = invoke("Binary-raw", ["export"], {"package.cue": src["PACKAGE"], "binary.cue": src["BINARY"]})
    assert json.loads(raw) == tables
    imported = invoke("Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                      {"data.json": encode(json.loads(raw))}, fixed=True)
    binary = {"binary.cue": imported}
    assert json.loads(gate("BinaryTables", orig | binary)) == tables
    gate("BinaryRuntime", orig | providers | binary | runtime)
    for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
        gate(name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
    inputs = orig | core | providers | runtime | binary | {"unary.cue": src["UNARY"], "text.cue": src["TEXT"]}
    inputs |= {"module.cue": src["MODULE"], "first.cue": src["FIRST"], "step.cue": src["STEP"], "context.cue": src["SELECTOR"]}
    phase = "raw-full"
    if r.lane == "candidate":
        invoke(phase, ["export"], inputs, refuse=ALIAS)
        inputs = {(STAGED if n == "bridge.cue" else n): (meet if n == "bridge.cue" else v) for n, v in inputs.items()}
        phase = "staged-full"
    complete = json.loads(invoke(phase, ["export"], inputs))
    normalized = copy.deepcopy(complete)
    canonical = expected(owners, "left", "right")
    for name, value in want["cases"].items():
        assert complete["cases"][name] == value, (r.lane, tag, name)
        normalized["cases"][name] = canonical["cases"][name]
    parts = normalized["cases"]["binaryRuntime"]["parts"]
    assert (parts[2], parts[4]) == (owners["wrapper"](left), owners["wrapper"](right)), (r.lane, tag)
    parts[2], parts[4] = owners["wrapper"]("left"), owners["wrapper"]("right")
    assert sha(encode(normalized)) == CANONICAL, (r.lane, tag)
    return encode(complete)


def replay(r, encode, src, meet, tables, owners, data):
    for label, raw, operand, left, right in cases(src):
        placed = r.run(label, "Group-import", ["import", "-p", "bootstrap", "-l", GROUP + ":", "--outfile", "-"],
                       ["data.json"], overrides={"data.json": data[label]})
        for reverse in (False, True):
            a = policy(r, encode, src, meet, tables, owners, label + "-live", operand, raw, reverse, left, right)
            b = policy(r, encode, src, meet, tables, owners, label + "-placed", operand, placed, reverse, left, right)
            assert a == b, (r.lane, label, reverse)
    assert r.count == (185 if r.lane == "candidate" else 172), (r.lane, r.count)
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, owners, probe, reviewed, candidate, native, api, out = (Path(p).resolve() for p in sys.argv[1:])
    tools = (reviewed, candidate, native, api)
    assert len(set(tools)) == len(tools) and all(p.is_file() for p in tools)
    assert tuple(sha(p.read_bytes()) for p in (core, tables, owners)) == LOCKS
    test = (root / "spec-export/tests/instruction_operand_cases_native.rs").read_bytes()
    assert sha(test) == TEST
    src = {key: (root / name).read_bytes() for key, name in re.findall(r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 20 and sha(src["BRIDGE"]) == BRIDGE
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert sha(meet) == MEET
    driver = runpy.run_path(str(core))
    expected_tables = runpy.run_path(str(tables))["expected"]()
    expectations = runpy.run_path(str(owners))
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        encode = driver["encoded"]
        lanes = [driver["Replay"](tool, home / lane, {}, lane)
                 for lane, tool in (("reviewed", reviewed), ("candidate", candidate))]
        for r in lanes:
            policy(r, encode, src, meet, expected_tables, expectations, "baseline",
                   src["OPERAND"], src["GROUP"], False, "left", "right")
        rows, data = materialize(driver, native, api, home / "native", src, expectations)
        for r in lanes:
            rows += replay(r, encode, src, meet, expected_tables, expectations, data)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Group native chain: 172 reviewed, 185 candidate, twelve native CLI and nine API calls")


if __name__ == "__main__":
    main()
