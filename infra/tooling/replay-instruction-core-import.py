"""Compare live Core and native JSON under the five original contexts."""

import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

TEST = "b16b39df2903bcd2bfec561b87ee699f46f433bf0c4f9971baea0d08e84f8894"
BINARY_IMPORT = "3069324a8e1da9d59d0a2a11e64179f6ac4f3adb6ad551d9b4a4048736f0d15e"


def policy(r, invoke, tag, body, context, reverse, src, binary, core, tab, lib, meet):
    def run(phase, flags, files, **checks):
        return invoke(r, tag, phase, flags, files, reverse, **checks)

    def gate(phase, files):
        return run(phase, ["export", "-e", "#Instruction" + phase], files)

    value = run("Core", ["export"], {"shape.cue": src["SHAPE"]} | body)
    assert json.loads(value) == core
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    right = {"right.cue": src["RIGHT"]}
    operand = right | {"operand.cue": src["OPERAND"]}
    group = operand | {"group.cue": src["GROUP"]}
    runtime = {"runtime.cue": src["RUNTIME"]}
    module = {k.lower() + ".cue": src[k] for k in ("MODULE", "TEXT", "FIRST", "STEP")}
    gate("RightField", bridge | {"provider.cue": src["RIGHT"]})
    assert json.loads(gate("BinaryTables", bridge | {"provider.cue": binary})) == tab
    gate("RightOperand", bridge | operand)
    gate("OperandCases", bridge | group)
    placed = {"binary-placed.cue": binary}
    gate("BinaryRuntime", bridge | group | placed | runtime)
    for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
        gate(name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
    files = bridge | placed | {"unary.cue": src["UNARY"]}
    files |= {k: module[k] for k in ("text.cue", "module.cue", "first.cue", "step.cue")}
    files |= group | runtime | {"context.cue": context} | body
    phase = "raw-full"
    if r.lane == "candidate":
        run(phase, ["export"], files, refuse=lib["ALIAS"])
        files = {(lib["STAGED"] if k == "bridge.cue" else k): (meet if k == "bridge.cue" else v) for k, v in files.items()}
        phase = "staged-full"
    return json.loads(run(phase, ["export"], files))


def replay(driver, home, pins, api, src, test, meet, tables, effects, comparison):
    invoke, digest, encoded = effects["invoke"], tables["digest"], driver["encoded"]
    core, tab = driver["baseline"](), tables["expected"]()
    assert len(core["cases"]) == 16
    a = driver["Replay"](api, home / "api", {}, "native-api")
    native = invoke(a, "native", "Core-produce", ["export"], {"package.cue": src["PACKAGE"], "ordinary.cue": src["CORE"]})
    assert json.loads(native) == core
    rows, common = a.rows, None
    for lane, cue in pins:
        r = driver["Replay"](cue, home / lane, {}, lane)
        raw = invoke(r, "setup", "Binary-produce", ["export"], {"package.cue": src["PACKAGE"], "binary.cue": src["BINARY"]})
        assert json.loads(raw) == tab
        binary = invoke(r, "setup", "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                        {"binary.json": raw})
        routed = []
        for name, context, *wanted in comparison["contexts"](src | {"POLICY": src["SELECTOR"]}, test):
            first_value = None
            for route, reverse, body in (
                ("native", False, {"body.json": native}),
                ("live", False, {"body.cue": src["CORE"]}),
                ("live", True, {"body.cue": src["CORE"]}),
                ("native", True, {"body.json": native}),
            ):
                tag = f"{name}-{route}-{'reverse' if reverse else 'forward'}"
                value = policy(r, invoke, tag, body, context, reverse, src, binary, core, tab, tables, meet)
                assert all(value["cases"][key] == expected for key, expected in core["cases"].items())
                comparison["check"](value, wanted, tab, encoded, digest, effects["CANONICAL"])
                if first_value is None:
                    first_value = value
                assert value == first_value, (lane, tag)
            routed.append(digest(encoded(first_value)))
        assert len(set(routed)) == 5
        if common is None:
            common = routed
        assert common == routed
        assert r.count == (242 if lane == "candidate" else 222)
        rows += r.rows
    assert a.count == 1
    return rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, effects, comparison, probe, reviewed, candidate, api, out = (Path(p).resolve() for p in sys.argv[1:])
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest(comparison) == BINARY_IMPORT
    compare = runpy.run_path(str(comparison))
    assert digest(effects) == compare["EFFECTS"] and digest(tables) == compare["BACKFILL"]
    lib = runpy.run_path(str(tables))
    assert digest(core) == lib["CORE_REPLAY"]
    assert len({reviewed, candidate, api}) == 3 and all(p.is_file() for p in (reviewed, candidate, api))
    test = (root / "spec-export/tests/instruction_core_cases.rs").read_bytes()
    assert lib["digest"](test) == TEST
    src = {key: (root / path).read_bytes() for key, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 19 and lib["digest"](src["BRIDGE"]) == lib["BRIDGE"]
    assert lib["digest"](src["TWICE"]) == compare["TWICE"] and lib["digest"](src["REVERSE"]) == compare["REVERSE"]
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert lib["digest"](meet) == lib["MEET"]
    driver = runpy.run_path(str(core))
    pins = (("reviewed", reviewed), ("candidate", candidate))
    with tempfile.TemporaryDirectory() as tmp:
        rows = replay(driver, Path(tmp), pins, api, src, test, meet, lib, runpy.run_path(str(effects)), compare)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Core body comparison: 222 reviewed, 242 candidate and one native API call")


if __name__ == "__main__":
    main()
