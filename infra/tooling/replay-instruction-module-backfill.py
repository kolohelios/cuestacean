"""Replay the Module opcode backfill without weakening its ordinary gate."""

import hashlib
import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

TEST = "dbde9c3763f0ce1c4dc3e72088ae9334e5fad8856e8f22cbfa9a76a280429177"
LOCKS = (
    "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e",
    "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161",
    "b2700560cf3a398ed51bbcb49fd025f16c611fd3dfdc911cfe6a31ed2c9e9936",
)
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "d6f9f6cc2dc8d8108082c0c0c82f1351ae54059021e50c11f5000584c1d79f21"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
MISSING = "#InstructionModule.module.0.op: incomplete value string:"
STAGED = "instruction-verifier-meet.cue"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def binary_setup(tool, home, lane, case, files):
    proc = subprocess.run([tool, *(home / n for n in files)], cwd=home,
                          env={"HOME": str(home), "PATH": "/unusable"}, input=b"",
                          capture_output=True, timeout=10, check=False)
    assert proc.returncode == 0 and not proc.stderr and proc.stdout
    return proc.stdout, {"lane": lane, "case": case, "argv": list(files),
                         "inputs": [sha(x) for x in files.values()], "status": 0,
                         "stdoutSha256": sha(proc.stdout), "stderrSha256": sha(proc.stderr)}


def replay(driver, lane, cue, native, api, jq, home, src, module, tables, meet):
    r = driver["Replay"](cue, home, {}, lane)
    encode = driver["encoded"]
    body = json.loads(encode(module))
    assert body[0].pop("op") == "text"
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    right = {"right.cue": src["RIGHT"]}
    operand = right | {"r.cue": src["R"]}
    group = operand | {"group.cue": src["GROUP"]}
    runtime = {"runtime.cue": src["RUNTIME"]}
    native_rows, api_rows = [], []
    for reverse in (False, True):
        order = "reverse" if reverse else "forward"

        def run(case, phase, flags, inputs, refuse=None, *, ordered=True):
            names = list(inputs)
            if reverse and ordered:
                names.reverse()
            return r.run(f"{case}-{order}", phase, flags, names, overrides=inputs, refuse=refuse)

        def gate(case, helper, inputs, refuse=None):
            return run(case, helper, ["export", "-e", "#Instruction" + helper], inputs, refuse)

        for case in ("ordinary-missing", "bypass", "restored"):
            value = module if case == "restored" else body
            provider = b"package bootstrap\n#InstructionModule: " + encode({"module": value}) + b"\n"
            owners = {"text.cue": src["TEXT"], "first.cue": src["FIRST"], "step.cue": src["STEP"], "module.cue": provider}
            if case != "bypass":
                for helper in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
                    refuse = MISSING if case == "ordinary-missing" and helper == "Module" else None
                    gate(case, helper, {"module-shape.cue": src["SHAPE"]} | owners, refuse)
            if case == "ordinary-missing":
                continue

            # The Rust API is package-first even when Go reverses its tuple.
            binary_inputs = {"package.cue": src["PACKAGE"], "binary-raw.cue": src["BINARY"]}
            assert sum(map(len, binary_inputs.values())) <= 65536
            for name, data in binary_inputs.items():
                (home / name).write_bytes(data)
            blob, api_row = binary_setup(api, home, lane, f"{case}-{order}", binary_inputs)
            assert len(blob) <= 65536 and json.loads(blob) == tables
            cli_blob, cli_row = binary_setup(native, home, lane, f"{case}-{order}", binary_inputs)
            assert cli_blob == blob
            api_rows.append(api_row)
            native_rows.append(cli_row)
            placed = run(case, "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                         {"whole-data.json": blob}, ordered=False)
            binary = {"binary.cue": placed}
            for name, inputs in [("RightField", right), ("RightOperand", operand), ("OperandCases", group),
                                 ("BinaryTables", binary), ("BinaryRuntime", group | binary | runtime)]:
                gate(case, name, bridge | inputs)
            run(case, "Core", ["export"], {"core-shape.cue": src["CORE_SHAPE"], "core.cue": src["CORE"]})
            inputs = bridge | {"core.cue": src["CORE"]} | group | runtime | binary | {"unary.cue": src["UNARY"]} | owners | {"context.cue": src["POLICY"]}
            if lane == "candidate":
                run(case, "raw-full", ["export"], inputs, ALIAS)
                assert list(inputs).count("bridge.cue") == 1
                inputs = {(STAGED if n == "bridge.cue" else n): (meet if n == "bridge.cue" else data) for n, data in inputs.items()}
            out = run(case, "staged-full" if lane == "candidate" else "raw-full", ["export"], inputs)
            assert encode(json.loads(out)["module"]) == encode(module)
            normalized = subprocess.run([jq, "-S", "."], input=out, cwd=home, env={"HOME": str(home), "PATH": "/unusable"},
                                        capture_output=True, timeout=10, check=True)
            assert not normalized.stderr and sha(normalized.stdout) == CANONICAL
    assert r.count == (52 if lane == "candidate" else 48) and len(native_rows) == len(api_rows) == 4
    return r.rows, native_rows, api_rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, helper, tables, fixture, projector, reviewed, candidate, native, api, jq, output = (Path(x).resolve() for x in sys.argv[1:])
    test = (root / "spec-export/tests/instruction_module.rs").read_bytes()
    assert sha(test) == TEST and tuple(sha(p.read_bytes()) for p in (helper, tables, fixture)) == LOCKS
    tools = (reviewed, candidate, native, api, jq)
    assert len(set(tools)) == len(tools) and all(p.is_file() for p in tools)
    src = {key: (root / path).read_bytes() for key, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 23 and sha(src["BRIDGE"]) == BRIDGE
    meet = runpy.run_path(str(projector))["closed_cases"](src["BRIDGE"])
    assert sha(meet) == MEET
    driver = runpy.run_path(str(helper))
    module = runpy.run_path(str(fixture))["expected"](test)
    expected_tables = runpy.run_path(str(tables))["expected"]()
    observations, native_rows, api_rows = [], [], []
    with tempfile.TemporaryDirectory() as temp:
        for lane, cue in (("reviewed", reviewed), ("candidate", candidate)):
            rows, setup, api_setup = replay(driver, lane, cue, native, api, jq, Path(temp) / lane, src, module, expected_tables, meet)
            observations.extend(rows)
            native_rows.extend(setup)
            api_rows.extend(api_setup)
    assert native_rows == api_rows
    assert native_rows[:4] == [r | {"lane": "reviewed"} for r in native_rows[4:]]
    with output.open("x", encoding="utf-8") as stream:
        json.dump({"observations": observations, "nativeSetup": native_rows, "nativeApiSetup": api_rows,
                   "completeSortedSha256": CANONICAL}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Module backfill replay: 48 reviewed, 52 candidate, eight CLI and eight API calls")


if __name__ == "__main__":
    main()
