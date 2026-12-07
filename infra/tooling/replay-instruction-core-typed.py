"""Run native instruction codegen on the exact Go-accepted Core policies."""

import hashlib
import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


TEST = "b16b39df2903bcd2bfec561b87ee699f46f433bf0c4f9971baea0d08e84f8894"
DRIVER = "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e"
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "d6f9f6cc2dc8d8108082c0c0c82f1351ae54059021e50c11f5000584c1d79f21"
# The independent two-phase witness PROGRAM from the Core verifier.
PROGRAM = b'{"formatVersion":1,"rules":{"a":{"result":{"op":"null"}},"b":{"result":{"op":"text","field":"value"}},"c":{"result":{"op":"field","field":"count"}}}}\n'
SELECTORS = {
    "restored": "field",
    "ascii-128": "x" * 128,
    "ascii-129": "x" * 129,  # Exact Go acceptance fixture in the Rust test.
    "utf8-128": "é" * 64,
    "utf8-129": "é" * 64 + "x",
}
DIAGNOSTIC = b"selector must contain 1..=128 bytes"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def replay(driver, lane, cue, compiler, jq, home, files):
    r = driver["Replay"](cue, home, files, lane)
    encode = driver["encoded"]
    raw = r.run("setup", "binary-raw", ["export"], ["package.cue", "binary.cue"])
    r.placed = r.run("setup", "binary-place", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                     ["binary.json"], overrides={"binary.json": raw})
    env = {"HOME": str(home), "PATH": "/unusable"}
    (home / "tiny.json").write_bytes(PROGRAM)
    typed = []
    for label, field in SELECTORS.items():
        data = driver["baseline"]()
        data["cases"]["text"]["args"][1]["field"] = field
        r.full(label, data)
        policy = r.streams[label]
        tree = json.loads(policy)
        assert tree["cases"]["text"]["args"][1] == {"op": "string", "field": field}
        # Independently verify the entire policy did not otherwise change.
        tree["cases"]["text"]["args"][1]["field"] = "field"
        normalized = subprocess.run([jq, "-S", "."], cwd=home, env=env, input=encode(tree),
                                    capture_output=True, timeout=10, check=True)
        assert not normalized.stderr and sha(normalized.stdout) == CANONICAL
        (home / "policy.json").write_bytes(policy)
        proc = subprocess.run([compiler, "tiny.json", "policy.json"], cwd=home, env=env,
                              input=b"", capture_output=True, timeout=10, check=False)
        length = len(field.encode())
        if label == "restored":
            assert proc.returncode == 0 and proc.stdout and not proc.stderr, (lane, label, proc.stderr)
            assert b'"b" => runtime::text(node, "value"),' in proc.stdout
            diagnostic = None
        else:
            # The source instruction has only its original field. A 128-byte
            # selector reaches lookup; a 129-byte selector fails validation first.
            diagnostic = DIAGNOSTIC if length > 128 else f'field "{field}" must be a string'.encode()
            assert proc.returncode == 2 and not proc.stdout and diagnostic in proc.stderr, (lane, label, proc.stderr)
            assert (DIAGNOSTIC in proc.stderr) == (length > 128)
        typed.append({"lane": lane, "case": label, "selectorBytes": length, "selectorScalars": len(field),
                      "status": proc.returncode, "programSha256": sha(PROGRAM), "policySha256": sha(policy),
                      "stdoutSha256": sha(proc.stdout), "stderrSha256": sha(proc.stderr),
                      "diagnostic": diagnostic.decode() if diagnostic else None})
    assert r.count == (62 if lane == "candidate" else 57) and len(typed) == 5
    return r.rows, typed


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    source, prior, projector, reviewed, candidate, compiler, jq, output = (Path(p).resolve() for p in sys.argv[1:])
    assert len({reviewed, candidate, compiler, jq}) == 4 and all(p.is_file() for p in (reviewed, candidate, compiler, jq))
    assert sha(prior.read_bytes()) == DRIVER and sha((source / "spec-export/tests/instruction_core_cases.rs").read_bytes()) == TEST
    driver = runpy.run_path(str(prior))
    files = {name: (source / path).read_bytes() for name, path in driver["FILES"].items()}
    assert sha(files["bridge.cue"]) == BRIDGE
    files["instruction-verifier-meet.cue"] = runpy.run_path(str(projector))["closed_cases"](files["bridge.cue"])
    assert sha(files["instruction-verifier-meet.cue"]) == MEET
    with tempfile.TemporaryDirectory() as temp:
        a, old = replay(driver, "reviewed", reviewed, compiler, jq, Path(temp) / "reviewed", files)
        b, new = replay(driver, "candidate", candidate, compiler, jq, Path(temp) / "candidate", files)
    for x, y in zip(old, new, strict=True):
        assert all(x[k] == y[k] for k in x if k not in {"lane", "policySha256"})
    with output.open("x", encoding="utf-8") as stream:
        json.dump({"observations": a + b, "typed": old + new}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Core selector boundary: 57 reviewed calls, 62 candidate calls, ten compiler calls")


if __name__ == "__main__":
    main()
