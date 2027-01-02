"""Check Right Operand bypass roles, fail-stop diagnostics and whole outputs."""

import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, adapter, matrix, candidate, reviewed, code, locks, backfill, phases = map(Path, sys.argv[1:])
    lib, tools, recipe, contexts = (runpy.run_path(str(p)) for p in (code, locks, backfill, phases))
    sources = {
        "schema": "schema", "bridge": "lowering-fragments", "core": "instruction-core-cases",
        "unary": "instruction-unary-tables", "text": "instruction-module-text", "first": "instruction-module-first",
        "step": "instruction-module-step", "module": "instruction-module", "group": "instruction-operand-cases",
        "runtime": "instruction-binary-runtime", "right": "instruction-right-field", "operand": "instruction-right-operand",
        "package": "native-policy-package", "binary": "instruction-binary-tables",
    }
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp).resolve()
        env = {"HOME": str(wd), "PATH": "/unusable", "CUE_REGISTRY": "none"}

        def run(tool, *args):
            return subprocess.run([tool, *args], cwd=wd, env=env, input=b"", capture_output=True, timeout=15)

        def checked(tool, *args):
            p = run(tool, *args)
            assert p.returncode == 0 and p.stdout and not p.stderr, p
            return p.stdout

        for name, source in sources.items():
            (wd / (name + ".cue")).write_bytes((root / (source + ".cue")).read_bytes())
        raw = checked(candidate, "export", "package.cue", "binary.cue")
        (wd / "data.json").write_bytes(lib["compact"](json.loads(raw)))
        binary = checked(candidate, "import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-", "data.json")
        (wd / "binary-placed.cue").write_bytes(binary)
        (wd / "context.cue").write_bytes(contexts["contexts"](recipe, lib["compact"]))
        args = [wd / n for n in lib["PREFIX"] + ["right.cue"] + lib["SUFFIX"]]
        other = [wd / n for n in lib["PREFIX"] + ["operand.cue"] + lib["SUFFIX"]]
        full = [wd / n for n in lib["PREFIX"] + ["right.cue", "operand.cue"] + lib["SUFFIX"]]

        def refuse(reason, role="bypass-missing-R", action="export", argv=args, tool=candidate):
            p = run(adapter, tool, role, action, *argv)
            assert p.returncode == 125 and not p.stdout and reason in p.stderr, p
            assert not list(wd.glob("qualified-operand-phase-*"))

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"unapproved Right Operand phase role or operation", action="eval")
        refuse(b"unexpected Right Operand phase operands", argv=other)
        refuse(b"unexpected Right Operand phase operands", role="shell-prepare", argv=full[::-1])
        refuse(b"unapproved Right Operand phase fixture bytes", role="long-field", argv=full)
        a = checked(adapter, candidate, "bypass-missing-R", "export", *args)
        b = checked(adapter, candidate, "bypass-missing-Right", "export", *other[::-1])
        assert json.loads(a) == json.loads(b)
        (wd / "context.cue").write_bytes((root / "lowering.cue").read_bytes())
        (wd / "operand.cue").write_bytes(recipe["source"]("#InstructionRightOperand:" + lib["compact"](contexts["wrapper"]("")).decode()))
        bad = run(adapter, candidate, "empty-field", "export", *full)
        assert bad.returncode == 1 and not bad.stdout and bad.stderr.startswith(lib["ENCLOSING"]), bad
        for role, status, stdout, stderr in (
            ("empty-field", 125, b"", bad.stderr),
            ("empty-field", 1, b"{}", bad.stderr),
            ("bypass-missing-R", 0, lib["compact"]({}), b""),
        ):
            try:
                lib["verify"](role, status, stdout, stderr, tools)
            except ValueError:
                pass
            else:
                raise AssertionError("Right Operand phase drift accepted")
        (wd / "operand.cue").write_bytes((root / "instruction-right-operand.cue").read_bytes())
        live = checked(matrix, candidate, "current:right:natural", "export", *full[::-1])
        assert tools["digest"](lib["compact"](json.loads(live))) == tools["CANONICAL"]
        # Only guard setup authors the selected value. Rust supplies its actual
        # API-backed, whole-wrapper import in each order.
        (wd / "data.json").write_text(json.dumps(contexts["wrapper"]("right"), sort_keys=True, indent=2) + "\n")
        (wd / "operand.cue").write_bytes(checked(candidate, "import", "-p", "bootstrap", "-l",
                                                 "#InstructionRightOperand:", "--outfile", "-", "data.json"))
        (wd / "context.cue").write_bytes((root / "tests/valid/lowering-left-twice.cue").read_bytes())
        out = run(matrix, candidate, "selected-forced", "export", *full)
        assert out.returncode == 1 and not out.stdout, out
        assert out.stderr.splitlines()[0] == b"cases.sum: 2 errors in empty disjunction:"
        assert b'cases.sum.args.1.value.value.field: conflicting values "right" and "left":' in out.stderr.splitlines()
        for role, args, heading in (
            ("current:right:baseline", full, b"unapproved Right Operand matrix context"),
            ("current:right:mask-3", full, b"unapproved Right Operand matrix context"),
            ("selected-natural", full, b"unapproved selected Right Operand fixture bytes"),
            ("selected-forced", [*full, wd / "extra.cue"], b"unexpected Right Operand matrix operands"),
        ):
            out = run(matrix, candidate, role, "export", *args)
            assert out.returncode == 125 and not out.stdout and heading in out.stderr, out
        assert not list(wd.glob("qualified-operand-matrix-*"))
    print("Right Operand phases and matrix: exact setup, whole-value and diagnostic guards passed")


if __name__ == "__main__":
    main()
