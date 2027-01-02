"""Reject unapproved Module full inputs, diagnostics, and policy drift."""

import copy
import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    adapter, candidate, reviewed, code, locks, fixture, root, original, binary, core = map(Path, sys.argv[1:])
    lib, tools, hand, tables, codec = (runpy.run_path(str(p)) for p in (code, locks, fixture, binary, core))
    baseline = hand["expected"](original.read_bytes())
    encode = codec["encoded"]
    source = {
        "schema": "schema", "bridge": "lowering-fragments", "core": "instruction-core-cases",
        "right": "instruction-right-field", "r": "instruction-right-operand", "group": "instruction-operand-cases",
        "runtime": "instruction-binary-runtime", "unary": "instruction-unary-tables", "text": "instruction-module-text",
        "first": "instruction-module-first", "step": "instruction-module-step", "context": "lowering",
    }
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp).resolve()
        env = {"HOME": str(wd), "PATH": "/unusable", "CUE_REGISTRY": "none"}

        def run(tool, *args):
            return subprocess.run([tool, *args], cwd=wd, env=env, input=b"", capture_output=True, timeout=15)

        def place(helper, value):
            # Only guard setup uses an authored literal. Cargo produces its
            # own API bytes and imports them through the original tool path.
            path = wd / "guard.json"
            path.write_bytes(encode(value))
            p = run(candidate, "import", "-p", "bootstrap", "-l", f"#Instruction{helper}:", "--outfile", "-", path)
            assert p.returncode == 0 and p.stdout and not p.stderr, p
            return p.stdout

        for name, owner in source.items():
            (wd / (name + ".cue")).write_bytes((root / (owner + ".cue")).read_bytes())
        (wd / "binary.cue").write_bytes(place("BinaryTables", tables["expected"]()))
        module = wd / "module.cue"
        plan = copy.deepcopy(baseline)
        plan[0]["op"] = "unknownModuleOpcode"

        def definition():
            return b"package bootstrap\n#InstructionModule: " + encode({"module": plan}) + b"\n"

        module.write_bytes(definition())
        args = [wd / n for n in lib["ORDER"]]

        def refuse(message, role="shape-opcode", action="export", inputs=args, tool=candidate):
            out = run(adapter, tool, role, action, *inputs)
            assert out.returncode == 125 and not out.stdout and message in out.stderr, out
            assert not list(wd.glob("qualified-shape-*"))

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"unapproved Module shape role", role="shape-legacy")
        refuse(b"unapproved Module shape phase", action="eval")
        refuse(b"unapproved Module shape phase", action="prepare-shell")
        refuse(b"unexpected full operand order", inputs=args[::-1])
        refuse(b"unexpected full operand order", inputs=[*args, wd / "guard.cue"])
        refuse(b"unexpected full operand order", inputs=[Path(x.name) for x in args])
        refuse(b"unapproved Module fixture bytes", role="shape-bypass")
        refuse(b"unapproved Module fixture bytes", role="shape-shell-recovery", action="prepare-shell")
        bridge = wd / "bridge.cue"
        bridge.rename(wd / "alias.cue")
        bridge.symlink_to("alias.cue")
        refuse(b"not a regular file: bridge.cue")
        bridge.unlink()
        (wd / "alias.cue").rename(bridge)
        main_refusal = run(adapter, candidate, "shape-opcode", "export", *args)
        assert main_refusal.returncode == 1 and not main_refusal.stdout, main_refusal
        assert main_refusal.stderr.splitlines()[0] == lib["HEADING"] and lib["WITNESS"] in main_refusal.stderr.splitlines()
        assert module.read_bytes() == definition()
        del plan[0]["op"]
        module.write_bytes(definition())
        refuse(b"unapproved Module fixture bytes")
        out = run(adapter, candidate, "shape-bypass", "export", *args)
        assert out.returncode == 0 and out.stdout and not out.stderr, out
        assert json.loads(out.stdout)["module"] == baseline and module.read_bytes() == definition()
        assert not list(wd.glob("qualified-shape-*"))

        # Contract failures are not semantic refusals. In particular a parent
        # heading alone cannot prove the leaf conflict, nor can a success with
        # the right local Module but a wrong typed sibling prove completeness.
        def reject(role, status, stdout, stderr, message):
            try:
                lib["verify"](role, status, stdout, stderr, baseline, tools)
            except ValueError as error:
                assert message in str(error), error
            else:
                raise AssertionError("accepted drift in shape policy or diagnostic")

        reject("shape-opcode", 1, b"", lib["HEADING"] + b"\n", "heading and leaf witness")
        reject("shape-opcode", 1, b"{}", main_refusal.stderr, "heading and leaf witness")
        reject("shape-opcode", 125, b"", main_refusal.stderr, "heading and leaf witness")
        reject("shape-opcode", 1, b"", main_refusal.stderr.replace(lib["HEADING"], b"aliases: field not allowed:"), "heading and leaf witness")
        whole = json.loads(out.stdout)
        wrong_module = copy.deepcopy(whole)
        del wrong_module["module"][0]["op"]
        reject("shape-bypass", 0, encode(wrong_module), b"", "independent Module differs")
        whole["aliases"]["negate"] = False
        reject("shape-bypass", 0, json.dumps(whole).encode(), b"", "unaffected policy differs")
    print("Module shape: exact tuple, phase, diagnostic, and complete policy guards passed")


if __name__ == "__main__":
    main()
