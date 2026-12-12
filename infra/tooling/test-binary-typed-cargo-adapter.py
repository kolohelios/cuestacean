"""Check all five approved Binary Tables calls and the setup boundary."""

import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root, adapter, candidate, reviewed, baseline, phase_replay, implementation = (Path(v).resolve() for v in sys.argv[1:])
    outcome = runpy.run_path(str(implementation))["outcome"]
    fixtures = runpy.run_path(str(phase_replay))
    authored = runpy.run_path(str(baseline))["expected"]
    test = (root / "spec-export/tests/instruction_binary_tables.rs").read_text()
    sources = {k: (root / v).read_bytes() for k, v in re.findall(r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test)}
    names = ("schema.cue", "bridge.cue", "core.cue", "placed.cue", "unary.cue", "text.cue", "module.cue",
             "first.cue", "step.cue", "right.cue", "operand.cue", "group.cue", "runtime.cue", "context.cue")
    with tempfile.TemporaryDirectory(prefix="binary-typed-adapter-") as tmp:
        cwd = Path(tmp).resolve()
        env = {"HOME": str(cwd), "PATH": "/unusable", "CUE_REGISTRY": "none"}
        for name in names:
            if name == "placed.cue":
                continue
            (cwd / name).write_bytes(sources["POLICY" if name == "context.cue" else name.removesuffix(".cue").upper()])
        def call(role, wanted, *, paths=names, tool=candidate, action="export", diagnostic=None):
            p = subprocess.run([adapter, tool, role, action, *(cwd / n for n in paths)], cwd=cwd, env=env,
                               input=b"", capture_output=True, timeout=15, check=False)
            assert p.returncode == wanted, (role, p.returncode, p.stderr[:500])
            if wanted == 0:
                assert p.stdout and not p.stderr
            else:
                assert not p.stdout and diagnostic.encode() in p.stderr.splitlines()[0]
            assert not list(cwd.glob("qualified-binary-*.cue"))
            return p

        actual = {}
        for role, (path, mutation) in fixtures["MUTATIONS"].items():
            data = authored()
            fixtures["set_path"](data, path, mutation)
            (cwd / "data.json").write_text(json.dumps(data, sort_keys=True, separators=(",", ":")))
            imported = subprocess.run([candidate, "import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:",
                                       "--outfile", "-", "data.json"], cwd=cwd, env=env, input=b"",
                                      capture_output=True, timeout=10, check=True)
            assert imported.stdout and not imported.stderr
            (cwd / "placed.cue").write_bytes(imported.stdout)
            if role in fixtures["SCHEMA_NEGATIVES"]:
                actual[role] = call(role, 1, diagnostic=fixtures["SCHEMA_HEADING"])
            else:
                actual[role] = call(role, 0)

        def refuses(role, code, stdout, stderr, reason):
            try:
                outcome(role, code, stdout, stderr)
            except ValueError as error:
                assert reason in str(error), error
            else:
                raise AssertionError(f"wrong outcome accepted: {role}")

        refusal = actual["opcode"].stderr
        phase = "unexpected full-schema refusal phase"
        refuses("opcode", 125, b"", refusal, phase)
        refuses("opcode", 1, b"", b"setup failure\n" + refusal, phase)
        refuses("opcode", 1, b"", b"#InstructionLowering.aliases.length: field not allowed:\n", phase)
        refuses("opcode", 1, b"{}\n", refusal, phase)
        malformed = json.loads(actual["alias"].stdout)
        malformed["unexpected"] = True
        refuses("alias", 0, json.dumps(malformed).encode(), b"", "complete policy differs")
        call("selector-limit", 125, tool=reviewed, diagnostic="wrong candidate tool identity")
        call("selector-limit", 125, action="eval", diagnostic="unapproved operation")
        call("restored", 125, diagnostic="unapproved operation or fixture")
        call("selector-limit", 125, paths=names[::-1], diagnostic="unexpected forward full tuple")
        call("selector-limit", 125, paths=names[:-1], diagnostic="unexpected forward full tuple")
        call("selector-limit", 125, paths=(*names, "data.json"), diagnostic="unexpected forward full tuple")
        call("alias", 125, diagnostic="source bytes changed: placed.cue")
        (cwd / "context.cue").write_bytes(sources["POLICY"] + b"\n")
        call("selector-limit", 125, diagnostic="source bytes changed: context.cue")
    print("Binary Tables adapter: five exact calls and setup rejection controls")


if __name__ == "__main__":
    main()
