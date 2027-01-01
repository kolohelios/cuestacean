"""Re-derive the Complete Policy registry from the authored trees and source."""

import copy
import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def fixture(root, original, lib, helpers):
    cohort, effects, core, tables, runtime, owners, unary = (runpy.run_path(str(p)) for p in helpers)
    test = original.read_bytes()
    assert cohort["digest"](test) == cohort["TEST"]
    sources = {k: (root / p).read_bytes() for k, p in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    table = tables["expected"]()
    checks, parts = cohort["expected"](test, core["baseline"](), table, owners["group_value"](),
                                      unary["unary"](), runtime["runtime_value"](table, "right"))

    def union(values):
        out = {}
        for value in values:
            cohort["union"](out, value)
        return out

    baseline = union(parts)
    digest, encode = cohort["digest"], lib["encoded"]
    assert effects["nodes"](baseline) == 512 and digest(encode(baseline)) == runtime["CANONICAL"]
    wanted = {}
    exemplar = {}
    mappings = {
        "schema": "SCHEMA", "bridge": "BRIDGE", "core": "CORE", "unary": "UNARY", "right": "RIGHT",
        "r": "OPERAND", "group": "GROUP", "runtime": "RUNTIME", "module": "MODULE", "text": "TEXT",
        "first": "FIRST", "step": "STEP",
    }

    def add(role, source, ctx, binary, value):
        files = {name + ".cue": source[key] for name, key in mappings.items()}
        files["context.cue"] = source[ctx]
        files["binary.cue"] = b"package bootstrap\n#InstructionBinaryTables: " + encode(binary) + b"\n"
        assert set(files) == set(lib["ORDER"]) and effects["nodes"](value) == 512
        wanted[role] = (digest(encode({key: digest(data) for key, data in files.items()})), digest(encode(value)))
        if role == "natural":
            exemplar.update(files)

    left, reverse = copy.deepcopy(baseline), copy.deepcopy(baseline)
    left["cases"]["sum"]["args"][1] = owners["wrapper"]("left")
    reverse["module"][1]["op"], reverse["module"][2]["body"][4]["op"] = "lastRule", "previousRule"
    for role, ctx, value in (("natural", "SELECTOR", baseline), ("left-twice", "TWICE", left), ("reverse-cursors", "REVERSE", reverse)):
        add(role, sources, ctx, table, value)
    for label, owner, mutations in effects["MUTATIONS"]:
        source = effects["source_variant"](sources, owner, mutations)
        stages, changed = effects["predictions"](label, checks, parts, owners["wrapper"])
        add(label, source, "SELECTOR", stages[3], union(changed))
    assert wanted["right"][0] != wanted["operand"][0] and wanted["right"][1] == wanted["operand"][1]
    assert len(wanted) == len({a for a, _ in wanted.values()}) == 18
    return wanted, exemplar, sources


def guards(adapter, candidate, reviewed, lib, tools, receipts, example, sources):
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp).resolve()
        env = {"HOME": str(wd), "PATH": "/unusable", "CUE_REGISTRY": "none"}

        def run(tool, *args):
            return subprocess.run([tool, *args], cwd=wd, env=env, input=b"", capture_output=True, timeout=15)

        def checked(tool, *args):
            p = run(tool, *args)
            assert p.returncode == 0 and p.stdout and not p.stderr, p
            return p.stdout

        # Let the candidate construct the actual default-free Binary value for
        # the guard, rather than using the independent prediction as input.
        (wd / "binary-source.cue").write_bytes(sources["BINARY"])
        (wd / "package.cue").write_bytes(sources["PACKAGE"])
        raw = checked(candidate, "export", "binary-source.cue", "package.cue")
        binary = b"package bootstrap\n#InstructionBinaryTables: " + lib["encoded"](json.loads(raw)) + b"\n"
        assert binary == example["binary.cue"]
        for name, data in (example | {"binary.cue": binary}).items():
            (wd / name).write_bytes(data)
        order = [wd / name for name in lib["ORDER"]]

        def refuse(reason, tool=candidate, role="natural", action="export", args=order):
            p = run(adapter, tool, role, action, *args)
            assert p.returncode == 125 and not p.stdout and reason in p.stderr, p
            assert not list(wd.glob("qualified-complete-policy-*"))

        refuse(b"wrong candidate tool identity", tool=reviewed)
        refuse(b"unapproved operation", action="eval")
        refuse(b"unapproved Complete Policy role", role="historical")
        refuse(b"unexpected full operand order", args=[order[1], order[0], *order[2:]])
        refuse(b"unapproved Complete Policy source", role="left-twice")
        refuse(b"unapproved Complete Policy source", role="operand")
        (wd / "binary.cue").write_bytes(binary + b"\n")
        refuse(b"unapproved Complete Policy source")
        (wd / "binary.cue").write_bytes(binary)
        raw = run(candidate, "export", *order)
        assert raw.returncode == 1 and not raw.stdout
        assert raw.stderr.startswith(b"#InstructionLowering.aliases.length: field not allowed:")
        stdout = checked(adapter, candidate, "natural", "export", *order)
        assert not list(wd.glob("qualified-complete-policy-*"))
        want = receipts["natural"][1]
        lib["verify"](stdout, want, tools)
        bad = json.loads(stdout)
        bad["formatVersion"] = True  # Must not compare equal to integer 1.
        for data in (lib["encoded"](bad), b'{"formatVersion":1,"formatVersion":1}', b'{"formatVersion":1.0}'):
            try:
                lib["verify"](data, want, tools)
            except ValueError:
                pass
            else:
                raise AssertionError("accepted non-exact policy JSON")


def main():
    root, original, adapter, candidate, reviewed, code, locks, registry, *helpers = (Path(p).resolve() for p in sys.argv[1:])
    lib, tools = runpy.run_path(str(code)), runpy.run_path(str(locks))
    wanted, example, sources = fixture(root, original, lib, helpers)
    assert lib["load_registry"](tools["locked"](registry, lib["REGISTRY"])) == wanted
    guards(adapter, candidate, reviewed, lib, tools, wanted, example, sources)
    print("Complete Policy: independently authored registry and exact dispatch/output guards passed")


if __name__ == "__main__":
    main()
