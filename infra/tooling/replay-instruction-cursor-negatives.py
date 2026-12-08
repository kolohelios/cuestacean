"""Replay malformed Module cursors at the Cargo export and eval boundaries."""

import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

TEST = "d5b65d7c2c5c79e15f5acb815cef004945438c1982d92847351806037199989c"
CORE = "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e"
TABLES = "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161"
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
STAGED = "instruction-verifier-meet.cue"
FIXTURES = (
    ("integer-first", "First", b'{"op":1}', True),
    ("boolean-step", "Step", b'{"op":false}', True),
    ("extra-first", "First", b'{"extra":"forbidden","op":"firstRule"}', True),
    ("extra-step", "Step", b'{"extra":"forbidden","op":"nextRule"}', True),
    ("unknown-first", "First", b'{"op":"unknownEndpoint"}', False),
    ("unknown-step", "Step", b'{"op":"unknownStep"}', False),
)

PROVIDER_ERRORS = {
    "integer-first": "#InstructionModuleFirst.op: conflicting values 1 and string (mismatched types int and string):",
    "extra-first": "#InstructionModuleFirst.extra: field not allowed:",
    "extra-step": "#InstructionModuleStep.extra: field not allowed:",
}
BOOLEAN = {
    "reviewed": "#InstructionModuleStep.op: conflicting values false and string (mismatched types bool and string):",
    "candidate": "#InstructionModuleStep.op: conflicting values string and false (mismatched types string and bool):",
}
FIRST_HEADING = "#InstructionLowering.module.1: 2 errors in empty disjunction:"
FIRST_WITNESS = '#InstructionLowering.module.1.op: conflicting values "text" and "unknownEndpoint":'
STEP_HEADING = '#InstructionLowering.module.2.op: conflicting values "text" and "whileRules":'


def provider_error(lane, label):
    return BOOLEAN[lane] if label == "boolean-step" else PROVIDER_ERRORS[label]


