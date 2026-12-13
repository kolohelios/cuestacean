"""Exercise native Runtime staging guards independently of the Rust dispatcher."""

import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, adapter, candidate, reviewed, code, locks, owners, runtime, tables, group = (Path(p).resolve() for p in sys.argv[1:])
    lib, *verify_tools = (runpy.run_path(str(p)) for p in (code, locks, owners, runtime, tables, group))
    sources = {
        "schema": "schema", "bridge": "lowering-fragments", "core": "instruction-core-cases",
        "unary": "instruction-unary-tables", "text": "instruction-module-text", "module": "instruction-module",
        "first": "instruction-module-first", "step": "instruction-module-step", "right": "instruction-right-field",
        "r": "instruction-right-operand", "group": "instruction-operand-cases", "runtime": "instruction-binary-runtime",
        "package": "native-policy-package", "table": "instruction-binary-tables", "context": "lowering",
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

        for dest, source in sources.items():
            (wd / (dest + ".cue")).write_bytes((root / (source + ".cue")).read_bytes())
        # Byte-admission fixture only; the Rust tests independently own native
        # production and import the actual API result without normalization.
        table = checked(candidate, "export", "package.cue", "table.cue")
        (wd / "data.json").write_bytes(lib["compact"](json.loads(table)))
        binary = checked(candidate, "import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-", "data.json")
        (wd / "binary.cue").write_bytes(binary)
        order = [wd / name for name in lib["ORDER"]]

        def refuse(reason, tool=candidate, role="live", effect="0", action="export", args=order):
            p = run(adapter, tool, role, effect, action, *args)
            assert p.returncode == 125 and not p.stdout and reason in p.stderr, p
            assert not list(wd.glob("qualified-runtime-*"))

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"unapproved operation", action="eval")
        refuse(b"unapproved native Runtime role", role="historical")
        refuse(b"unapproved source effect", role="preparation-live", effect="1")
        refuse(b"unexpected full operand order", role="baseline", args=order[::-1])
        refuse(b"unexpected full operand order", role="preparation-placed")
        refuse(b"source bytes changed", role="placed")
        refuse(b"source bytes changed: runtime.cue", effect="1")
        r = wd / "r.cue"
        original = r.read_bytes()
        r.write_bytes(original.replace(b"#InstructionRightField.field", b'"left"'))
        refuse(b"source bytes changed: r.cue", effect="0")
        refuse(b"unexpected full operand order", effect="6", args=[*order[:4], order[5], order[4], *order[6:]])
        r.write_bytes(original)
        raw = run(candidate, "export", *order)
        assert raw.returncode == 1 and not raw.stdout
        assert raw.stderr.startswith(b"#InstructionLowering.aliases.length: field not allowed:")
        stdout = checked(adapter, candidate, "preparation-live", "0", "export", *order)
        assert not list(wd.glob("qualified-runtime-*"))
        value = json.loads(stdout)
        for path, replacement, reason in (
            (("cases", "binaryRuntime", "parts", 1, "value"), "( ", "complete Runtime differs"),
            (("cases", "sum", "path"), "other", "complete Group differs"),
            (("aliases", "negate"), False, "unaffected policy differs"),
        ):
            parent = value
            for key in path[:-1]:
                parent = parent[key]
            old = parent[path[-1]]
            parent[path[-1]] = replacement
            try:
                lib["verify"](lib["compact"](value), 0, *verify_tools)
            except ValueError as error:
                assert str(error) == reason, error
            else:
                raise AssertionError("accepted a changed policy")
            parent[path[-1]] = old
    print("Native Runtime guards: exact role, source effect, phase, order, and policy")


if __name__ == "__main__":
    main()
