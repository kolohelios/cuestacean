"""Replay the exact positive Pratt consumer tuples without replacing any raw owner with DATA."""

import hashlib
import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


LOCKS = {
    "pratt-raw-probe.py": "233a6a44eb339a9547278207f6fd80b6cde84479d394499d8e466784b8fff517",
    "pratt-verifier-stage.py": "439f28530647b637bae3403f143b626c4d23c71040a26018b8b39a0995110620",
    "replay-pratt-owner-phases.py": "487cf935e81c154fbc1d2f6ff7c2c70f6647de1479c196bceccc0bdcc4f6fd1b",
}
PACKAGE = "native-policy-package.cue"
COMPOSE = "compose-policy.jq"
FORCED = "tests/valid/pratt-lowering-no-increment.cue"
MATRIX = (
    ("renamed-policy", "renamed-body.cue", "tables.cue", False),
    ("raw-policy", "body.cue", "tables.cue", False),
    ("forced-policy", "body.cue", "tables.cue", True),
    ("materialized-policy", None, "full.json", False),
    ("raw-tables", "body.cue", "raw-tables.cue", False),
    ("placed-tables", "body.cue", "native-tables.json", False),
    ("forced-raw-tables", "body.cue", "raw-tables.cue", True),
    ("forced-placed-tables", "body.cue", "native-tables.json", True),
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


class Processes:
    def __init__(self, home):
        self.home = home
        home.mkdir()
        self.rows = []
        self.env = {"HOME": str(home), "PATH": "/unusable"}

    def run(self, role, tool, label, flags, files, *, reverse=False, refusal=None):
        names = list(files)
        if reverse:
            names.reverse()
        for name in names:
            (self.home / name).write_bytes(files[name])
        p = subprocess.run([tool, *flags, *(str(self.home / n) for n in names)],
                           cwd=self.home, env=self.env, input=b"",
                           capture_output=True, timeout=12, check=False)
        if refusal:
            assert p.returncode == 1 and not p.stdout and p.stderr.startswith(refusal.encode() + b"\n"), (role, label, p.returncode, p.stderr[:300])
        else:
            assert p.returncode == 0 and p.stdout and not p.stderr, (role, label, p.returncode, p.stderr[:300])
        flags = [Path(f).name if f.startswith(str(self.home) + "/") else f for f in flags]
        self.rows.append({
            "lane": role, "case": label, "argv": [*flags, *names], "reverse": reverse,
            "status": p.returncode, "heading": refusal, "inputs": [sha(files[n]) for n in names],
            "stdoutSha256": sha(p.stdout), "stderrSha256": sha(p.stderr),
        })
        return p.stdout


def build_data(p, native, jq, source):
    files = {"package.cue": source[PACKAGE]}
    pieces = []
    for name in ("body.cue", "add.cue", "tables.cue"):
        out = p.run("native", native, "prepare-" + name, [], files | {"owner.cue": source[name]})
        pieces.append(canonical(json.loads(out)))
    table_data = out  # Last export: the actual native table module bytes.
    assert len(table_data) == 2779  # The native library receipt in pratt_tables.rs.
    (p.home / COMPOSE).write_bytes(source[COMPOSE])
    flags = ["-s", "-S", "-f", str(p.home / COMPOSE)]
    left = p.run("jq", jq, "body-add", flags, {"left.json": pieces[0], "right.json": pieces[1]})
    full = p.run("jq", jq, "complete-data", flags, {"left.json": canonical(json.loads(left)), "right.json": pieces[2]})
    for reverse in (False, True):
        renamed = p.run("native", native, "renamed-body", [], files | {"owner.cue": source["renamed-body.cue"]}, reverse=reverse)
        assert canonical(json.loads(renamed)) == pieces[0]
    # The table test passes library-format bytes; it does not reserialize.
    return {"full.json": canonical(json.loads(full)), "native-tables.json": table_data}


def renamed_projection(probe, projection, body, renamed):
    # Preserve the actual renamed owner bytes (apart from its root reference)
    # and update only the fixed field projection's private owner reference.
    raw = projection.render("canonical")
    owner = probe["replace_once"](probe["package_body"](body), "\n#PrattLoweringBody\n", "")
    renamed_owner = probe["replace_once"](probe["package_body"](renamed), "\n#OtherBody\n", "")
    assert raw.count(owner) == 1
    start = raw.index(owner)
    before, after = raw[:start], raw[start + len(owner):]
    assert "#PrattLoweringBody" not in before and after.count("#PrattLoweringBody") == len(projection.body_cases) + 1
    return before + renamed_owner + after.replace("#PrattLoweringBody", "#OtherBody")


def compare(p, pins, jq, source, probe, projection, materialized, run_stage):
    for case, body, tables, forced in MATRIX:
        context = "no-increment" if forced else "canonical"
        reference = probe["POLICY_RECEIPTS"][context][1]
        files = {k: source[k] for k in ("schema.cue", "bridge.cue", "selector.cue")}
        if body:
            files |= {body: source[body], "add.cue": source["add.cue"]}
        files[tables] = (materialized | source)[tables]
        if forced:
            files["context.cue"] = source[FORCED]
        if body:
            if body == "renamed-body.cue":
                staged = renamed_projection(probe, projection, source["body.cue"].decode(), source[body].decode())
            elif tables == "native-tables.json":
                (p.home / tables).write_bytes(materialized[tables])
                staged = projection.render(context, omit=probe["TABLES"], context=run_stage["object_operand"](p.home / tables))
            else:
                staged = projection.render(context)
            staged = staged.encode()
            assert len(staged) <= probe["LIMIT"]
        for reverse in (False, True):
            for lane, cue in pins:
                refused = lane == "candidate" and body is not None
                out = p.run(lane, cue, case + "-raw", ["export"], files, reverse=reverse,
                            refusal="aliases: field not allowed:" if refused else None)
                if refused:
                    out = p.run(lane, cue, case + "-staged", ["export"], {"schema.cue": files["schema.cue"], "pratt-verifier-meet.cue": staged}, reverse=reverse)
                key = (lane, case, reverse)
                value = json.loads(out)
                assert len(value["cases"]) == 40 and len(value["aliases"]) == 7, key
                if forced:
                    assert value["cases"]["add"] == {"op": "lower", "field": "left"}, key
                else:
                    assert value["cases"]["add"]["op"] == "concat", key
                result = subprocess.run([jq, "-S", "."], cwd=p.home, env=p.env, input=out,
                                        capture_output=True, timeout=10, check=True)
                assert not result.stderr and sha(result.stdout) == reference, key


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, probe_path, stage_path, prior, slots, reviewed, candidate, native, jq, out = (Path(x).resolve() for x in sys.argv[1:])
    assert len({reviewed, candidate, native, jq}) == 4 and all(t.is_file() for t in (reviewed, candidate, native, jq))
    for path, role in zip((probe_path, stage_path, prior), LOCKS, strict=True):
        assert sha(path.read_bytes()) == LOCKS[role]
    probe, stage, owner = (runpy.run_path(str(f)) for f in (probe_path, stage_path, prior))
    locked = owner["locked"]
    locked(root / "spec-export/tests/pratt_policy.rs", owner["TEST"])
    locked(root / "spec-export/tests/pratt_tables.rs", "6de8dd80bb9ec8907172a18b0001f2e058fda8b9a5f512a29895b4e9ff85737f")
    source = {n: locked(root / path, digest) for n, (path, digest) in owner["SOURCES"].items()}
    source |= {
        PACKAGE: locked(root / PACKAGE, "a93d2b02de3194196c0dab5ae5d39382721fe78329dd2ffb6f5b7915fc7644c8"),
        COMPOSE: locked(root / COMPOSE, "4ef1cbfac884f91ec2bb21a6b4cf07336b17fb251d557888a79a3cb15e8013c7"),
        FORCED: locked(root / FORCED, stage["LOCKED_SOURCE"][Path(FORCED).name]),
        "raw-tables.cue": source["tables.cue"],
    }
    rename = source["body.cue"]
    for a, b in ((b"#PrattLoweringBody", b"#OtherBody"), (b"let L", b"let LeftLeaf"),
                 (b"let R", b"let RightLeaf"), (b"[L,", b"[LeftLeaf,"), (b", R]", b", RightLeaf]")):
        assert a in rename
        rename = rename.replace(a, b)
    source["renamed-body.cue"] = rename
    owners = {f: source[n].decode() for n, (f, _) in owner["SOURCES"].items() if n != "schema.cue"}
    owners[FORCED] = source[FORCED].decode()
    projection = probe["Projection"](owners, locked(slots, owner["SLOTS"]).decode())
    with tempfile.TemporaryDirectory() as temp:
        p = Processes(Path(temp) / "policy-consumers")
        materialized = build_data(p, native, jq, source)
        compare(p, (("reviewed", reviewed), ("candidate", candidate)), jq, source, probe, projection, materialized, stage)
    assert len(p.rows) == 53
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": p.rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Pratt consumer replay: 46 Go calls, five native exports and two compositions")


if __name__ == "__main__":
    main()
