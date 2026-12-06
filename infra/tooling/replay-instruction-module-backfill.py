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
HELPER = "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e"
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "d6f9f6cc2dc8d8108082c0c0c82f1351ae54059021e50c11f5000584c1d79f21"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
MISSING = "#InstructionModule.module.0.op: incomplete value string:"
STAGED = "instruction-verifier-meet.cue"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def expected(test):
    # Read the independently authored Rust literals, never the Module owner or an export.
    text = test.decode()
    header, = re.findall(r'const HEADER: &str = concat!\(\n(.*?)\n\);', text, re.S)
    footer, = re.findall(r'const FOOTER: &str = (".*?");\n', text)
    parts = json.loads("[" + header + "]")
    return [
        {"op": "text", "value": "".join(parts) + "\n"}, {"op": "firstRule"},
        {"op": "whileRules", "body": [{"op": "kind"}, {"op": "text", "value": " => "},
                                       {"op": "expression"}, {"op": "text", "value": ",\n"}, {"op": "nextRule"}]},
        {"op": "text", "value": json.loads(footer)},
    ]


def replay(driver, lane, cue, native, jq, home, src, module, meet):
    r = driver["Replay"](cue, home, {}, lane)
    encode = driver["encoded"]
    body = json.loads(encode(module))
    assert body[0].pop("op") == "text"
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    right = {"right.cue": src["RIGHT"]}
    operand = right | {"r.cue": src["R"]}
    group = operand | {"group.cue": src["GROUP"]}
    runtime = {"runtime.cue": src["RUNTIME"]}
    native_rows = []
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

            # The Rust helper uses its native library here, not a Go export.
            # Use that same implementation via its two-file CLI and check the DATA.
            binary_inputs = {"package.cue": src["PACKAGE"], "binary-raw.cue": src["BINARY"]}
            for name, data in binary_inputs.items():
                (home / name).write_bytes(data)
            proc = subprocess.run([native, *(home / n for n in binary_inputs)], cwd=home,
                                  env={"HOME": str(home), "PATH": "/unusable"}, input=b"",
                                  capture_output=True, timeout=10, check=False)
            assert proc.returncode == 0 and not proc.stderr and proc.stdout
            assert len(json.loads(proc.stdout)["aliases"]) == 11
            native_rows.append({"lane": lane, "case": f"{case}-{order}", "argv": list(binary_inputs),
                                "inputs": [sha(x) for x in binary_inputs.values()], "status": 0,
                                "stdoutSha256": sha(proc.stdout), "stderrSha256": sha(proc.stderr)})
            placed = run(case, "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                         {"whole-data.json": proc.stdout}, ordered=False)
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
    assert r.count == (52 if lane == "candidate" else 48) and len(native_rows) == 4
    return r.rows, native_rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, helper, projector, reviewed, candidate, native, jq, output = (Path(x).resolve() for x in sys.argv[1:])
    test = (root / "spec-export/tests/instruction_module.rs").read_bytes()
    assert sha(test) == TEST and sha(helper.read_bytes()) == HELPER
    assert reviewed != candidate and all(p.is_file() for p in (reviewed, candidate, native, jq))
    src = {key: (root / path).read_bytes() for key, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 23 and sha(src["BRIDGE"]) == BRIDGE
    meet = runpy.run_path(str(projector))["closed_cases"](src["BRIDGE"])
    assert sha(meet) == MEET
    driver = runpy.run_path(str(helper))
    module = expected(test)
    observations, native_rows = [], []
    with tempfile.TemporaryDirectory() as temp:
        for lane, cue in (("reviewed", reviewed), ("candidate", candidate)):
            rows, setup = replay(driver, lane, cue, native, jq, Path(temp) / lane, src, module, meet)
            observations.extend(rows)
            native_rows.extend(setup)
    assert native_rows[:4] == [r | {"lane": "reviewed"} for r in native_rows[4:]]
    with output.open("x", encoding="utf-8") as stream:
        json.dump({"observations": observations, "nativeSetup": native_rows, "completeSortedSha256": CANONICAL}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Module backfill replay: 48 reviewed calls, 52 candidate calls and eight native setups")


if __name__ == "__main__":
    main()
