"""Compare fixed whole-owner omissions, never missing materialized JSON slots."""

import hashlib
import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


SOURCES = {
    "schema.cue": ("schema.cue", "3dd6b4f094e11f59a5a9e50ab9f44b78218722e4877eb555357d4a9821728ade"),
    "bridge.cue": ("pratt-lowering-fragments.cue", "c54992c5c17448814d96ccdc8da9ab7ac006f3f3526642ea814fb91954484c28"),
    "selector.cue": ("pratt-lowering.cue", "90824e2bf28fe0e184fbe472d1f70c3868c8e9b5328abd97be8d462c36b5fb9b"),
    "body.cue": ("pratt-lowering-body.cue", "b96f8d4efe40d3913c5cb8fb05c9f04d8dde840b3aaf70e01aa0659fffdf23ba"),
    "add.cue": ("pratt-add-policy.cue", "df8039b59562fbd1f704d45d68ef732009ffa71aea65c87ea9b42828c003f9ec"),
    "tables.cue": ("pratt-lowering-tables.cue", "1e6d3d0c26184b1b7829e81755543d2481fa78a6ada9c2c228faeb6de1e2f04f"),
}
TEST = "82c74f217b23e1fb16bb9430ee9cadf16e672a5bbb67788c3a96b06f6e479793"
PROBE = "233a6a44eb339a9547278207f6fd80b6cde84479d394499d8e466784b8fff517"
SLOTS = "9e73ef521f69ff19dc901a11cc01fd07c3f2cdf2926733ce2dda55fd6973498d"
CANONICAL = "39f72b603872cd912340738540edddaea7af240077fef8f0433a45907d22adf4"
FIELDS = {"body": "cases.action", "add": "cases.add", "tables": "aliases.parseIndex"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def locked(path, sha):
    data = path.read_bytes()
    if digest(data) != sha:
        raise ValueError(f"source changed: {path.name}")
    return data


def expected(lane, route, omitted, action, selector):
    """Return status, phase classification and, for refusal, the required heading."""
    blocked = lane == "candidate" and route == "raw" and omitted != "body"
    if blocked:
        heading = "cases.selectorAction: 9 errors in empty disjunction:" if omitted == "add" and selector else "aliases: field not allowed:"
        return 1, "closedness", heading
    if not omitted:
        return 0, "complete", None
    if action == "eval":
        return 0, "abstract", None
    field = "aliases.parseGroup" if omitted == "tables" and not selector else FIELDS[omitted]
    return 1, "incomplete", f"{field}: incomplete value "


def replay(work, pins, jq, raw_files, projection):
    rows = []
    for lane, cue in pins.items():
        home = work / lane
        home.mkdir()
        env = {"HOME": str(home), "PATH": "/unusable"}
        for name, data in raw_files.items():
            (home / name).write_bytes(data)
        for omitted in (None, *FIELDS):
            owner = SOURCES[omitted + ".cue"][0] if omitted else None
            staged = projection.stage(home / "pratt-verifier-meet.cue", "canonical", omit=owner).read_bytes()
            for route in ("raw", "staged"):
                files = {name: data for name, data in raw_files.items() if name != f"{omitted}.cue"} if route == "raw" else {
                    "schema.cue": raw_files["schema.cue"], "pratt-verifier-meet.cue": staged,
                }
                actions = [("export", None)]
                if omitted:
                    actions.extend([(op, FIELDS[omitted]) for op in ("eval", "export")])
                for reverse in (False, True):
                    operands = list(files)
                    if reverse:
                        operands.reverse()
                    for action, selector in actions:
                        flags = [action, "-e", selector] if selector else [action]
                        p = subprocess.run([cue, *flags, *(home / n for n in operands)], cwd=home, env=env,
                                           input=b"", capture_output=True, timeout=10, check=False)
                        status, phase, heading = expected(lane, route, omitted, action, selector)
                        key = (lane, route, omitted, reverse, action, selector)
                        assert p.returncode == status, (key, p.returncode, p.stderr[:500])
                        if status == 1:
                            assert not p.stdout and p.stderr, key
                            first = p.stderr.decode().splitlines()[0]
                            assert (first.startswith(heading) if phase == "incomplete" else first == heading), (key, first)
                            if phase == "closedness":
                                assert not any(": incomplete value " in line for line in p.stderr.decode().splitlines()), key
                        else:
                            assert p.stdout and not p.stderr, key
                            if phase == "complete":
                                sorted_json = subprocess.run([jq, "-S", "."], input=p.stdout, cwd=home, env=env,
                                                             capture_output=True, timeout=10, check=True)
                                assert not sorted_json.stderr and digest(sorted_json.stdout) == CANONICAL, key
                            elif omitted == "tables":
                                assert p.stdout == b'!=""\n', key
                            else:
                                assert p.stdout.startswith(b"{\n    op:    \"path\"") and b'"string"' in p.stdout and b"} | {" in p.stdout, key
                        rows.append({
                            "lane": lane, "route": route, "omitted": omitted, "reverse": reverse,
                            "argv": [*flags, *operands], "inputSha256": [digest(files[n]) for n in operands],
                            "status": status, "phase": phase, "heading": heading,
                            "stdoutSha256": digest(p.stdout), "stderrSha256": digest(p.stderr),
                        })
    return rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, probe, slots, reviewed, candidate, jq, output = (Path(p).resolve() for p in sys.argv[1:])
    assert reviewed != candidate and all(p.is_file() for p in (reviewed, candidate, jq))
    locked(root / "spec-export/tests/pratt_policy.rs", TEST)
    raw = {n: locked(root / source, sha) for n, (source, sha) in SOURCES.items()}
    owners = {source: raw[n].decode() for n, (source, _) in SOURCES.items() if n != "schema.cue"}
    locked(probe, PROBE)
    projection = runpy.run_path(str(probe))["Projection"](owners, locked(slots, SLOTS).decode())
    pins = {"reviewed": reviewed, "candidate": candidate}
    with tempfile.TemporaryDirectory() as directory:
        rows = replay(Path(directory), pins, jq, raw, projection)
    assert len(rows) == 80
    with output.open("x", encoding="utf-8") as stream:
        json.dump({"completeSortedSha256": CANONICAL, "observations": rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Pratt whole-owner phase replay: 40 reviewed calls and 40 candidate calls")


if __name__ == "__main__":
    main()
