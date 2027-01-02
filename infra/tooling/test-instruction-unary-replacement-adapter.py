"""Keep Unary byte admission, inspection, and incomplete export independent."""

import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, adapter, candidate, reviewed, code, locks, fixture = (Path(p).resolve() for p in sys.argv[1:])
    lib, tools, unary = (runpy.run_path(str(p)) for p in (code, locks, fixture))
    sources = {
        "schema": "schema", "bridge": "lowering-fragments", "core": "instruction-core-cases",
        "selector": "lowering", "module-text": "instruction-module-text", "module": "instruction-module",
        "first": "instruction-module-first", "step": "instruction-module-step", "right": "instruction-right-field",
        "operand": "instruction-right-operand", "group": "instruction-operand-cases", "runtime": "instruction-binary-runtime",
        "package": "native-policy-package", "table": "instruction-binary-tables", "raw": "instruction-unary-tables",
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
        data = checked(candidate, "export", "package.cue", "table.cue")
        (wd / "binary.json").write_bytes(data)
        binary = checked(candidate, "import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-", "binary.json")
        (wd / "binary-placed.cue").write_bytes(binary)
        absence = [wd / name for name in lib["FORWARD"]]
        positive = [*absence, wd / "raw.cue"]
        partial = wd / "partial.json"
        tree = unary["unary"]()
        del tree["aliases"]["negate"]
        partial.write_bytes(lib["encoded"](tree))
        single = [*absence, partial]

        def refuse(message, role="natural-live", action="export", args=positive, tool=candidate):
            p = run(adapter, tool, role, action, *args)
            assert p.returncode == 125 and not p.stdout and message in p.stderr, p
            assert not list(wd.glob("qualified-unary-*"))

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"wrong Unary replacement phase", action="eval")
        refuse(b"unapproved Unary replacement role", role="historical")
        refuse(b"unexpected full operand order", role="missing-all", action="eval", args=positive)
        refuse(b"unexpected full operand order", args=[positive[1], positive[0], *positive[2:]])
        refuse(b"unapproved Unary provider", role="missing-length", action="eval", args=single)
        raw = run(candidate, "export", *absence)
        assert raw.returncode == 1 and not raw.stdout
        assert raw.stderr.startswith(b"#InstructionLowering.aliases.length: field not allowed:")
        first = checked(adapter, candidate, "natural-live", "export", *positive)
        inspected = checked(adapter, candidate, "missing-all", "eval", *absence)
        failed = run(adapter, candidate, "missing-negate", "export", *single)
        assert failed.returncode == 1 and not failed.stdout
        assert failed.stderr.startswith(b'aliases.negate: incomplete value !="":')
        assert not list(wd.glob("qualified-unary-*"))
        for role, action, status, stdout, stderr in (
            ("missing-all", "eval", 0, first, b""),
            ("missing-negate", "eval", 0, inspected, b""),
            ("missing-negate", "export", 1, b"", raw.stderr),
            ("missing-length", "export", 1, b"", failed.stderr),
            ("missing-negate", "export", 125, b"", failed.stderr),
            ("missing-negate", "export", 1, first, failed.stderr),
            ("missing-negate", "export", 1, b"", failed.stderr + b"extra: field not allowed:\n"),
        ):
            try:
                lib["verify"](role, action, status, stdout, stderr, tools, unary)
            except ValueError:
                pass
            else:
                raise AssertionError("accepted another phase, slot, or diagnostic")
        for stream, size in (("stdout", lib["INSPECT_LIMIT"] + 1), ("stderr", tools["LIMIT"])):
            cmd = [sys.executable, "-I", "-B", "-c", f"import sys; sys.{stream}.buffer.write(b'x' * {size})"]
            try:
                lib["inspect_child"](cmd, env, tools)
            except ValueError as error:
                assert str(error) == "Unary inspection output exceeded cap", error
            else:
                raise AssertionError("accepted a capped or oversized inspection")
    print("Unary replacement: complete, inspectable, and exact-path refusal guards passed")


if __name__ == "__main__":
    main()
