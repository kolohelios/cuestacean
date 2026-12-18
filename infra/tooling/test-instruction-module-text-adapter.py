"""Check that the two Module Text phases cannot satisfy each other."""

import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, original, adapter, candidate, reviewed, code, locks, replay = (Path(p).resolve() for p in sys.argv[1:])
    lib, tools, inspection = (runpy.run_path(str(p)) for p in (code, locks, replay))
    contract = inspection["text_contract"](tools["locked"](original, inspection["TEST"]))
    sources = {
        "schema": "schema", "bridge": "lowering-fragments", "core": "instruction-core-cases",
        "right": "instruction-right-field", "operand": "instruction-right-operand", "group": "instruction-operand-cases",
        "runtime": "instruction-binary-runtime", "unary": "instruction-unary-tables", "provider": "instruction-module-text",
        "first": "instruction-module-first", "step": "instruction-module-step", "module": "instruction-module",
        "policy": "lowering", "package": "native-policy-package", "table": "instruction-binary-tables",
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
        table = checked(candidate, "export", "package.cue", "table.cue")
        (wd / "binary.json").write_bytes(table)
        placed = checked(candidate, "import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-", "binary.json")
        (wd / "binary-placed.cue").write_bytes(placed)
        absence = [wd / name for name in lib["FORWARD"]]
        order = absence + [wd / "provider.cue"]

        def refuse(reason, tool=candidate, role="natural-live", action="export", args=order):
            p = run(adapter, tool, role, action, *args)
            assert p.returncode == 125 and not p.stdout and reason in p.stderr, p
            assert not list(wd.glob("qualified-text-*"))

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"wrong Module Text phase", role="absent-eval", args=absence)
        refuse(b"wrong Module Text phase", action="eval")
        refuse(b"unapproved Module Text role", role="historical")
        refuse(b"unexpected full operand order", role="absent-eval", action="eval")
        refuse(b"unexpected full operand order", args=[order[1], order[0], *order[2:]])
        refuse(b"unapproved Module Text provider or context bytes", role="empty-eval", action="eval")
        refuse(b"unapproved Module Text provider or context bytes", role="natural-placed")
        raw = run(candidate, "eval", *absence)
        assert raw.returncode == 1 and not raw.stdout
        assert raw.stderr.startswith(b"#InstructionLowering.aliases.length: field not allowed:")
        stdout = checked(adapter, candidate, "absent-eval", "eval", *absence)
        exported = checked(adapter, candidate, "natural-live", "export", *order)
        assert not list(wd.glob("qualified-text-*"))
        assert b"\nmodule: [" in stdout and exported.startswith(b"{")
        for data, role in ((exported, "absent-eval"), (stdout, "header-only-eval"), (stdout, "natural-live")):
            try:
                lib["verify"](data, role, contract, tools, inspection)
            except (ValueError, AssertionError, IndexError):
                pass
            else:
                raise AssertionError("accepted output from the wrong phase or fixture")
        for stream, size in (("stdout", 131073), ("stderr", 65536)):
            command = [sys.executable, "-I", "-B", "-c", f"import sys; sys.{stream}.buffer.write(b'x' * {size})"]
            try:
                lib["inspect_child"](command, env, tools["require"], tools["LIMIT"])
            except ValueError as error:
                assert str(error) == "Module Text inspection output exceeded cap", error
            else:
                raise AssertionError("accepted output beyond the inspection cap")
    print("Module Text guards: exact phase, role, input order, bounded and inspectable output")


if __name__ == "__main__":
    main()
