"""Exercise the exact adapter entry point against the fixed candidate."""

import copy
import itertools
import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, adapter, oracle, reviewed, slotlib = (Path(a).resolve() for a in sys.argv[1:])
    names = {"schema.cue": "schema.cue", "bridge.cue": "pratt-lowering-fragments.cue",
             "selector.cue": "pratt-lowering.cue", "body.cue": "pratt-lowering-body.cue",
             "add.cue": "pratt-add-policy.cue", "tables.cue": "pratt-lowering-tables.cue",
             "context.cue": "tests/valid/pratt-lowering-no-increment.cue"}
    files = {name: (root / path).read_bytes() for name, path in names.items()}
    renamed = files["body.cue"]
    for old, new in ((b"#PrattLoweringBody", b"#OtherBody"), (b"let L", b"let LeftLeaf"),
                     (b"let R", b"let RightLeaf"), (b"[L,", b"[LeftLeaf,"), (b", R]", b", RightLeaf]")):
        renamed = renamed.replace(old, new)
    files["renamed-body.cue"] = renamed
    files["raw-tables.cue"] = files["tables.cue"]
    want, fields = runpy.run_path(str(slotlib))["expected_tables"]((root / "spec-export/tests/pratt_tables.rs").read_bytes())
    files["native-tables.json"] = (json.dumps(want, sort_keys=True, indent=2) + "\n").encode()
    base = ("schema.cue", "bridge.cue", "selector.cue")
    owners = ("body.cue", "add.cue", "tables.cue")
    with tempfile.TemporaryDirectory(prefix="pratt-adapter-contract-") as scratch:
        work = Path(scratch).resolve()
        (work / "home").mkdir()
        for name, data in files.items():
            (work / name).write_bytes(data)

        def check(route, args, expected=0, *, heading=None, tool=oracle, action="export", reverse=False):
            argv = [str(work / name) for name in args]
            p = subprocess.run([adapter, tool, route, action, *(argv[::-1] if reverse else argv)],
                               cwd=work, env={"PATH": "/unusable", "HOME": str(work / "home")},
                               input=b"", capture_output=True, timeout=15, check=False)
            assert p.returncode == expected, (route, args, p.returncode, p.stderr[:300])
            if expected == 0:
                assert p.stdout and not p.stderr
            else:
                assert not p.stdout and p.stderr
                if heading:
                    assert heading.encode() in p.stderr.splitlines()[0], (route, args, p.stderr[:300])
            assert not list(work.glob("qualified-pratt-*.cue")), "leftover staged file"

        check("guard", base + owners)
        for reverse in (False, True):
            check("policy", base + ("renamed-body.cue", *owners[1:]), reverse=reverse)
            for suffix, (role, name) in itertools.product(((), ("context.cue",)),
                                                           (("policy", "tables.cue"), ("tables", "raw-tables.cue"),
                                                            ("tables", "native-tables.json"))):
                check(role, base + (*owners[:2], name) + suffix, reverse=reverse)
        check("owners", base + ("body.cue", "tables.cue"), 1, heading="cases.add: incomplete value ")
        check("owners", base + owners[:2], 1, heading="aliases.parseGroup: incomplete value ")
        for reverse in (False, True):
            check("tables", base + owners[:2], 1, heading="aliases.parseGroup: incomplete value ", reverse=reverse)
            for section, field in fields:
                partial = copy.deepcopy(want)
                del partial[section][field]
                (work / "missing.json").write_text(json.dumps(partial, separators=(",", ":"), sort_keys=True))
                check("tables", base + (*owners[:2], "missing.json"), 1,
                      heading=f"{section}.{field}: incomplete value ", reverse=reverse)

        check("guard", base + owners, 125, tool=reviewed, heading="wrong candidate tool identity")
        check("guard", base + owners, 125, action="eval", heading="unapproved operation")
        check("guard", base + owners, 125, reverse=True, heading="unexpected guard tuple")
        check("policy", base + ("add.cue", "body.cue", "tables.cue"), 125, heading="unexpected policy tuple")
        check("policy", base + (*owners, "missing.json"), 125, heading="unexpected policy tuple")
        for name in ("selector.cue", "context.cue", "native-tables.json"):
            (work / name).write_bytes(files[name] + b"\n")
            check("tables", base + (*owners[:2], "native-tables.json", "context.cue"),
                  125, heading=f"source bytes changed: {name}")
            (work / name).write_bytes(files[name])
        (work / "missing.json").write_bytes(b"{}\n")
        check("tables", base + (*owners[:2], "missing.json"), 125, heading="unapproved partial Tables bytes")
    print("Pratt adapter: 37 exact tuples, and setup rejection controls")


if __name__ == "__main__":
    main()