def full_error(lane, label):
    if label == "unknown-first":
        return {"refuse": FIRST_HEADING, "witness": FIRST_WITNESS}
    if label == "unknown-step":
        # This is an enclosing conflict, not a diagnostic naming the bad opcode.
        return {"refuse": STEP_HEADING}
    return {"refuse": provider_error(lane, label)}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def replay(driver, lane, tool, home, src, meet, expected_tables):
    r = driver["Replay"](tool, home, {}, lane)

    def placed(case, name, data):
        return r.run(case, "import-" + name,
                     ["import", "-p", "bootstrap", "-l", "#InstructionModule" + name + ":", "--outfile", "-"],
                     ["data.json"], overrides={"data.json": data})

    canonical = {"first.cue": placed("setup", "First", b'{"op":"firstRule"}'),
                 "step.cue": placed("setup", "Step", b'{"op":"nextRule"}')}
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    core = {"core.cue": src["CORE"]}
    module = {"module.cue": src["MODULE"]}
    text = {"text.cue": src["TEXT"]}
    right = {"right.cue": src["RIGHT"]}
    operand = right | {"operand.cue": src["OPERAND"]}
    group = operand | {"group.cue": src["GROUP"]}
    runtime = {"runtime.cue": src["RUNTIME"]}
    for label, bad_slot, data, stops_early in (*FIXTURES, ("repaired", None, None, False)):
        cursors = canonical if bad_slot is None else canonical | {bad_slot.lower() + ".cue": placed(label, bad_slot, data)}
        for reverse in (False, True):
            for action in ("export", "eval"):
                tag = f"{label}-{action}-{'reverse' if reverse else 'forward'}"

                def invoke(phase, flags, inputs, *, fixed_order=False, **checks):
                    names = list(inputs)
                    if reverse and not fixed_order:
                        names.reverse()
                    return r.run(tag, phase, flags, names, overrides=inputs, **checks)

                def gate(name, files, **checks):
                    return invoke(name, ["export", "-e", "#Instruction" + name], files, **checks)

                invoke("Core", ["export"], {"core-shape.cue": src["CORE_SHAPE"]} | core)
                raw = invoke("Binary-raw", ["export"], {"binary-package.cue": src["PACKAGE"], "binary-raw.cue": src["BINARY"]})
                assert json.loads(raw) == expected_tables
                binary_data = invoke("Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                                     {"binary.json": raw}, fixed_order=True)
                binary = {"binary-placed.cue": binary_data}
                for name, files in (("BinaryTables", binary), ("RightField", right), ("RightOperand", operand),
                                    ("OperandCases", group), ("BinaryRuntime", group | binary | runtime)):
                    gate(name, bridge | files)
                if action == "export":
                    for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
                        files = {"module-shape.cue": src["MODULE_SHAPE"]} | module | text | cursors
                        if bad_slot is not None and name == "Module" + bad_slot:
                            if stops_early:
                                gate(name, files, refuse=provider_error(lane, label))
                                break
                            # Shape admission includes the actual unknown opcode value.
                            assert json.loads(gate(name, files)) == json.loads(data)
                        else:
                            gate(name, files)
                    if stops_early:
                        continue
                inputs = bridge | module | core | text | {"unary.cue": src["UNARY"]} | binary | group | runtime | cursors | {"context.cue": src["SELECTOR"]}
                phase = "raw-full"
                if lane == "candidate":
                    invoke(phase, [action], inputs, refuse=ALIAS)
                    inputs = {(STAGED if n == "bridge.cue" else n): (meet if n == "bridge.cue" else body)
                              for n, body in inputs.items()}
                    phase = "staged-full"
                checks = full_error(lane, label) if bad_slot is not None else {}
                out = invoke(phase, [action], inputs, **checks)
                if bad_slot is None:
                    if action == "export":
                        assert sha(driver["encoded"](json.loads(out))) == CANONICAL
                    else:
                        public_module = out.rsplit(b"\nmodule: [", 1)[1]
                        assert re.findall(rb"^    op: +(.+)$", public_module, re.M) == [b'"text"', b'"firstRule"', b'"whileRules"', b'"text"']
                        assert re.findall(rb"^        op: +(.+)$", public_module, re.M) == [b'"kind"', b'"text"', b'"expression"', b'"text"', b'"nextRule"']
    assert r.count == (316 if lane == "candidate" else 296), (lane, r.count)
    return r.rows


def recovery(driver, native, home, src):
    r = driver["Replay"](native, home, {}, "native")
    for name, preferred in (("FIRST", "firstRule"), ("STEP", "nextRule")):
        files = {"renamed-owner.cue": src[name], "other-root.cue": src[name + "_ROOT"]}
        out = r.run("recovery", name, [], list(files), overrides=files)
        assert json.loads(out) == {"op": preferred}
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, probe, reviewed, candidate, native, out = (Path(p).resolve() for p in sys.argv[1:])
    assert len({reviewed, candidate, native}) == 3 and all(p.is_file() for p in (reviewed, candidate, native))
    assert sha(core.read_bytes()) == CORE and sha(tables.read_bytes()) == TABLES
    test = (root / "spec-export/tests/instruction_module_controls.rs").read_bytes()
    assert sha(test) == TEST
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 21 and sha(src["BRIDGE"]) == BRIDGE
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert sha(meet) == MEET
    driver = runpy.run_path(str(core))
    expected_tables = runpy.run_path(str(tables))["expected"]()
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        rows = replay(driver, "reviewed", reviewed, home / "reviewed", src, meet, expected_tables)
        rows += replay(driver, "candidate", candidate, home / "candidate", src, meet, expected_tables)
        rows += recovery(driver, native, home / "native", src)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Module cursor negatives: 296 reviewed, 316 candidate and two native calls")


if __name__ == "__main__":
    main()
