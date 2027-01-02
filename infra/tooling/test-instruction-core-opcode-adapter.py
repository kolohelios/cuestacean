"""Check the exact Core body roles and distinguish full opcode diagnostics."""

import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, adapter, candidate, reviewed, code, locks, replay = map(Path, sys.argv[1:])
    lib, tools, recipe = (runpy.run_path(str(p)) for p in (code, locks, replay))
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp).resolve()
        env = {"HOME": str(wd), "PATH": "/unusable", "CUE_REGISTRY": "none"}

        def run(tool, *args):
            return subprocess.run([tool, *args], cwd=wd, env=env, input=b"", capture_output=True, timeout=15)

        def checked(tool, *args):
            p = run(tool, *args)
            assert p.returncode == 0 and p.stdout and not p.stderr, p
            return p.stdout

        for name, source in recipe["FILES"].items():
            (wd / name).write_bytes((root / source).read_bytes())
        raw = checked(candidate, "export", "package.cue", "binary.cue")
        (wd / "binary.json").write_bytes(raw)
        (wd / "binary-placed.cue").write_bytes(checked(candidate, "import", "-p", "bootstrap", "-l",
                                                       "#InstructionBinaryTables:", "--outfile", "-", "binary.json"))
        data = wd / "body.json"
        args = [wd / n for n in lib["ORDER"]]
        tree = recipe["baseline"]()
        data.write_bytes(lib["compact"](tree))

        def refuse(message, role="repaired-path", action="export", argv=args, tool=candidate):
            out = run(adapter, tool, role, action, *argv)
            assert out.returncode == 125 and not out.stdout and message in out.stderr, out

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"unapproved Core opcode role or operation", action="eval")
        refuse(b"unexpected Core opcode operands", argv=args[::-1])
        refuse(b"unapproved Core opcode body", role="nested-opcode")
        fixed = checked(adapter, candidate, "repaired-path", "export", *args)
        assert tools["digest"](lib["compact"](json.loads(fixed))) == tools["CANONICAL"]
        tree["cases"]["text"]["args"][0]["op"] = "unknownCoreOpcode"
        data.write_bytes(lib["compact"](tree))
        nested = run(adapter, candidate, "nested-opcode", "export", *args)
        assert nested.returncode == 1 and not nested.stdout and nested.stderr.splitlines()[0] == lib["NESTED"], nested
        assert not list(wd.glob("qualified-core-opcode-*"))
        for role, status, stdout, stderr in (
            ("root-opcode", 1, b"", nested.stderr),
            ("nested-opcode", 1, b"", recipe["ALIAS"].encode() + b"\n"),
            ("nested-opcode", 125, b"", nested.stderr),
            ("nested-opcode", 1, b"{}", nested.stderr),
            ("nested-opcode", 1, b"", nested.stderr + recipe["ARG_CONFLICT"].encode() + b"\n"),
        ):
            try:
                lib["verify"](role, status, stdout, stderr, tools, recipe)
            except ValueError:
                pass
            else:
                raise AssertionError("accepted the wrong Core diagnostic phase")
    print("Core opcode: exact body routing, full diagnostic split and whole-value guards passed")


if __name__ == "__main__":
    main()
