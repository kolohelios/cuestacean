"""Exercise the exact Right Field backfill and historical boundary guards."""

import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, original, adapter, matrix, candidate, reviewed, code, locks, recipe = map(Path, sys.argv[1:])
    lib, tools, historic = (runpy.run_path(str(p)) for p in (code, locks, recipe))
    text = tools["locked"](original, historic["TEST"]).decode()
    src = {key: (root / name).read_bytes() for key, name in re.findall(r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', text)}
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp).resolve()
        env = {"HOME": str(wd), "PATH": "/unusable", "CUE_REGISTRY": "none"}

        def run(tool, *args):
            return subprocess.run([tool, *args], cwd=wd, env=env, input=b"", capture_output=True, timeout=15)

        def checked(tool, *args):
            result = run(tool, *args)
            assert result.returncode == 0 and result.stdout and not result.stderr, result
            return result.stdout

        for n, source in zip("schema bridge core unary text first step module operand group runtime package binary".split(),
                             "SCHEMA BRIDGE CORE UNARY TEXT FIRST STEP MODULE OPERAND GROUP RUNTIME PACKAGE BINARY".split(), strict=True):
            (wd / (n + ".cue")).write_bytes(src[source])
        (wd / "context.cue").write_bytes(historic["context"]())
        raw = checked(candidate, "export", "package.cue", "binary.cue")
        (wd / "data.json").write_bytes(raw)
        (wd / "binary-placed.cue").write_bytes(checked(candidate, "import", "-p", "bootstrap", "-l",
                                                       "#InstructionBinaryTables:", "--outfile", "-", "data.json"))
        current = [wd / n for n in lib["ORDERS"]["current"]]
        legacy = [wd / n for n in lib["ORDERS"]["historical"]]

        def refuse(reason, role="current", action="export", argv=current, tool=candidate):
            result = run(adapter, tool, role, action, *argv)
            assert result.returncode == 125 and not result.stdout and reason in result.stderr, result
            assert not list(wd.glob("qualified-right-field-*"))

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"unapproved Right Field backfill role or operation", action="eval")
        refuse(b"unexpected Right Field backfill operands", role="historical")
        refuse(b"unexpected Right Field backfill operands", argv=[*current[:-1], wd / "right.cue", current[-1]])
        refuse(b"unapproved Right Field backfill fixture bytes", role="historical", argv=legacy)
        out = checked(adapter, candidate, "current", "export", *current)
        (wd / "bridge.cue").write_bytes(historic["original_bridge"](src))
        refuse(b"unapproved Right Field backfill fixture bytes")
        old = checked(adapter, candidate, "historical", "export", *legacy[::-1])
        assert json.loads(out) == json.loads(old)
        assert not list(wd.glob("qualified-right-field-*"))
        changed = json.loads(out)
        changed["aliases"]["negate"] = True
        for status, stdout, want in [(1, b"", "expected complete"),
                                     (0, lib["compact"](changed), "independent all-left")]:
            try:
                lib["verify"](status, stdout, b"", tools)
            except ValueError as error:
                assert want in str(error), error
            else:
                raise AssertionError("Right Field backfill drift accepted")
        (wd / "context.cue").write_bytes(src["SELECTOR"])
        baseline = checked(matrix, candidate, "legacy:right:baseline", "export", *legacy)
        assert tools["digest"](lib["compact"](json.loads(baseline))) == tools["CANONICAL"]
        (wd / "bridge.cue").write_bytes(src["BRIDGE"])
        (wd / "right.cue").write_bytes(src["OWNER"])
        live = [*current[:8], wd / "right.cue", *current[8:]]
        natural = checked(matrix, candidate, "current:right:natural", "export", *live[::-1])
        assert json.loads(natural) == json.loads(baseline)
        for role, action, args, reason in (
            ("current:right:baseline", "export", live, b"unapproved Right Field matrix context"),
            ("current:left:natural", "export", live, b"unapproved Right Field matrix context"),
            ("current:right:mask-3", "export", live, b"unapproved Right Field matrix context"),
            ("current:right:mask-1", "export", live, b"unexpected Right Field matrix context bytes"),
            ("legacy:right:baseline", "export", legacy, b"unapproved Right Field matrix fixture bytes"),
            ("current:right:natural", "export", [*live, wd / "extra.cue"], b"unexpected Right Field matrix operands"),
            ("current:right:natural", "eval", live, b"unapproved Right Field matrix route or operation"),
        ):
            reject = run(matrix, candidate, role, action, *args)
            assert reject.returncode == 125 and not reject.stdout and reason in reject.stderr, reject
        assert not list(wd.glob("qualified-right-matrix-*"))
    print("Right Field backfill and matrix: exact setup and complete-policy guards passed")


if __name__ == "__main__":
    main()
