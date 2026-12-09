"""Replay the live Go Binary Runtime Cargo contract, not the native chain."""

import copy
import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

SELECTION = "f9d294129ff539339e7887677b497161744012abfebe319965fff89b6e3562fd"


def replace_once(source, needle, value):
    assert source.count(needle) == 1, needle
    return source.replace(needle, value)


def replay(r, src, tables, lib, encode, meet):
    digest, runtime_value, wrapper = lib["digest"], lib["runtime_value"], lib["wrapper"]
    want = runtime_value(tables, "right")
    changed_tables = copy.deepcopy(tables)
    methods = changed_tables["select"]["cases"]
    assert len(methods) == 11
    for method in methods.values():
        assert method["op"] == "text" and method["value"].startswith("runtime::")
        method["value"] = "runtime::changed_" + method["value"].removeprefix("runtime::")
    expected_mutations = []
    for needle, replacement, index, answer in (
        (b"#InstructionOperandCases.leftOperand", encode(wrapper("right")), 2, wrapper("right")),
        (b"#InstructionRightOperand", encode(wrapper("left")), 4, wrapper("left")),
        (b'value: "("', b'value: "["', 1, {"op": "text", "value": "["}),
    ):
        predicted = copy.deepcopy(want)
        predicted["parts"][index] = answer
        expected_mutations.append((replace_once(src["RUNTIME"], needle, replacement), predicted))
    changed_binary = replace_once(src["BINARY"], b"runtime::\\(method)", b"runtime::changed_\\(method)")

    def binary(case, owner, expected):
        sources = {"package.cue": src["PACKAGE"], "binary-owner.cue": owner}
        out = r.run(case, "Binary-raw", ["export"], list(sources), overrides=sources)
        parsed = json.loads(out)
        assert parsed == expected
        wire = {"binary.json": encode(parsed)}  # Rust decoded(raw).to_string(), not raw stdout.
        return {"binary.cue": r.run(case, "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                                    list(wire), overrides=wire)}

    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    right = {"right.cue": src["RIGHT"]}
    operand = right | {"r.cue": src["R"]}
    group = operand | {"group.cue": src["GROUP"]}
    module = {k.lower() + ".cue": src[k] for k in ("MODULE", "TEXT", "FIRST", "STEP")}
    binary_input = binary("setup", src["BINARY"], tables)

    def invoke(case, phase, flags, files, reverse, **checks):
        argv = list(files)
        if reverse:
            argv.reverse()
        return r.run(case, phase, flags, argv, overrides=files, **checks)

    def select(case, helper, files, reverse):
        return invoke(case, helper, ["export", "-e", "#Instruction" + helper], files, reverse)

    def compose(case, owner, selected_binary, expected_tables, expected_runtime, reverse):
        runtime = {"runtime.cue": owner}
        for helper, inputs in (("RightField", right), ("RightOperand", operand), ("OperandCases", group),
                               ("BinaryTables", selected_binary), ("BinaryRuntime", group | selected_binary | runtime)):
            data = select(case, helper, bridge | inputs, reverse)
            if helper == "BinaryTables":
                assert json.loads(data) == expected_tables
            if helper == "BinaryRuntime":
                assert json.loads(data) == expected_runtime
        core = {"core.cue": src["CORE"]}
        invoke(case, "Core", ["export"], {"shape.cue": src["SHAPE"]} | core, reverse)
        for helper in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
            select(case, helper, {"module-shape.cue": src["MODULE_SHAPE"]} | module, reverse)
        files = bridge | {"unary.cue": src["UNARY"]} | {n: module[n] for n in ("text.cue", "first.cue", "step.cue")}
        files |= group | selected_binary | runtime | core | {"module.cue": src["MODULE"], "context.cue": src["SELECTOR"]}
        phase = "raw-full"
        if r.lane == "candidate":
            invoke(case, phase, ["export"], files, reverse, refuse=lib["ALIAS"])
            files = {(lib["STAGED"] if k == "bridge.cue" else k): (meet if k == "bridge.cue" else v) for k, v in files.items()}
            phase = "staged-full"
        value = json.loads(invoke(case, phase, ["export"], files, reverse))
        assert value["cases"]["binaryRuntime"] == expected_runtime
        # Validate the entire unaffected policy against the independent baseline
        # digest; a copy of the current natural export alone is insufficient.
        restored = copy.deepcopy(value)
        restored["cases"]["binaryRuntime"] = want
        assert digest(encode(restored)) == lib["CANONICAL"], (r.lane, case)
        return value

    natural = compose("baseline", src["RUNTIME"], binary_input, tables, want, False)
    renamed_bridge = src["BRIDGE"].replace(b"InstructionBinaryRuntime", b"DifferentRuntime")
    assert renamed_bridge != src["BRIDGE"]
    renamed = src["RUNTIME"]
    for old, new in ((b"InstructionBinaryRuntime", b"DifferentRuntime"), (b"let L =", b"let OtherLeft ="),
                     (b"let R =", b"let OtherRight ="), (b"}, L,", b"}, OtherLeft,"), (b"}, R,", b"}, OtherRight,")):
        renamed = replace_once(renamed, old, new)

    def check_change(value, predicted):
        expected = copy.deepcopy(natural)
        expected["cases"]["binaryRuntime"] = predicted
        assert value == expected

    for reverse in (False, True):
        order = "reverse" if reverse else "forward"
        for repeat in (1, 2):
            case = f"natural-{order}-{repeat}"
            isolated = invoke(
                case, "Runtime-isolated", ["export", "-e", lib["HELPER"]],
                bridge | group | binary_input | {"runtime.cue": src["RUNTIME"]}, reverse)
            assert json.loads(isolated) == want
            assert compose(case, src["RUNTIME"], binary_input, tables, want, reverse) == natural
        files = {"schema.cue": src["SCHEMA"], "unrelated-bridge.cue": renamed_bridge, "unrelated-owner.cue": renamed}
        files |= group | binary_input
        isolated = invoke("renamed-" + order, "DifferentRuntime", ["export", "-e", "#DifferentRuntime"], files, reverse)
        assert json.loads(isolated) == want
        for label, (owner, predicted) in zip(("changed-left", "changed-right", "changed-open"), expected_mutations, strict=True):
            check_change(compose(label + "-" + order, owner, binary_input, tables, predicted, reverse), predicted)
        case = "changed-methods-" + order
        changed_input = binary(case, changed_binary, changed_tables)
        predicted = runtime_value(changed_tables, "right")
        check_change(compose(case, src["RUNTIME"], changed_input, changed_tables, predicted, reverse), predicted)
    assert r.count == 155 + (13 if r.lane == "candidate" else 0), (r.lane, r.count)
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, selection, probe, reviewed, candidate, out = (Path(p).resolve() for p in sys.argv[1:])
    assert reviewed != candidate and reviewed.is_file() and candidate.is_file()
    assert hashlib.sha256(selection.read_bytes()).hexdigest() == SELECTION
    lib = runpy.run_path(str(selection))
    digest = lib["digest"]
    assert digest(core.read_bytes()) == lib["CORE"] and digest(tables.read_bytes()) == lib["TABLES"]
    test = (root / "spec-export/tests/instruction_binary_runtime.rs").read_bytes()
    assert digest(test) == lib["TEST"]
    src = {key: (root / path).read_bytes() for key, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 17 and digest(src["BRIDGE"]) == lib["BRIDGE"]
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert digest(meet) == lib["MEET"]
    driver = runpy.run_path(str(core))
    expected_tables = runpy.run_path(str(tables))["expected"]()
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for lane, cue in (("reviewed", reviewed), ("candidate", candidate)):
            r = driver["Replay"](cue, Path(tmp) / lane, {}, lane)
            rows.extend(replay(r, src, expected_tables, lib, driver["encoded"], meet))
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Live Runtime: 155 reviewed, 168 candidate calls")


if __name__ == "__main__":
    main()
