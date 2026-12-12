"""Probe the opt-in live adapter with fresh Go Binary imports and bad tuples."""

import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, adapter, candidate, reviewed, implementation, expectations = (Path(v).resolve() for v in sys.argv[1:])
    orders = runpy.run_path(str(implementation))["ORDERS"]
    base = runpy.run_path(str(expectations))["expected"]
    names = {"bridge": "lowering-fragments.cue", "core": "instruction-core-cases.cue",
             "unary": "instruction-unary-tables.cue", "text": "instruction-module-text.cue",
             "first": "instruction-module-first.cue", "step": "instruction-module-step.cue",
             "right": "instruction-right-field.cue", "r": "instruction-right-operand.cue",
             "operand": "instruction-right-operand.cue", "group": "instruction-operand-cases.cue",
             "runtime": "instruction-binary-runtime.cue", "module": "instruction-module.cue", "context": "lowering.cue"}
    fixed = {"schema.cue": (root / "schema.cue").read_bytes()}
    fixed.update({name + ".cue": (root / filename).read_bytes() for name, filename in names.items()})
    with tempfile.TemporaryDirectory(prefix="live-effects-cargo-") as tmp:
        cwd = Path(tmp).resolve()
        env = {"HOME": str(cwd), "PATH": "/unusable", "CUE_REGISTRY": "none"}
        for n, data in fixed.items():
            (cwd / n).write_bytes(data)
        (cwd / "package.cue").write_bytes((root / "native-policy-package.cue").read_bytes())

        def go(*args):
            r = subprocess.run([candidate, *args], cwd=cwd, env=env, input=b"", capture_output=True,
                               timeout=10, check=True)
            assert r.stdout and not r.stderr
            return r.stdout

        def place(changed):
            owner = (root / "instruction-binary-tables.cue").read_bytes()
            expected = base()
            if changed:
                owner = owner.replace(b"runtime::\\(method)", b"runtime::changed_\\(method)")
                for case in expected["select"]["cases"].values():
                    case["value"] = case["value"].replace("runtime::", "runtime::changed_", 1)
            (cwd / "binary-owner.cue").write_bytes(owner)
            tables = json.loads(go("export", "package.cue", "binary-owner.cue"))
            assert tables == expected
            (cwd / "binary.json").write_text(json.dumps(tables, sort_keys=True, separators=(",", ":")))
            return go("import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-", "binary.json")

        def check(role, *, reverse=False, argv=None, tool=candidate, action="export", reason=None):
            paths = argv if argv is not None else orders[role]
            if reverse:
                paths = paths[::-1]
            proc = subprocess.run([adapter, tool, role, action, *(cwd / name for name in paths)], cwd=cwd, env=env,
                                  input=b"", capture_output=True, timeout=15, check=False)
            assert not list(cwd.glob("qualified-live-*.cue"))
            if reason:
                assert proc.returncode == 125 and not proc.stdout and reason.encode() in proc.stderr, proc
            else:
                assert proc.returncode == 0 and proc.stdout and not proc.stderr, proc

        original_binary = place(False)
        (cwd / "binary.cue").write_bytes(original_binary)
        (cwd / "binary-placed.cue").write_bytes(original_binary)
        check("runtime")
        runtime, group = fixed["runtime.cue"], fixed["group.cue"]
        wrap = lambda field: json.dumps({"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": field}}},
                                       sort_keys=True, separators=(",", ":")).encode()
        changed_binary = None
        for reverse in (False, True):
            check("runtime", reverse=reverse)
            check("runtime", reverse=reverse)
            for needle, value in ((b"#InstructionOperandCases.leftOperand", wrap("right")),
                                  (b"#InstructionRightOperand", wrap("left")), (b'value: "("', b'value: "["')):
                assert runtime.count(needle) == 1
                (cwd / "runtime.cue").write_bytes(runtime.replace(needle, value))
                check("runtime", reverse=reverse)
            (cwd / "runtime.cue").write_bytes(runtime)
            changed_binary = place(True)
            (cwd / "binary.cue").write_bytes(changed_binary)
            check("runtime", reverse=reverse)
            (cwd / "binary.cue").write_bytes(original_binary)
            for needle, value in ((b'field: "left"', b'field: "right"'), (b"runtime::sum", b"runtime::changed_sum")):
                assert group.count(needle) == 1
                (cwd / "group.cue").write_bytes(group.replace(needle, value))
                check("group", reverse=reverse)
                (cwd / "group.cue").write_bytes(group)
                check("group", reverse=reverse)
        check("runtime", tool=reviewed, reason="wrong candidate tool identity")
        check("runtime", action="eval", reason="unapproved operation")
        check("runtime", argv=orders["group"], reason="unexpected full operand order")
        check("runtime", argv=orders["runtime"][:-1], reason="unexpected full operand order")
        check("runtime", argv=orders["runtime"] + ["package.cue"], reason="unexpected full operand order")
        (cwd / "context.cue").write_bytes(fixed["context.cue"] + b"\n")
        check("runtime", reason="source bytes changed: context.cue")
        (cwd / "context.cue").write_bytes(fixed["context.cue"])
        (cwd / "runtime.cue").write_bytes(runtime.replace(b'value: "("', b'value: "["'))
        (cwd / "binary.cue").write_bytes(changed_binary)
        check("runtime", reason="unapproved mixed Runtime and Binary mutations")
    print("Live effects adapter: 21 allowed calls and exact setup refusals")


if __name__ == "__main__":
    main()
