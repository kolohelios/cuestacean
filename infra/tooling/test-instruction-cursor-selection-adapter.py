"""Check cursor selection's setup refusals and complete-output contract."""

import copy
import json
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
        "runtime": "instruction-binary-runtime", "first": "instruction-module-first", "step": "instruction-module-step",
        "binary-package": "native-policy-package", "binary-raw": "instruction-binary-tables", "context": "lowering",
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
        paths = [wd / n for n in lib["ORDER"]]

        def refuse(message, role="natural-live", action="export", argv=paths, tool=candidate):
            p = run(adapter, tool, role, action, *argv)
            assert p.returncode == 125 and not p.stdout and message in p.stderr, p
            assert not list(wd.glob("qualified-cursor-*"))

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"unapproved cursor selection role", role="missing-first")
        refuse(b"unapproved cursor selection phase", action="eval")
        refuse(b"unapproved cursor selection phase", role="reverse-selected-eval")
        refuse(b"unexpected cursor selection operand", argv=[paths[1], paths[0], *paths[2:]])
        refuse(b"unexpected cursor selection operand", argv=paths[:-2] + paths[-1:])
        refuse(b"unexpected cursor selection operand", argv=[*paths, wd / "other.cue"])
        refuse(b"unexpected cursor selection operand", argv=[p.name for p in paths])
        refuse(b"unapproved cursor selection fixture bytes", role="natural-selected")
        bridge = wd / "bridge.cue"
        source = bridge.read_bytes()
        bridge.write_bytes(source + b"\n")
        refuse(b"unapproved cursor selection fixture bytes")
        bridge.write_bytes(source)
        a = run(adapter, candidate, "natural-live", "export", *paths)
        b = run(adapter, candidate, "natural-live", "export", *paths[::-1])
        assert a.returncode == b.returncode == 0 and not a.stderr and not b.stderr, (a, b)
        assert json.loads(a.stdout) == json.loads(b.stdout)
        assert tools["digest"](lib["compact"](json.loads(a.stdout))) == tools["CANONICAL"]
        assert bridge.read_bytes() == source
        # Authored bytes set up this guard only. The Rust test obtains its own
        # exact payloads from the native API and passes them to the live import.
        for helper, op in [("First", "firstRule"), ("Step", "nextRule")]:
            data = (json.dumps({"op": op}, indent=2) + "\n").encode()
            (wd / (helper.lower() + ".cue")).write_bytes(place("#InstructionModule" + helper, data))
        (wd / "context.cue").write_bytes((root / "tests/valid/lowering-reverse.cue").read_bytes())
        refuse(b"unapproved cursor selection fixture bytes", role="reverse-live")
        out = run(adapter, candidate, "reverse-selected-eval", "eval", *paths)
        assert out.returncode == 1 and not out.stdout, out
        assert out.stderr.splitlines()[0] == lib["CONFLICTS"][0] and lib["CONFLICTS"][1] in out.stderr.splitlines()
        assert not list(wd.glob("qualified-cursor-*"))

        def reject(role, status, stdout, stderr, message):
            try:
                lib["verify"](role, status, stdout, stderr, tools)
            except ValueError as error:
                assert message in str(error), error
            else:
                raise AssertionError("accepted cursor selection contract drift")

        role = "reverse-selected-eval"
        first, step = lib["CONFLICTS"]
        reject(role, 1, b"", first + b"\n", "both exact cursor conflicts")
        reject(role, 1, b"", step + b"\n" + first + b"\n", "both exact cursor conflicts")
        reject(role, 125, b"", out.stderr, "both exact cursor conflicts")
        reject(role, 1, b"{}", out.stderr, "both exact cursor conflicts")
        replay = json.loads(a.stdout)
        wrong = copy.deepcopy(replay)
        wrong["module"][2]["body"][4]["op"] = "previousRule"
        reject("natural-live", 0, lib["compact"](wrong), b"", "independent cursor objects differ")
        wrong = copy.deepcopy(replay)
        wrong["cases"]["sum"]["args"][1]["value"]["value"]["field"] = "left"
        reject("natural-live", 0, lib["compact"](wrong), b"", "independent sum RHS differs")
        replay["aliases"]["negate"] = False
        reject("natural-live", 0, lib["compact"](replay), b"", "unaffected policy differs")
    print("Cursor selection: exact setup, both conflicts and complete policy guards passed")


if __name__ == "__main__":
    main()
