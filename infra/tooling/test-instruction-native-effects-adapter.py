"""Guard the approved Core route using live inputs and a complete candidate export."""

import copy
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, adapter, candidate, reviewed, code, locks, live = (Path(p).resolve() for p in sys.argv[1:])
    assert len({adapter, candidate, reviewed}) == 3
    lib = runpy.run_path(str(code))
    tools, exact = runpy.run_path(str(locks)), runpy.run_path(str(live))
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp).resolve()
        env = {"HOME": str(wd), "PATH": "/unusable", "CUE_REGISTRY": "none"}

        def put(name, source):
            (wd / name).write_bytes(source)

        def run(tool, *args):
            return subprocess.run([tool, *args], cwd=wd, env=env, input=b"", capture_output=True, timeout=15)

        def checked(tool, *args):
            p = run(tool, *args)
            assert p.returncode == 0 and p.stdout and not p.stderr, p
            return p.stdout

        files = {
            "schema": "schema", "bridge": "lowering-fragments", "unary": "instruction-unary-tables",
            "text": "instruction-module-text", "module": "instruction-module", "first": "instruction-module-first",
            "step": "instruction-module-step", "right": "instruction-right-field", "operand": "instruction-right-operand",
            "group": "instruction-operand-cases", "runtime": "instruction-binary-runtime", "context": "lowering",
        }
        for dst, src in files.items():
            put(dst + ".cue", (root / (src + ".cue")).read_bytes())
        put("package.cue", (root / "native-policy-package.cue").read_bytes())
        put("binary.cue", (root / "instruction-binary-tables.cue").read_bytes())
        put("binary.json", checked(candidate, "export", "package.cue", "binary.cue"))
        binary = checked(candidate, "import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-", "binary.json")
        put("binary-placed.cue", binary)
        natural = (root / "instruction-core-cases.cue").read_bytes()
        source = natural.replace(b'value: "node"', b'value: "changed_node"', 1)
        put("body.cue", source)
        order = [wd / "body.cue", *(wd / p for p in lib["CORE_ORDER"][::-1])]

        def refuse(message, tool=candidate, route="core", action="export", args=None):
            p = run(adapter, tool, route, action, *(order if args is None else args))
            assert p.returncode == 125 and p.stdout == b"" and message in p.stderr, p
            assert not list(wd.glob("qualified-native-effects-*"))

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"unapproved operation", action="eval")
        refuse(b"unapproved source-effect route", route="historical")
        refuse(b"unexpected Binary operand order", route="binary")
        refuse(b"unexpected Core producer or operand order", args=order[::-1])
        refuse(b"unexpected Core producer or operand order", args=[*order, wd / "shape.cue"])
        refuse(b"operand outside probe directory", args=[Path("body.cue"), *order[1:]])
        refuse(b"unexpected Core producer or operand order", args=[wd / "body.json", *order[1:]])
        put("body.json", source)
        refuse(b"unapproved provider bytes: body.json", args=[*order[:0:-1], wd / "body.json"])
        put("binary-placed.cue", binary + b"\n")
        refuse(b"source bytes changed: binary-placed.cue")
        put("binary-placed.cue", binary)
        put("body.cue", natural)
        refuse(b"unapproved provider bytes: body.cue")
        put("body.cue", source)
        raw = run(candidate, "export", *order)
        assert raw.returncode == 1 and not raw.stdout
        assert raw.stderr.startswith(b"#InstructionLowering.aliases.length: field not allowed:")
        out = checked(adapter, candidate, "core", "export", *order)
        assert not list(wd.glob("qualified-native-effects-*"))
        assert (wd / "body.cue").read_bytes() == source
        decoded = lib["json_load_exact"](out, tools)
        effect = {"cases": copy.deepcopy(decoded["cases"])}
        # A good affected subtree cannot excuse a changed sibling or wrong JSON type.
        for contents in (b'{"op":1,"op":1}', b'{"value":1.0}', b'{"value":NaN}'):
            try:
                lib["json_load_exact"](contents, tools)
            except ValueError:
                pass
            else:
                raise AssertionError("accepted invalid exact JSON")
        decoded["aliases"]["index"] = False
        core = {"baseline": lambda: {"cases": {}}}
        try:
            lib["whole"](decoded, "core", effect, tools, exact, {}, core)
        except ValueError as error:
            assert str(error) == "unaffected policy differs", error
        else:
            raise AssertionError("accepted a changed whole policy")
    print("Native effects: route/order/producer/bytes and exact whole-output guards passed")


if __name__ == "__main__":
    main()
