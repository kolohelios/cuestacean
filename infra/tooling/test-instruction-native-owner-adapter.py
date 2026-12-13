"""Exercise native-owner staging guards against the actual candidate."""

import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, adapter, candidate, reviewed, code, locks, owners, r = (Path(p).resolve() for p in sys.argv[1:])
    tools, lib, expected, paths = (runpy.run_path(str(p)) for p in (locks, code, owners, r))
    inputs = {
        "schema": "schema", "bridge": "lowering-fragments", "core": "instruction-core-cases",
        "unary": "instruction-unary-tables", "text": "instruction-module-text", "module": "instruction-module",
        "first": "instruction-module-first", "step": "instruction-module-step", "right": "instruction-right-field",
        "operand": "instruction-right-operand", "group": "instruction-operand-cases", "runtime": "instruction-binary-runtime",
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

        for dest, source in inputs.items():
            (wd / (dest + ".cue")).write_bytes((root / (source + ".cue")).read_bytes())
        data = checked(candidate, "export", "package.cue", "table.cue")
        (wd / "data.json").write_bytes(lib["compact"](json.loads(data)))
        binary = checked(candidate, "import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-", "data.json")
        (wd / "binary-placed.cue").write_bytes(binary)
        order = [wd / name for name in lib["R_ORDER"]]

        def refuse(message, tool=candidate, role="r-live", action="export", args=order):
            p = run(adapter, tool, role, action, *args)
            assert p.returncode == 125 and not p.stdout and message in p.stderr, p
            assert not list(wd.glob("qualified-owner-*"))

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"unapproved operation", action="eval")
        refuse(b"unapproved native owner role", role="historical")
        refuse(b"unexpected full operand order", role="group-live")
        refuse(b"unexpected full operand order", args=[order[1], order[0], *order[2:]])
        refuse(b"unapproved owner pair or placement", role="r-placed")
        right_path, operand_path = wd / "right.cue", wd / "operand.cue"
        right, operand = right_path.read_bytes(), operand_path.read_bytes()
        right_path.write_bytes(right.replace(b'*"right" | "left"', b'"right" | *"left"'))
        operand_path.write_bytes(operand.replace(b'op: "try"', b'op: "group"'))
        refuse(b"unapproved owner pair or placement")
        right_path.write_bytes(right)
        operand_path.write_bytes(operand)
        p = run(candidate, "export", *order)
        assert p.returncode == 1 and not p.stdout
        assert p.stderr.startswith(b"#InstructionLowering.aliases.length: field not allowed:")
        stdout = checked(adapter, candidate, "r-live", "export", *order)
        assert not list(wd.glob("qualified-owner-*"))
        assert operand_path.read_bytes() == operand
        value = json.loads(stdout)
        for path, replacement, reason in (
            (("cases", "sum", "args", 1, "op"), "group", "complete Right Operand wrapper differs"),
            (("aliases", "negate"), False, "unaffected policy differs"),
        ):
            parent = value
            for key in path[:-1]:
                parent = parent[key]
            before = parent[path[-1]]
            parent[path[-1]] = replacement
            try:
                lib["verify"](lib["compact"](value), "r-live", ("try", "right"), tools, expected, paths["SITES"])
            except ValueError as error:
                assert str(error) == reason, error
            else:
                raise AssertionError("accepted a changed policy")
            parent[path[-1]] = before

        (wd / "r.cue").write_bytes(operand)
        (wd / "binary.cue").write_bytes(binary)
        group_order = [wd / name for name in lib["GROUP_ORDER"]]
        refuse(b"unexpected full operand order", role="group-baseline", args=group_order[::-1])
        refuse(b"unapproved owner pair or placement", role="group-placed", args=group_order)
        assert checked(adapter, candidate, "group-baseline", "export", *group_order)
        assert not list(wd.glob("qualified-owner-*"))
    print("Native owner guards: exact role, operand pairs, order, and policy")


if __name__ == "__main__":
    main()
