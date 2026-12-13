"""Check dispatch and whole-policy guards with an actual candidate import."""

import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, adapter, candidate, reviewed, code, locks = (Path(p).resolve() for p in sys.argv[1:])
    tools, lib = runpy.run_path(str(locks)), runpy.run_path(str(code))
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp).resolve()
        env = {"HOME": str(wd), "PATH": "/unusable", "CUE_REGISTRY": "none"}

        def put(name, data):
            (wd / name).write_bytes(data)

        def run(tool, *args):
            return subprocess.run([tool, *args], cwd=wd, env=env, input=b"", capture_output=True, timeout=15)

        def checked(tool, *args):
            p = run(tool, *args)
            assert p.returncode == 0 and p.stdout and not p.stderr, p
            return p.stdout

        sources = {
            "schema": "schema", "bridge": "lowering-fragments", "core": "instruction-core-cases",
            "unary": "instruction-unary-tables", "text": "instruction-module-text", "module": "instruction-module",
            "first": "instruction-module-first", "step": "instruction-module-step", "right": "instruction-right-field",
            "operand": "instruction-right-operand", "group": "instruction-operand-cases", "runtime": "instruction-binary-runtime",
            "package": "native-policy-package", "table": "instruction-binary-tables",
        }
        for target, source in sources.items():
            put(target + ".cue", (root / (source + ".cue")).read_bytes())
        context = (root / "tests/valid/lowering-left-twice.cue").read_bytes()
        put("context.cue", context)
        put("data.json", checked(candidate, "export", "package.cue", "table.cue"))
        placed = checked(candidate, "import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-", "data.json")
        put("placed.cue", placed)
        order = [wd / name for name in tools["SOURCES"]]

        def refuse(message, tool=candidate, role="binary-go", action="export", args=order):
            p = run(adapter, tool, role, action, *args)
            assert p.returncode == 125 and not p.stdout and message in p.stderr, p
            assert not list(wd.glob("qualified-import-*"))

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"unapproved operation", action="eval")
        refuse(b"unapproved import role", role="historical")
        refuse(b"source bytes changed: placed.cue", role="binary-native")
        refuse(b"unexpected import operand order", role="core-native")
        refuse(b"unexpected import operand order", args=[order[1], order[0], *order[2:]])
        refuse(b"unexpected import operand order", args=[*order, wd / "shape.cue"])
        put("context.cue", context + b"\n")
        refuse(b"unapproved context bytes")
        put("context.cue", context)
        raw = run(candidate, "export", *order)
        assert raw.returncode == 1 and not raw.stdout
        assert raw.stderr.startswith(b"#InstructionLowering.aliases.length: field not allowed:")
        out = checked(adapter, candidate, "binary-go", "export", *order)
        assert not list(wd.glob("qualified-import-*"))
        assert (wd / "placed.cue").read_bytes() == placed
        good = ("left", "firstRule", "nextRule")
        lib["whole"](out, good, tools)
        value = json.loads(out)
        value["aliases"]["negate"] = False
        for data, expected, message in (
            (out, ("right", "firstRule", "nextRule"), "scoped Right/First/Step mismatch"),
            (json.dumps(value).encode(), good, "unaffected policy differs"),
            (b'{"cases":{},"cases":{}}', good, "duplicate output key"),
        ):
            try:
                lib["whole"](data, expected, tools)
            except ValueError as error:
                assert str(error) == message, error
            else:
                raise AssertionError("accepted a changed whole policy")
    print("Import contexts: role, bytes, order, and whole-policy guards passed")


if __name__ == "__main__":
    main()
