"""Compare the exact Core backfill counterfactual and the unchanged fail-stop path."""

import hashlib
import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


TEST = "b16b39df2903bcd2bfec561b87ee699f46f433bf0c4f9971baea0d08e84f8894"
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "d6f9f6cc2dc8d8108082c0c0c82f1351ae54059021e50c11f5000584c1d79f21"
STAGED = "instruction-verifier-meet.cue"
MISSING = "cases.text.op: incomplete value string:"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def full(r, name, meet, check_data, *, bypass):
    body = "missing.json" if bypass else "body.json"
    if not bypass:
        check_data(r.run(name, "shape-gate", ["export"], ["shape.cue", body]), whole=False)
    bridge = ["schema.cue", "bridge.cue"]
    for helper, operand in [("RightField", "right.cue"), ("BinaryTables", "binary-placed.cue")]:
        r.run(name, helper, ["export", "-e", "#Instruction" + helper], [*bridge, "provider.cue"],
              overrides={"provider.cue": r.files[operand]})
    helpers = ["right.cue", "operand.cue", "group.cue"]
    for helper, inputs in [("RightOperand", helpers[:2]), ("OperandCases", helpers),
                           ("BinaryRuntime", [*helpers, "binary-placed.cue", "runtime.cue"])]:
        r.run(name, helper, ["export", "-e", "#Instruction" + helper], [*bridge, *inputs])
    for helper in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
        r.run(name, helper, ["export", "-e", "#Instruction" + helper],
              ["module-shape.cue", "module.cue", "text.cue", "first.cue", "step.cue"])
    args = [*bridge, "binary-placed.cue", "unary.cue", "text.cue", "module.cue", "first.cue", "step.cue",
            *helpers, "runtime.cue", "context.cue", body]
    assert "shape.cue" not in args and args.count("bridge.cue") == 1
    if r.lane == "candidate":
        r.run(name, "raw-full", ["export"], args, refuse=ALIAS)
        args[args.index("bridge.cue")] = STAGED
        check_data(r.run(name, "staged-full", ["export"], args, overrides={STAGED: meet}))
    else:
        check_data(r.run(name, "raw-full", ["export"], args))


def shell_controls(r, shell, test, check_data):
    # Exact shell body in the byte-locked Rust test. No stage or substitution
    # except the original format-string expansion of the absolute executable.
    script = test.split(b"fn real_backfill_and_fail_stop_shell_conditionals_without_shape_composition()", 1)[1]
    script = script.split(b'r#"', 1)[1].split(b'"#,', 1)[0]
    assert script.count(b"'{cue}'") == 8 and b"\n  : > full-export-started\n" in script
    assert "'" not in str(r.cue)
    script = script.replace(b"{{", b"{").replace(b"}}", b"}").replace(b"{cue}", str(r.cue).encode())
    (r.home / "consume.sh").write_bytes(script)
    marker = r.home / "full-export-started"
    rows = []
    for repaired, body in ((False, "missing.json"), (True, "body.json")):
        (r.home / "missing.json").write_bytes(r.files[body])
        for mode in (("normal",) if repaired else ("normal", "conditional", "disjunction")):
            assert not marker.exists()
            out = subprocess.run([shell, "consume.sh", mode], cwd=r.home,
                                 env={"HOME": str(r.home), "PATH": "/unusable"},
                                 input=b"", capture_output=True, timeout=15, check=False)
            want = (0 if r.lane == "reviewed" else 1) if repaired else (1 if mode == "normal" else 17)
            assert out.returncode == want and marker.exists() == repaired, (r.lane, repaired, mode, out.stderr[:500])
            if repaired:
                marker.unlink()
            heading = None if want == 0 else (ALIAS if repaired else MISSING)
            if want == 0:
                assert not out.stderr
                check_data(out.stdout)
            else:
                assert not out.stdout and out.stderr.decode().splitlines()[0] == heading
            rows.append({"lane": r.lane, "mode": mode, "repaired": repaired, "status": want, "fullStarted": repaired,
                         "heading": heading, "scriptSha256": digest(script), "bodySha256": digest(r.files[body]),
                         "stdoutSha256": digest(out.stdout), "stderrSha256": digest(out.stderr)})
    return rows


def replay(driver, source, test, shell, jq, reviewed, candidate, meet, home):
    expected = driver["baseline"]()
    missing = driver["baseline"]()
    assert missing["cases"]["text"].pop("op") == "call"
    files = {n: (source / p).read_bytes() for n, p in driver["FILES"].items()}
    files.update({"body.json": driver["encoded"](expected), "missing.json": driver["encoded"](missing)})
    rows, shell_rows = [], []
    for lane, cue in [("reviewed", reviewed), ("candidate", candidate)]:
        r = driver["Replay"](cue, home / lane, files.copy(), lane)

        def check_data(data, *, whole=True):
            value = json.loads(data)
            if not whole:
                assert driver["encoded"](value) == files["body.json"]
                return
            assert all(driver["encoded"](value["cases"][k]) == driver["encoded"](v) for k, v in expected["cases"].items())
            sorted_data = subprocess.run([jq, "-S", "."], input=data, cwd=r.home,
                                         env={"HOME": str(r.home), "PATH": "/unusable"},
                                         capture_output=True, timeout=10, check=True)
            assert not sorted_data.stderr and digest(sorted_data.stdout) == CANONICAL

        raw = r.run("setup", "Binary-raw", ["export"], ["package.cue", "binary.cue"])
        r.files["binary-placed.cue"] = r.run("setup", "Binary-place",
            ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
            ["binary.json"], overrides={"binary.json": raw})
        r.run("missing", "isolated", ["export"], ["shape.cue", "missing.json"], refuse=MISSING)
        full(r, "bypass", meet, check_data, bypass=True)
        r.run("missing", "ordinary-shape-gate", ["export"], ["shape.cue", "missing.json"], refuse=MISSING)
        shell_rows.extend(shell_controls(r, shell, test, check_data))
        full(r, "complete", meet, check_data, bypass=False)
        assert r.count == (27 if lane == "candidate" else 25), (lane, r.count)
        rows.extend(r.rows)
    return {"observations": rows, "shellControls": shell_rows, "completeSortedSha256": CANONICAL}


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    source, probe, driver_path, reviewed, candidate, jq, shell, output = (Path(p).resolve() for p in sys.argv[1:])
    assert reviewed != candidate and all(p.is_file() for p in (reviewed, candidate, jq, shell))
    test = (source / "spec-export/tests/instruction_core_cases.rs").read_bytes()
    original = (source / "lowering-fragments.cue").read_bytes()
    assert digest(test) == TEST and digest(original) == BRIDGE
    assert digest(driver_path.read_bytes()) == "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e"
    driver = runpy.run_path(str(driver_path))
    meet = runpy.run_path(str(probe))["closed_cases"](original)
    assert digest(meet) == MEET
    with tempfile.TemporaryDirectory() as temp:
        report = replay(driver, source, test, shell, jq, reviewed, candidate, meet, Path(temp))
    with output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Core backfill replay: 52 direct calls and eight shell controls")


if __name__ == "__main__":
    main()
