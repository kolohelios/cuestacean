"""Verify the scoped omission budget, diagnostic contract and candidate inputs."""

import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, adapter, candidate, reviewed, code, locks = map(Path, sys.argv[1:])
    lib, tools = (runpy.run_path(str(p)) for p in (code, locks))
    names = {
        "schema": "schema", "bridge": "lowering-fragments", "module": "instruction-module",
        "core": "instruction-core-cases", "text": "instruction-module-text", "unary": "instruction-unary-tables",
        "right": "instruction-right-field", "operand": "instruction-right-operand", "group": "instruction-operand-cases",
        "runtime": "instruction-binary-runtime", "binary-package": "native-policy-package",
        "binary-raw": "instruction-binary-tables", "context": "lowering",
    }
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp).resolve()
        env = {"HOME": str(wd), "PATH": "/unusable", "CUE_REGISTRY": "none"}

        def run(tool, *args):
            return subprocess.run([tool, *args], cwd=wd, env=env, input=b"", capture_output=True, timeout=15)

        def checked(*args):
            p = run(candidate, *args)
            assert p.returncode == 0 and p.stdout and not p.stderr, p
            return p.stdout

        def place(label, data):
            (wd / "data.json").write_bytes(data)
            return checked("import", "-p", "bootstrap", "-l", label + ":", "--outfile", "-", "data.json")

        for name, source in names.items():
            (wd / (name + ".cue")).write_bytes((root / (source + ".cue")).read_bytes())
        binary = checked("export", "binary-package.cue", "binary-raw.cue")
        (wd / "binary-placed.cue").write_bytes(place("#InstructionBinaryTables", binary))
        args = [wd / n for n in [*lib["ORDER"], "context.cue"]]

        def refuse(message, role="neither", action="eval", operands=args, tool=candidate):
            p = run(adapter, tool, role, action, *operands)
            assert p.returncode == 125 and not p.stdout and message in p.stderr, p
            assert not list(wd.glob("qualified-cursor-phase-*"))

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"unapproved cursor phase role", role="complete")
        refuse(b"unapproved cursor phase operation", action="export")
        refuse(b"unexpected cursor phase operands", role="empty-first")
        refuse(b"unexpected cursor phase operands", operands=[args[1], args[0], *args[2:]])
        (wd / "step.cue").write_bytes(place("#InstructionModuleStep", b'{"op":"nextRule"}'))
        (wd / "first.cue").write_bytes(place("#InstructionModuleFirst", b'{}'))
        pair = [*args[:-1], wd / "first.cue", wd / "step.cue", args[-1]]
        refuse(b"unapproved cursor phase fixture bytes", role="unknown-first", operands=pair)
        out = run(adapter, candidate, "empty-first", "eval", *pair[::-1])
        assert out.returncode == 0 and 65536 < len(out.stdout) < 131072 and not out.stderr, out
        (wd / "first.cue").write_bytes(place("#InstructionModuleFirst", b'{"op":"unknownEndpoint"}'))
        conflict = run(adapter, candidate, "unknown-first", "export", *pair)
        assert conflict.returncode == 1 and not conflict.stdout and lib["FIRST_WITNESS"] in conflict.stderr.splitlines(), conflict
        assert not list(wd.glob("qualified-cursor-phase-*"))

        def reject(role, status, stdout, stderr, message):
            try:
                lib["verify"](role, status, stdout, stderr, tools["require"])
            except ValueError as error:
                assert message in str(error), error
            else:
                raise AssertionError("cursor phase drift accepted")

        reject("empty-step", 0, out.stdout, b"", "public cursor inspection differs")
        reject("empty-first", 0, out.stdout.split(b"\nmodule: [")[0], b"", "missing public Module inspection")
        reject("unknown-first", 1, b"", lib["ERRORS"]["unknown-first"] + b"\n", "exact First opcode witness")
        reject("unknown-first", 125, b"", conflict.stderr, "exact cursor refusal phase")
        reject("unknown-first", 1, b"{}", conflict.stderr, "exact cursor refusal phase")
        reject("unknown-step", 1, b"", conflict.stderr, "exact cursor refusal phase")
    print("Cursor phases: exact candidate input, successful inspection and refusal guards passed")


if __name__ == "__main__":
    main()
