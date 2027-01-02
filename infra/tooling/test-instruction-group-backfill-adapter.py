"""Guard Group backfill, exact opcode evidence and shell preparation."""

import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, original, adapter, matrix, candidate, reviewed, code, locks, recipe, owner = map(Path, sys.argv[1:])
    lib, tools, replay, owners = (runpy.run_path(str(p)) for p in (code, locks, recipe, owner))
    text = tools["locked"](original, replay["TEST"]).decode()
    source = {key: (root / name).read_bytes() for key, name in re.findall(r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', text)}
    inventory = text.split("const SITES:", 1)[1].split("fn wrap", 1)[0]
    sites = tuple(tuple(p.split("/")[1:]) for p in re.findall(r'"(/cases/[^"\n]+)"', inventory))
    missing, wrong, whole, _ = replay["fixtures"](lib["compact"], owners, sites)
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp).resolve()
        env = {"HOME": str(wd), "PATH": "/unusable", "CUE_REGISTRY": "none"}

        def run(tool, *args):
            return subprocess.run([tool, *args], cwd=wd, env=env, input=b"", capture_output=True, timeout=15)

        def checked(tool, *args):
            p = run(tool, *args)
            assert p.returncode == 0 and p.stdout and not p.stderr, p
            return p.stdout

        keys = zip("schema bridge core unary text first step right operand group module runtime context package binary".split(),
                   "SCHEMA BRIDGE CORE UNARY TEXT FIRST STEP RIGHT OPERAND GROUP MODULE RUNTIME SELECTOR PACKAGE BINARY".split(), strict=True)
        for name, key in keys:
            (wd / (name + ".cue")).write_bytes(source[key])
        raw = checked(candidate, "export", "package.cue", "binary.cue")
        (wd / "binary.json").write_bytes(lib["compact"](json.loads(raw)))
        (wd / "binary-placed.cue").write_bytes(checked(candidate, "import", "-p", "bootstrap", "-l",
                                                       "#InstructionBinaryTables:", "--outfile", "-", "binary.json"))
        tail = "text.cue first.cue step.cue right.cue operand.cue group.cue module.cue runtime.cue context.cue".split()
        full = [wd / n for n in lib["PREFIX"] + tail]
        shell = [wd / n for n in lib["PREFIX"] + ["module.cue", *(n for n in tail if n != "module.cue")]]

        def refuse(reason, role="baseline", action="export", args=full, tool=candidate):
            p = run(adapter, tool, role, action, *args)
            assert p.returncode == 125 and not p.stdout and reason in p.stderr, p
            assert not list(wd.glob("qualified-group-backfill-*"))

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"unapproved Group backfill role or operation", action="prepare-shell")
        refuse(b"unexpected Group backfill operands", role="shell-tuple", action="prepare-shell")
        refuse(b"unapproved Group backfill fixture bytes", role="shell-tuple", action="prepare-shell", args=shell)
        group = wd / "group.cue"
        group.write_bytes(missing)
        out = checked(adapter, candidate, "bypass-op", "export", *full[::-1])
        assert tools["digest"](lib["compact"](json.loads(out))) == tools["CANONICAL"]
        group.write_bytes(wrong)
        bad = run(adapter, candidate, "wrong-op", "export", *full)
        assert bad.returncode == 1 and not bad.stdout and bad.stderr.splitlines()[0] == lib["HEADING"], bad
        assert lib["LEAF"] in bad.stderr.splitlines()
        group.write_bytes(source["GROUP"])
        (wd / "context.cue").write_bytes(whole)
        meet = checked(adapter, candidate, "shell-tuple", "prepare-shell", *shell)
        assert tools["digest"](meet) == tools["MEET"]
        assert (wd / "bridge.cue").read_bytes() == source["BRIDGE"]
        assert not list(wd.glob("qualified-group-backfill-*"))
        for status, stdout, stderr in [(1, b"", lib["HEADING"] + b"\n"), (125, b"", bad.stderr), (1, b"{}", bad.stderr)]:
            try:
                lib["verify"]("wrong-op", status, stdout, stderr, tools)
            except ValueError:
                pass
            else:
                raise AssertionError("accepted invalid Group opcode refusal evidence")
        (wd / "context.cue").write_bytes(source["SELECTOR"])
        natural = checked(matrix, candidate, "current:right:natural", "export", *full)
        assert tools["digest"](lib["compact"](json.loads(natural))) == tools["CANONICAL"]
        selected = checked(candidate, "export", "-e", "#InstructionOperandCases", "schema.cue", "bridge.cue", "right.cue", "operand.cue", "group.cue")
        group.write_bytes(replay["source"](b"#InstructionOperandCases: " + lib["compact"](json.loads(selected))))
        (wd / "context.cue").write_bytes(source["TWICE"])
        forced = run(matrix, candidate, "selected-forced", "export", *full[::-1])
        assert forced.returncode == 1 and not forced.stdout, forced
        assert forced.stderr.splitlines()[0] == b"cases.sum: 2 errors in empty disjunction:"
        assert b'cases.sum.args.1.value.value.field: conflicting values "right" and "left":' in forced.stderr.splitlines()
        for role, args in (("selected-natural", full), ("selected-forced", [*full, wd / "extra.cue"])):
            refused = run(matrix, candidate, role, "export", *args)
            assert refused.returncode == 125 and not refused.stdout, refused
    print("Group backfill and matrix: exact inputs, refusal and recovered bridge guards passed")


if __name__ == "__main__":
    main()
