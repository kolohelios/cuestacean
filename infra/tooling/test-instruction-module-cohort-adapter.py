"""Check exact Module cohort dispatch and whole-policy validation."""

import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, original, adapter, candidate, reviewed, code, locks, fixture, registry = (Path(p).resolve() for p in sys.argv[1:])
    lib, tools, expected = (runpy.run_path(str(p)) for p in (code, locks, fixture))
    baseline = expected["expected"](tools["locked"](original, lib["TEST"]))
    roles = dict(line.split() for line in tools["locked"](registry, lib["REGISTRY"]).decode().splitlines())
    assert (len(roles), len(set(roles.values()))) == (32, 24)
    for role in roles:
        lib["expected"](role, baseline)
    sources = {
        "schema": "schema", "bridge": "lowering-fragments", "core": "instruction-core-cases",
        "right": "instruction-right-field", "r": "instruction-right-operand", "group": "instruction-operand-cases",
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

        for name, source in sources.items():
            (wd / (name + ".cue")).write_bytes((root / (source + ".cue")).read_bytes())
        # This guard checks byte admission, not native producer lineage. The
        # patched Rust test supplies actual native bytes to each Go import.
        table = checked(candidate, "export", "package.cue", "table.cue")
        (wd / "data.json").write_bytes(lib["compact"](json.loads(table)))
        binary = checked(candidate, "import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-", "data.json")
        (wd / "binary.cue").write_bytes(binary)
        order = [wd / name for name in lib["ORDER"]]

        def refuse(reason, tool=candidate, role="cohort-live", action="export", args=order):
            p = run(adapter, tool, role, action, *args)
            assert p.returncode == 125 and not p.stdout and reason in p.stderr, p
            assert not list(wd.glob("qualified-module-*"))

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"unapproved operation", action="eval")
        refuse(b"unapproved Module cohort role", role="hybrid")
        refuse(b"unexpected full operand order", role="effects-baseline", args=order[::-1])
        refuse(b"unexpected full operand order", args=[*order, wd / "module-shape.cue"])
        refuse(b"unapproved Module cohort bytes", role="cohort-placed")
        refuse(b"unapproved Module cohort bytes", role="effects-cursor-0-live")
        text = wd / "text.cue"
        original_text = text.read_bytes()
        text.write_bytes(original_text.replace(b"use serde_json::Value;", b"use serde_json::Value; // module header"))
        refuse(b"unapproved Module cohort bytes")
        text.write_bytes(original_text)
        raw = run(candidate, "export", *order)
        assert raw.returncode == 1 and not raw.stdout
        assert raw.stderr.startswith(b"#InstructionLowering.aliases.length: field not allowed:")
        stdout = checked(adapter, candidate, "cohort-live", "export", *order)
        assert not list(wd.glob("qualified-module-*"))
        assert text.read_bytes() == original_text
        value = json.loads(stdout)
        for path, replacement, reason in (
            (("module", 1, "op"), "lastRule", "complete Module differs"),
            (("cases", "sum", "args", 1, "value", "value", "field"), "left", "scoped sum Right differs"),
            (("aliases", "negate"), False, "unaffected policy differs"),
        ):
            parent = value
            for key in path[:-1]:
                parent = parent[key]
            old = parent[path[-1]]
            parent[path[-1]] = replacement
            try:
                lib["verify"](lib["compact"](value), "cohort-live", baseline, tools)
            except ValueError as error:
                assert str(error) == reason, error
            else:
                raise AssertionError("accepted a changed policy")
            parent[path[-1]] = old
    print("Module cohort guards: exact role, context, order, input bytes, and whole policy")


if __name__ == "__main__":
    main()
