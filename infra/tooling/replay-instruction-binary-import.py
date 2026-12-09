"""Replay the exact Go-produced and native-produced Binary import contexts."""

import copy
import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

EFFECTS = "e334698ae733cad5f06593f34a8de1d8f3a4f0d50366aee2bf4b11f8a5120a31"
BACKFILL = "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161"
TWICE = "82c4cb970148a503721d50ed8033b06b1d9828f32a78aa07133b6e1a74c463f4"
REVERSE = "a4979518477c2ae34c6946ec00543aa3c79441d69c24e4db883fd64baa4af742"


def contexts(src, test):
    literals = dict(re.findall(rb'let mixed_(last|first) = ("[^\n]+");', test))
    assert set(literals) == {b"last", b"first"}
    return (
        ("natural", src["POLICY"], "right", "firstRule", "nextRule"),
        ("left-twice", src["TWICE"], "left", "firstRule", "nextRule"),
        ("reverse-cursors", src["REVERSE"], "right", "lastRule", "previousRule"),
        ("mixed-last", json.loads(literals[b"last"]).encode(), "right", "lastRule", "nextRule"),
        ("mixed-first", json.loads(literals[b"first"]).encode(), "right", "firstRule", "previousRule"),
    )


def policy(r, invoke, tag, src, placed, context, reverse, expected, lib, meet):
    def run(phase, flags, files, **checks):
        return invoke(r, tag, phase, flags, files, reverse, **checks)

    def gate(phase, files):
        return run(phase, ["export", "-e", "#Instruction" + phase], files)

    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    core = {"core.cue": src["CORE"]}
    right = {"right.cue": src["RIGHT"]}
    operand = right | {"operand.cue": src["OPERAND"]}
    group = operand | {"group.cue": src["GROUP"]}
    provider = {"placed.cue": placed}
    runtime = {"runtime.cue": src["RUNTIME"]}
    module = {k.lower() + ".cue": src[k] for k in ("MODULE", "TEXT", "FIRST", "STEP")}
    assert json.loads(gate("BinaryTables", bridge | provider)) == expected
    run("Core", ["export"], {"core-shape.cue": src["CORE_SHAPE"]} | core)
    for phase, files in (("RightField", right), ("RightOperand", operand), ("OperandCases", group),
                         ("BinaryRuntime", group | provider | runtime)):
        gate(phase, bridge | files)
    for phase in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
        gate(phase, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
    files = bridge | core | provider | {"unary.cue": src["UNARY"]}
    files |= {k: module[k] for k in ("text.cue", "module.cue", "first.cue", "step.cue")}
    files |= group | runtime | {"context.cue": context}
    phase = "raw-full"
    if r.lane == "candidate":
        run(phase, ["export"], files, refuse=lib["ALIAS"])
        files = {(lib["STAGED"] if k == "bridge.cue" else k): (meet if k == "bridge.cue" else v) for k, v in files.items()}
        phase = "staged-full"
    return json.loads(run(phase, ["export"], files))


def check(value, wanted, table, encode, digest, canonical):
    sum_right, first, step = wanted
    restored = copy.deepcopy(value)
    cases = restored["cases"]
    runtime = cases["binaryRuntime"]["parts"]
    assert runtime[0] == table["select"] and runtime[4]["value"]["value"]["field"] == "right"
    for key in ("less", "lessEqual", "greater", "greaterEqual", "notEqual", "remainder"):
        assert cases[key]["args"][1]["value"]["value"]["field"] == "right"
    assert restored["aliases"]["negate"] == "unaryRuntime"
    assert all(restored["aliases"][key] == alias for key, alias in table["aliases"].items())
    sum_field = cases["sum"]["args"][1]["value"]["value"]
    first_op, step_op = restored["module"][1], restored["module"][2]["body"][4]
    assert (sum_field["field"], first_op["op"], step_op["op"]) == (sum_right, first, step)
    sum_field["field"], first_op["op"], step_op["op"] = "right", "firstRule", "nextRule"
    assert digest(encode(restored)) == canonical, wanted


def replay(driver, scratch, pins, api, src, meet, lib, effects, test):
    invoke = effects["invoke"]
    digest, encode = lib["digest"], driver["encoded"]
    expected = lib["expected"]()
    sources = effects["table_args"](src, src["TABLE"])
    n = driver["Replay"](api, scratch / "api", {}, "native-api")
    native = invoke(n, "native", "produce", ["export"], sources)
    assert json.loads(native) == expected and len(native) == 1429
    rows, common = n.rows, None
    for lane, cue in pins:
        r = driver["Replay"](cue, scratch / lane, {}, lane)

        def place(label, data):
            return invoke(r, label, "import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                          {"data.json": data})

        native_placed = place("native", native)
        go = invoke(r, "go", "produce", ["export"], sources)
        assert json.loads(go) == expected
        go_placed = place("go", go)
        routed = []
        for label, ctx, *wanted in contexts(src, test):
            natural = None
            for reverse in (False, True):
                order = "reverse" if reverse else "forward"
                for route, data in (("native", native_placed), ("go", go_placed)):
                    tag = f"{label}-{order}-{route}"
                    value = policy(r, invoke, tag, src, data, ctx, reverse, expected, lib, meet)
                    check(value, wanted, expected, encode, digest, effects["CANONICAL"])
                    if natural is None:
                        natural = value
                    assert value == natural, (lane, tag)
            routed.append(digest(encode(natural)))
        assert len(set(routed)) == 5
        if common is None:
            common = routed
        assert common == routed
        assert r.count == (243 if lane == "candidate" else 223)
        rows += r.rows
    return rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, backfill, effects, probe, reviewed, candidate, api, out = (Path(p).resolve() for p in sys.argv[1:])
    assert hashlib.sha256(effects.read_bytes()).hexdigest() == EFFECTS
    assert hashlib.sha256(backfill.read_bytes()).hexdigest() == BACKFILL
    lib = runpy.run_path(str(backfill))
    digest = lib["digest"]
    assert digest(core.read_bytes()) == lib["CORE_REPLAY"]
    assert len({reviewed, candidate, api}) == 3 and all(p.is_file() for p in (reviewed, candidate, api))
    test = (root / "spec-export/tests/instruction_binary_tables.rs").read_bytes()
    assert digest(test) == lib["TEST"]
    src = {key: (root / path).read_bytes() for key, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 19 and digest(src["BRIDGE"]) == lib["BRIDGE"]
    assert digest(src["TWICE"]) == TWICE and digest(src["REVERSE"]) == REVERSE
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert digest(meet) == lib["MEET"]
    driver = runpy.run_path(str(core))
    pins = (("reviewed", reviewed), ("candidate", candidate))
    with tempfile.TemporaryDirectory() as tmp:
        rows = replay(driver, Path(tmp), pins, api, src, meet, lib, runpy.run_path(str(effects)), test)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Binary imports: 223 reviewed, 243 candidate and one native API call")


if __name__ == "__main__":
    main()
