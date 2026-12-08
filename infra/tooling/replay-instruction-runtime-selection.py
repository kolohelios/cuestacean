"""Replay the live-versus-selected Runtime tail of the fixed Cargo test."""

import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

TEST = "57253eb7312b474df95d53dc47c0418b9f3b56a8c808211ab4ffe185be4eab3d"
CORE = "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e"
TABLES = "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161"
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"
CONTEXT = b'package bootstrap\n#InstructionLowering & {cases:{binaryRuntime:{parts:[_,_,_,_,{value:{value:{field:"left"}}},_]}}}\n'
CONTEXT_SHA = "49e275700160be16064b921c87285b05da636fda6b883d8f51e78b15471a3540"
HELPER = "#InstructionBinaryRuntime"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
STAGED = "instruction-verifier-meet.cue"
LEAF_CONFLICT = 'cases.binaryRuntime.parts.4.value.value.field: conflicting values "right" and "left":'
STAGED_CONFLICT = "cases.binaryRuntime: 2 errors in empty disjunction:"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def wrapper(field):
    return {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": field}}}


def runtime_value(tables, field):
    def text(value):
        return {"op": "text", "value": value}

    return {"op": "concat", "parts": [
        tables["select"], text("("), wrapper("left"), text(", "), wrapper(field), text(")"),
    ]}


def replay(driver, lane, cue, home, src, meet, expected_tables, paths):
    r = driver["Replay"](cue, home, {}, lane)
    encode = driver["encoded"]
    raw = r.run("setup", "Binary-raw", ["export"], ["package.cue", "binary-owner.cue"],
                overrides={"package.cue": src["PACKAGE"], "binary-owner.cue": src["BINARY"]})
    assert json.loads(raw) == expected_tables
    binary = r.run("setup", "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                   ["binary.json"], overrides={"binary.json": encode(json.loads(raw))})
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    right = {"right.cue": src["RIGHT"]}
    operand = right | {"r.cue": src["R"]}
    group = operand | {"group.cue": src["GROUP"]}
    module = {f"{name.lower()}.cue": src[name] for name in ("MODULE", "TEXT", "FIRST", "STEP")}
    binary_input = {"binary.cue": binary}
    placed = {}
    for reverse in (False, True):
        order = "reverse" if reverse else "forward"

        def invoke(case, phase, flags, inputs, **checks):
            names = list(inputs)
            if reverse:
                names.reverse()
            return r.run(f"{case}-{order}", phase, flags, names, overrides=inputs, **checks)

        def gate(case, name, inputs):
            return invoke(case, name, ["export", "-e", "#Instruction" + name], inputs)

        raw_runtime = {"runtime.cue": src["RUNTIME"]}
        isolated = gate("select", "BinaryRuntime", bridge | group | binary_input | raw_runtime)
        selected_value = json.loads(isolated)
        expected_runtime = runtime_value(expected_tables, "right")
        assert selected_value == expected_runtime
        placed[order] = f"package bootstrap\n{HELPER}: ".encode() + encode(selected_value) + b"\n"
        selected_runtime = {"runtime.cue": placed[order]}
        for case, provider, context, field, conflict in (
            ("live-forced", raw_runtime, CONTEXT, "left", False),
            ("selected-forced", selected_runtime, CONTEXT, None, True),
            ("live-natural", raw_runtime, src["SELECTOR"], "right", False),
            ("selected-natural", selected_runtime, src["SELECTOR"], "right", False),
        ):
            # Same fail-stop gate order and argv basenames as Probe::full.
            gate(case, "RightField", bridge | right)
            gate(case, "RightOperand", bridge | operand)
            gate(case, "OperandCases", bridge | group)
            tables = gate(case, "BinaryTables", bridge | binary_input)
            assert json.loads(tables) == expected_tables
            runtime = gate(case, "BinaryRuntime", bridge | group | binary_input | provider)
            assert json.loads(runtime) == expected_runtime
            invoke(case, "Core", ["export"], {"shape.cue": src["SHAPE"], "core.cue": src["CORE"]})
            for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
                gate(case, name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
            inputs = bridge | {"unary.cue": src["UNARY"], **{k: module[k] for k in ("text.cue", "first.cue", "step.cue")}}
            inputs |= group | binary_input | provider | {"core.cue": src["CORE"], "module.cue": src["MODULE"], "context.cue": context}
            phase = "raw-full"
            if lane == "candidate":
                invoke(case, phase, ["export"], inputs, refuse=ALIAS)
                inputs = {(STAGED if n == "bridge.cue" else n): (meet if n == "bridge.cue" else data) for n, data in inputs.items()}
                phase = "staged-full"
            if conflict:
                if lane == "reviewed":
                    invoke(case, phase, ["export"], inputs, refuse=LEAF_CONFLICT)
                else:
                    invoke(case, phase, ["export"], inputs, refuse=STAGED_CONFLICT, witness=LEAF_CONFLICT)
                continue
            out = invoke(case, phase, ["export"], inputs)
            value = json.loads(out)
            assert value["cases"]["binaryRuntime"] == runtime_value(expected_tables, field), (lane, order, case)
            for path in paths:
                node = value
                for component in path:
                    node = node[int(component) if isinstance(node, list) else component]
                assert node == wrapper("right"), (lane, order, case, path)
            value["cases"]["binaryRuntime"]["parts"][4] = wrapper("right")
            assert digest(encode(value)) == CANONICAL, (lane, order, case)
    assert r.count == (100 if lane == "candidate" else 92), (lane, r.count)
    return r.rows, placed


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, driver_file, tables_file, probe, reviewed, candidate, out = (Path(v).resolve() for v in sys.argv[1:])
    assert reviewed != candidate and reviewed.is_file() and candidate.is_file()
    assert digest(driver_file.read_bytes()) == CORE and digest(tables_file.read_bytes()) == TABLES
    test = (root / "spec-export/tests/instruction_binary_runtime.rs").read_bytes()
    assert digest(test) == TEST and digest(CONTEXT) == CONTEXT_SHA
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 17 and digest(src["BRIDGE"]) == BRIDGE
    inventory = test.decode().split("const SITES:", 1)[1].split("fn wrapped", 1)[0]
    leaves = re.findall(r'"(/cases/[^"\n]+)"', inventory)
    assert len(leaves) == len(set(leaves)) == 9 and all(p.endswith("/value/value/field") for p in leaves)
    assert leaves[0] == "/cases/binaryRuntime/parts/4/value/value/field"
    paths = [p.split("/")[1:-3] for p in leaves[1:]]
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert digest(meet) == MEET
    driver = runpy.run_path(str(driver_file))
    expected_tables = runpy.run_path(str(tables_file))["expected"]()
    with tempfile.TemporaryDirectory() as temp:
        a, pa = replay(driver, "reviewed", reviewed, Path(temp) / "reviewed", src, meet, expected_tables, paths)
        b, pb = replay(driver, "candidate", candidate, Path(temp) / "candidate", src, meet, expected_tables, paths)
    assert pa["forward"] == pa["reverse"] == pb["forward"] == pb["reverse"]
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": a + b, "selectedRuntimeSha256": digest(pa["forward"])}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Runtime selection replay: 92 reviewed and 100 candidate calls")


if __name__ == "__main__":
    main()
