"""Replay the Pratt native guard sequence and the original Go recovery."""

import hashlib
import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

CONSUMERS = "ac2671591f1954fbc70d2c6c88e4bdcbc64a785367643d38af1924b0ff27f499"
PACKAGE = "a93d2b02de3194196c0dab5ae5d39382721fe78329dd2ffb6f5b7915fc7644c8"
COMBINED = "0dc8dde1f65f063c4f6273439933de849623dce0e97216450a2f684677321b10"
MALFORMED = "5f2344fbaada1ae8147b96846fd5f3710bf180fd8484ba8e4118bb4a90c60cd8"
BODY = "b5e64b7b0c0f61d504e88918a6ae69ab43ae5b452a5eb410decf20635525d70e"
ADD = "40aadbf11bf78aa77a9b47f66e6cffb4eac7d6f40693e29b2b7656d3dde99f38"
FULL = "0fb9c00fb666fa6193a4f91987d6e556cbdbc6a83becdce10156083fbe3655ea"


def native_refusal(p, cli, sha, label, files, heading):
    for name, data in files.items():
        (p.home / name).write_bytes(data)
    r = subprocess.run([cli, *(p.home / name for name in files)], cwd=p.home, env=p.env,
                       input=b"", capture_output=True, timeout=12, check=False)
    expected = (heading + "\n").encode()
    assert (r.returncode, r.stdout, r.stderr) == (2, b"", expected), (label, r.returncode, r.stderr[:300])
    p.rows.append({"lane": "native", "case": label, "argv": list(files), "reverse": False,
                   "status": 2, "heading": heading, "inputs": list(map(sha, files.values())),
                   "stdoutSha256": sha(r.stdout), "stderrSha256": sha(r.stderr)})


def replay(p, lane, cue, api, cli, src, lib, projection):
    sha, encode = lib["sha"], lib["canonical"]
    package = {"package.cue": src[lib["PACKAGE"]]}
    body, add, tables = (src[name] for name in ("body.cue", "add.cue", "tables.cue"))
    recovered = p.run("native-api", api, "work-refusal-and-body-recovery", ["work"], package | {"owner.cue": body})
    assert sha(encode(json.loads(recovered))) == BODY
    combined = body + b"\n" + add.replace(b"package bootstrap", b"", 1) + b"\n" + tables.replace(b"package bootstrap", b"", 1)
    malformed = add.replace(b"*{", b"**{")
    assert sha(combined) == COMBINED and sha(malformed) == MALFORMED
    for label, source, reason in (("combined", combined, "comprehension document profile"),
                                   ("malformed", malformed, "one tagged choice required")):
        files = package | {"owner.cue": source}
        heading = "unsupported: " + reason
        typed = p.run("native-api", api, label + "-typed-refusal", [label], files)
        assert typed == (heading + "\n").encode()
        native_refusal(p, cli, sha, label + "-cli-refusal", files, heading)
    files = {name: src[name] for name in ("schema.cue", "bridge.cue", "selector.cue", "body.cue", "add.cue", "tables.cue")}
    refusal = "aliases: field not allowed:" if lane == "candidate" else None
    out = p.run(lane, cue, "policy-raw", ["export"], files, refusal=refusal)
    if refusal:
        staged = projection.render("canonical").encode()
        assert len(staged) <= 65536
        out = p.run(lane, cue, "policy-staged", ["export"], {"schema.cue": files["schema.cue"], "pratt-verifier-meet.cue": staged})
    assert len(out) <= 65536 and sha(encode(json.loads(out))) == FULL
    recovered = p.run("native", cli, "add-recovery", [], package | {"owner.cue": add})
    assert len(recovered) <= 65536 and sha(encode(json.loads(recovered))) == ADD
    assert len(p.rows) == (8 if refusal else 7)
    return [row | {"pin": lane} for row in p.rows]


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, consumer, probe, prior, slots, reviewed, candidate, native, api, out = (Path(p).resolve() for p in sys.argv[1:])
    assert hashlib.sha256(consumer.read_bytes()).hexdigest() == CONSUMERS
    lib = runpy.run_path(str(consumer))
    assert len({reviewed, candidate, native, api}) == 4 and all(p.is_file() for p in (reviewed, candidate, native, api))
    for path, name in ((probe, "pratt-raw-probe.py"), (prior, "replay-pratt-owner-phases.py")):
        assert lib["sha"](path.read_bytes()) == lib["LOCKS"][name]
    owner = runpy.run_path(str(prior))
    locked = owner["locked"]
    locked(root / "spec-export/tests/pratt_policy.rs", owner["TEST"])
    src = {k: locked(root / name, sha) for k, (name, sha) in owner["SOURCES"].items()}
    src[lib["PACKAGE"]] = locked(root / lib["PACKAGE"], PACKAGE)
    owners = {name: src[k].decode() for k, (name, _) in owner["SOURCES"].items() if k != "schema.cue"}
    projection = runpy.run_path(str(probe))["Projection"](owners, locked(slots, owner["SLOTS"]).decode())
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for lane, cue in (("reviewed", reviewed), ("candidate", candidate)):
            p = lib["Processes"](Path(tmp) / lane)
            rows.extend(replay(p, lane, cue, api, native, src, lib, projection))
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Pratt guards: one reviewed, two candidate, six native API and six native CLI calls")


if __name__ == "__main__":
    main()
