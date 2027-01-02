"""Check that only the owned Right Field tuple reaches its declared phase."""

import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, original, adapter, candidate, reviewed, code, locks, replay = map(Path, sys.argv[1:])
    lib, tools, recipe = (runpy.run_path(str(p)) for p in (code, locks, replay))
    text = tools["locked"](original, recipe["TEST"]).decode()
    src = {key: (root / name).read_bytes() for key, name in re.findall(r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', text)}
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp).resolve()
        env = {"HOME": str(wd), "PATH": "/unusable", "CUE_REGISTRY": "none"}

        def run(tool, *args):
            return subprocess.run([tool, *args], cwd=wd, env=env, input=b"", capture_output=True, timeout=15)

        def checked(*args):
            result = run(candidate, *args)
            assert result.returncode == 0 and result.stdout and not result.stderr, result
            return result.stdout

        def place(label, data):
            (wd / "data.json").write_bytes(data)
            return checked("import", "-p", "bootstrap", "-l", label + ":", "--outfile", "-", "data.json")

        for n, key in zip("schema bridge core unary text first step right module operand group runtime package binary context".split(),
                          "SCHEMA BRIDGE CORE UNARY TEXT FIRST STEP OWNER MODULE OPERAND GROUP RUNTIME PACKAGE BINARY SELECTOR".split(), strict=True):
            (wd / (n + ".cue")).write_bytes(src[key])
        raw = checked("export", "package.cue", "binary.cue")
        (wd / "binary-placed.cue").write_bytes(place("#InstructionBinaryTables", raw))
        args = [wd / n for n in lib["ORDER"]]

        def refuse(message, role="live-natural", action="export", argv=args, tool=candidate):
            result = run(adapter, tool, role, action, *argv)
            assert result.returncode == 125 and not result.stdout and message in result.stderr, result
            assert not list(wd.glob("qualified-right-selection-*"))

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"unapproved Right Field selection role or operation", action="eval")
        refuse(b"unapproved Right Field selection role or operation", role="all-left")
        refuse(b"unexpected Right Field selection operands", argv=args[:-1])
        refuse(b"unapproved Right Field selection fixture bytes", role="selected-forced")
        ok = run(adapter, candidate, "live-natural", "export", *args)
        assert ok.returncode == 0 and ok.stdout and not ok.stderr, ok
        # This fixture checks the diagnostic dispatch only. Cargo derives and
        # imports the actual same-run native API bytes.
        data = b'{\n  "field": "right"\n}\n'
        (wd / "right.cue").write_bytes(place("#InstructionRightField", data))
        (wd / "context.cue").write_bytes(src["TWICE"])
        conflict = run(adapter, candidate, "selected-forced", "export", *args[::-1])
        assert conflict.returncode == 1 and not conflict.stdout and conflict.stderr.splitlines()[0] == recipe["LEAF"].encode(), conflict
        assert not list(wd.glob("qualified-right-selection-*"))
        for status, stdout, stderr in (
            (1, b"", b"cases.sum.args: field not allowed:\n"),
            (125, b"", conflict.stderr),
            (1, b"{}", conflict.stderr),
        ):
            try:
                lib["verify"]("selected-forced", status, stdout, stderr, tools, recipe, ())
            except ValueError as error:
                assert str(error) == "expected exact Right Field selection refusal", error
            else:
                raise AssertionError("accepted wrong phase or failure stdout")
    print("Right Field selection: exact setup and local-list refusal guards passed")


if __name__ == "__main__":
    main()
