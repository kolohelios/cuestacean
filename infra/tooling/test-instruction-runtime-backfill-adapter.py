"""Check the candidate-specific Core bypass and Runtime rejection guards."""

import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, original, adapter, candidate, reviewed, code, locks = map(Path, sys.argv[1:])
    lib, tools = (runpy.run_path(str(p)) for p in (code, locks))
    text = original.read_text(encoding="utf-8")
    sources = {key: (root / name).read_bytes() for key, name in re.findall(r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', text)}
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp).resolve()
        env = {"HOME": str(wd), "PATH": "/unusable", "CUE_REGISTRY": "none"}

        def run(tool, *args):
            return subprocess.run([tool, *args], cwd=wd, env=env, input=b"", capture_output=True, timeout=15)

        def checked(tool, *args):
            p = run(tool, *args)
            assert p.returncode == 0 and p.stdout and not p.stderr, p
            return p.stdout

        names = zip("schema bridge unary text first step right r group runtime core module context package binary-owner".split(),
                    "SCHEMA BRIDGE UNARY TEXT FIRST STEP RIGHT R GROUP RUNTIME CORE MODULE SELECTOR PACKAGE BINARY".split(), strict=True)
        for name, key in names:
            (wd / (name + ".cue")).write_bytes(sources[key])
        raw = checked(candidate, "export", "package.cue", "binary-owner.cue")
        (wd / "binary.json").write_bytes(lib["compact"](json.loads(raw)))
        (wd / "binary.cue").write_bytes(checked(candidate, "import", "-p", "bootstrap", "-l",
                                                 "#InstructionBinaryTables:", "--outfile", "-", "binary.json"))
        full = [wd / n for n in "schema.cue bridge.cue unary.cue text.cue first.cue step.cue right.cue r.cue group.cue binary.cue runtime.cue core.cue module.cue context.cue".split()]
        shell = [wd / n for n in "schema.cue bridge.cue right.cue r.cue group.cue binary.cue runtime.cue core.cue unary.cue module.cue text.cue first.cue step.cue context.cue".split()]

        def refuse(reason, role="natural", action="export", argv=full, tool=candidate):
            p = run(adapter, tool, role, action, *argv)
            assert p.returncode == 125 and not p.stdout and reason in p.stderr, p
            assert not list(wd.glob("qualified-runtime-backfill-*"))

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"unapproved Runtime backfill role or operation", role="shell-restored")
        refuse(b"unexpected Runtime backfill operands", role="shell-restored", action="prepare-shell")
        refuse(b"unapproved Runtime backfill fixture bytes", role="shell-restored", action="prepare-shell", argv=shell)
        refuse(b"unexpected Runtime backfill operands", role="MissingRight-bypass")
        refuse(b"unapproved Runtime backfill fixture bytes", role="missing-core-bypass")
        old = b'op: "call", path: "runtime::text"'
        assert sources["CORE"].count(old) == 1
        partial = sources["CORE"].replace(old, b'path: "runtime::text"')
        (wd / "core.cue").write_bytes(partial)
        out = checked(adapter, candidate, "missing-core-bypass", "export", *full[::-1])
        assert json.loads(out)["cases"]["text"]["op"] == "call"
        assert (wd / "core.cue").read_bytes() == partial
        assert tools["digest"](lib["compact"](json.loads(out))) == tools["CANONICAL"]
        refuse(b"unapproved Runtime backfill fixture bytes", role="restored-core-bypass")
        for role, status, stdout, stderr in (
            ("unknown-runtime", 1, b"", lib["WRONG"] + b"\n"),
            ("unknown-runtime", 125, b"", lib["WRONG"] + b"\n" + lib["LEAF"] + b"\n"),
            ("missing-r-field-only", 1, b"{}", lib["MISSING"] + b"\n"),
            ("missing-core-bypass", 1, b"", b"cases.text: incomplete value\n"),
        ):
            try:
                lib["verify"](role, status, stdout, stderr, tools)
            except ValueError:
                pass
            else:
                raise AssertionError("accepted wrong Runtime phase")
    print("Runtime backfill: exact dependency tuple, staged Core fill and refusal guards passed")


if __name__ == "__main__":
    main()
