"""Guard the exact bypass inputs and independent whole-policy checks."""

import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, adapter, candidate, reviewed, code, locks, binary_recipe, core_recipe = (Path(p).resolve() for p in sys.argv[1:])
    lib, tools, binary, core = (runpy.run_path(str(p)) for p in (code, locks, binary_recipe, core_recipe))
    files = {
        "schema": "schema", "bridge": "lowering-fragments", "core": "instruction-core-cases",
        "right": "instruction-right-field", "operand": "instruction-right-operand", "group": "instruction-operand-cases",
        "runtime": "instruction-binary-runtime", "unary": "instruction-unary-tables", "text": "instruction-module-text",
        "first": "instruction-module-first", "step": "instruction-module-step", "module": "instruction-module",
        "context": "lowering", "package": "native-policy-package", "table": "instruction-binary-tables",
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

        def place(data):
            (wd / "data.json").write_bytes(data)
            return checked(candidate, "import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-", "data.json")

        for name, source in files.items():
            (wd / (name + ".cue")).write_bytes((root / (source + ".cue")).read_bytes())
        original = binary["expected"]()
        missing = binary["expected"]()
        assert missing["select"].pop("op") == "select"
        placed = wd / "placed.cue"
        partial = place(core["encoded"](missing))
        placed.write_bytes(partial)
        binary_order = [wd / name for name in tools["SOURCES"]]

        def refuse(reason, role="binary", action="export", args=binary_order, tool=candidate):
            p = run(adapter, tool, role, action, *args)
            assert p.returncode == 125 and not p.stdout and reason in p.stderr, p
            assert not list(wd.glob("qualified-backfill-*"))

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"unapproved operation", action="eval")
        refuse(b"unapproved forward backfill role", role="legacy")
        refuse(b"unexpected forward operand order", args=binary_order[::-1])
        refuse(b"unexpected forward operand order", role="core")
        restored = place(core["encoded"](original))
        placed.write_bytes(restored)
        refuse(b"source bytes changed: placed.cue")
        placed.write_bytes(partial)
        result = checked(adapter, candidate, "binary", "export", *binary_order)
        assert placed.read_bytes() == partial
        # Core retains an import of the unnormalized Go Binary export, and the
        # original partial JSON is supplied directly, without a Go import.
        raw = checked(candidate, "export", "package.cue", "table.cue")
        (wd / "binary-placed.cue").write_bytes(place(raw))
        src = core["baseline"]()
        assert src["cases"]["text"].pop("op") == "call"
        body = wd / "missing.json"
        body.write_bytes(core["encoded"](src))
        core_order = [*binary_order[:2], wd / "binary-placed.cue", *binary_order[4:], body]
        refuse(b"unexpected forward operand order", role="core", args=[*core_order, wd / "shape.cue"])
        raw = run(candidate, "export", *core_order)
        assert raw.returncode == 1 and not raw.stdout and raw.stderr.startswith(b"#InstructionLowering.aliases.length: field not allowed:")
        output = checked(adapter, candidate, "core", "export", *core_order)
        assert body.read_bytes() == core["encoded"](src) and json.loads(output) == json.loads(result)
        assert not list(wd.glob("qualified-backfill-*"))
        for role, mutate, message in (
            ("binary", lambda v: v["cases"]["binaryRuntime"]["parts"][0].pop("op"), "Binary slot was not backfilled"),
            ("core", lambda v: v["cases"]["text"].update(op="text"), "Core slot was not backfilled"),
            ("core", lambda v: v["aliases"].update(negate=False), "complete independent policy differs"),
        ):
            value = json.loads(output)
            mutate(value)
            try:
                lib["verify"](core["encoded"](value), role, tools)
            except ValueError as error:
                assert str(error) == message, error
            else:
                raise AssertionError("accepted missing backfill or changed sibling")
    print("Forward backfill: exact role, order, producer bytes, and whole-value guards passed")


if __name__ == "__main__":
    main()
