"""Replay the live-versus-selected Group and Right Operand Cargo tails."""

import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

TESTS = {
    "group": ("instruction_operand_cases.rs", 19, "b46968b1273ad9c556a8389b043a5c8474bf4e32cbca4423109d70300a161c5f"),
    "right-operand": ("instruction_right_operand.rs", 21, "56dc766d3409f36931f94b5dc680cd17d91d6f310f02800e0800abc073275778"),
}
CORE = "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e"
TABLES = "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161"
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
LEAF = 'cases.sum.args.1.value.value.field: conflicting values "right" and "left":'
STAGED_CONFLICT = "cases.sum: 2 errors in empty disjunction:"
STAGED = "instruction-verifier-meet.cue"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def wrapper(field):
    return {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": field}}}


def group_value():
    def call(method):
        return {"op": "call", "path": f"runtime::{method}", "args": [wrapper("left"), wrapper("right")]}

    cases = {key: call(method) for key, method in (
        ("sum", "sum"), ("less", "less"), ("lessEqual", "less_equal"), ("greater", "greater"),
        ("greaterEqual", "greater_equal"), ("notEqual", "not_equal"), ("remainder", "remainder"),
    )}
    cases["unify"] = {"op": "concat", "parts": [
        {"op": "text", "value": "(|_context: &mut runtime::EvaluationContext| "},
        call("unify"), {"op": "text", "value": ")(_context)"},
    ]}
    return {"leftOperand": wrapper("left"), "cases": cases}


def native_operand(driver, native, home, src):
    r = driver["Replay"](native, home, {}, "native")
    # CLI execution of the same two-file profile used by the Rust library.
    right = {"right-native.cue": src["RIGHT"], "right-root.cue": src["RIGHT_ROOT"]}
    whole = r.run("materialize", "Right", [], list(right), overrides=right)
    assert len(whole) == 23 and json.loads(whole) == {"field": "right"}
    inputs = {"unprivileged-a.cue": src["OPERAND"],
              "unrelated-b.cue": src["ROOT"] + b"\n#InstructionRightField: " + whole}
    forward = r.run("materialize-forward", "RightOperand", [], list(inputs), overrides=inputs)
    reverse = r.run("materialize-reverse", "RightOperand", [], list(reversed(inputs)), overrides=inputs)
    assert forward == reverse and len(forward) == 120 and json.loads(forward) == wrapper("right")
    return r.rows, forward


def replay(driver, lane, cue, home, src, meet, expected_tables, sites, native_data):
    r = driver["Replay"](cue, home, {}, lane)
    encode = driver["encoded"]
    raw = r.run("setup", "Binary-raw", ["export"], ["package.cue", "binary.cue"],
                overrides={"package.cue": src["PACKAGE"], "binary.cue": src["BINARY"]})
    assert json.loads(raw) == expected_tables
    binary_import = r.run("setup", "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                          ["binary.json"], overrides={"binary.json": encode(json.loads(raw))})
    binary = {"binary-placed.cue": binary_import}
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    right = {"right.cue": src["RIGHT"]}
    live = {"operand.cue": src["OPERAND"], "group.cue": src["GROUP"]}
    module = {f"{key.lower()}.cue": src[key] for key in ("MODULE", "TEXT", "FIRST", "STEP")}
    expected_group = group_value()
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

        if native_data is None:
            selected_value = json.loads(gate("select", "OperandCases", bridge | right | live))
            assert selected_value == expected_group
            placed[order] = b"package bootstrap\n#InstructionOperandCases: " + encode(selected_value) + b"\n"
            selected = live | {"group.cue": placed[order]}
        else:
            placed[order] = r.run(f"select-{order}", "RightOperand-import",
                                  ["import", "-p", "bootstrap", "-l", "#InstructionRightOperand:", "--outfile", "-"],
                                  ["data.json"], overrides={"data.json": native_data})
            selected = live | {"operand.cue": placed[order]}
        for case, provider, ctx in (
            ("selected-natural", selected, "SELECTOR"), ("live-natural", live, "SELECTOR"),
            ("selected-forced", selected, "TWICE"), ("live-forced", live, "TWICE"),
        ):
            operand = right | {"operand.cue": provider["operand.cue"]}
            group = operand | {"group.cue": provider["group.cue"]}
            gate(case, "RightField", bridge | right)
            r_value = gate(case, "RightOperand", bridge | operand)
            assert json.loads(r_value) == wrapper("right")
            assert json.loads(gate(case, "OperandCases", bridge | group)) == expected_group
            core = {"core.cue": src["CORE"]}
            invoke(case, "Core", ["export"], {"shape.cue": src["SHAPE"]} | core)
            assert json.loads(gate(case, "BinaryTables", bridge | binary)) == expected_tables
            runtime = {"runtime.cue": src["RUNTIME"]}
            gate(case, "BinaryRuntime", bridge | group | binary | runtime)
            for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
                gate(case, name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
            inputs = bridge | core | binary | {"unary.cue": src["UNARY"], **{k: module[k] for k in ("text.cue", "first.cue", "step.cue")}}
            module_input = {"module.cue": src["MODULE"]}
            # Both current routes gate the same providers, but their full argv differs.
            inputs |= (group | module_input if native_data is None else
                       operand | module_input | {"group.cue": provider["group.cue"]})
            inputs |= runtime | {"context.cue": src[ctx]}
            phase = "raw-full"
            if lane == "candidate":
                invoke(case, phase, ["export"], inputs, refuse=ALIAS)
                inputs = {(STAGED if n == "bridge.cue" else n): (meet if n == "bridge.cue" else data) for n, data in inputs.items()}
                phase = "staged-full"
            if case == "selected-forced":
                if lane == "reviewed":
                    invoke(case, phase, ["export"], inputs, refuse=LEAF)
                else:
                    invoke(case, phase, ["export"], inputs, refuse=STAGED_CONFLICT, witness=LEAF)
                continue
            value = json.loads(invoke(case, phase, ["export"], inputs))
            for path in sites:
                node = value
                for component in path:
                    node = node[int(component) if isinstance(node, list) else component]
                field = "left" if ctx == "TWICE" and path == ("cases", "sum", "args", "1") else "right"
                assert node == wrapper(field), (lane, case, order, path)
            value["cases"]["sum"]["args"][1] = wrapper("right")
            assert digest(encode(value)) == CANONICAL, (lane, case, order)
    assert r.count == (100 if lane == "candidate" else 92), (lane, r.count)
    return r.rows, placed


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    role = sys.argv[1]
    test_file, source_count, test_hash = TESTS[role]
    root, core, tables, probe, reviewed, candidate, native, out = (Path(v).resolve() for v in sys.argv[2:])
    assert len({reviewed, candidate, native}) == 3 and all(p.is_file() for p in (reviewed, candidate, native))
    assert digest(core.read_bytes()) == CORE and digest(tables.read_bytes()) == TABLES
    test = (root / "spec-export/tests" / test_file).read_bytes()
    assert digest(test) == test_hash
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == source_count and digest(src["BRIDGE"]) == BRIDGE
    if role == "right-operand":
        src["OPERAND"] = src.pop("OWNER")
    inventory = test.decode().split("const SITES:", 1)[1].split("fn wrap", 1)[0]
    sites = tuple(tuple(p.split("/")[1:]) for p in re.findall(r'"(/cases/[^"\n]+)"', inventory))
    assert len(sites) == len(set(sites)) == 9 and ("cases", "sum", "args", "1") in sites
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert digest(meet) == MEET
    driver = runpy.run_path(str(core))
    expected_tables = runpy.run_path(str(tables))["expected"]()
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        native_rows, data = (native_operand(driver, native, home / "native", src)
                             if role == "right-operand" else ([], None))
        a, pa = replay(driver, "reviewed", reviewed, home / "reviewed", src, meet, expected_tables, sites, data)
        b, pb = replay(driver, "candidate", candidate, home / "candidate", src, meet, expected_tables, sites, data)
    assert pa["forward"] == pa["reverse"] == pb["forward"] == pb["reverse"]
    key = "selectedGroupSha256" if role == "group" else "selectedOperandSha256"
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": native_rows + a + b, key: digest(pa["forward"])}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(f"{role}: 92 reviewed and 100 candidate calls, plus {len(native_rows)} native calls")


if __name__ == "__main__":
    main()
