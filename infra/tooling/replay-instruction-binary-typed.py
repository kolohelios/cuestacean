"""Keep Binary Tables provider, full schema and typed compiler phases separate."""

import hashlib
import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


CORE = "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e"
BINARY = "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161"
# Independent two-rule PROGRAM used by the existing Binary Tables verifier.
PROGRAM = b'{"formatVersion":1,"rules":{"a":{"result":{"op":"index","left":{"op":"field","field":"left"},"right":{"op":"field","field":"right"}}},"b":{"result":{"op":"difference","left":{"op":"field","field":"left"},"right":{"op":"field","field":"right"}}}}}\n'
MUTATIONS = {
    "opcode": (("select", "op"), "unknownBinaryOp"),
    "empty-field": (("select", "field"), ""),
    "child-opcode": (("select", "cases", "index", "op"), "unknownBinaryOp"),
    "alias": (("aliases", "index"), "noSuchCase"),
    "selector-limit": (("select", "field"), "x" * 129),
}
SCHEMA_NEGATIVES = ("opcode", "empty-field", "child-opcode")
SCHEMA_HEADING = "#InstructionLowering.cases.binaryRuntime: 9 errors in empty disjunction:"
TYPED = {
    "alias": b"alias must not collide and must target a canonical case",
    "selector-limit": b"selector must contain 1..=128 bytes",
}


def set_path(tree, path, value):
    for key in path[:-1]:
        tree = tree[key]
    tree[path[-1]] = value


def replay(core, old, lane, cue, compiler, jq, home, src, meet):
    r = core["Replay"](cue, home, {}, lane)
    encode, digest = core["encoded"], old["digest"]
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    right = {"right.cue": src["RIGHT"]}
    operand = right | {"operand.cue": src["OPERAND"]}
    group = operand | {"group.cue": src["GROUP"]}
    runtime = {"runtime.cue": src["RUNTIME"]}
    module = {f"{name.lower()}.cue": src[name] for name in ("MODULE", "TEXT", "FIRST", "STEP")}
    typed = []
    (home / "tiny.json").write_bytes(PROGRAM)
    for case in (*MUTATIONS, "restored"):
        expected = old["expected"]()
        value = old["expected"]()
        if case in MUTATIONS:
            path, mutation = MUTATIONS[case]
            set_path(value, path, mutation)

        def run(phase, flags, files, refuse=None):
            return r.run(case, phase, flags, list(files), overrides=files, refuse=refuse)

        def gate(helper, files, phase=None):
            return run(phase or helper, ["export", "-e", "#Instruction" + helper], files)

        placed = {"placed.cue": run("import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                                    {"data.json": encode(value)})}
        if case in SCHEMA_NEGATIVES:
            assert encode(json.loads(gate("BinaryTables", bridge | placed, "standalone-shape"))) == encode(value)
        assert encode(json.loads(gate("BinaryTables", bridge | placed))) == encode(value)
        run("Core", ["export"], {"core-shape.cue": src["CORE_SHAPE"], "core.cue": src["CORE"]})
        for helper, files in (("RightField", right), ("RightOperand", operand), ("OperandCases", group),
                              ("BinaryRuntime", group | placed | runtime)):
            gate(helper, bridge | files)
        for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
            gate(name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
        files = bridge | {"core.cue": src["CORE"]} | placed | {
            "unary.cue": src["UNARY"], "text.cue": src["TEXT"], "module.cue": src["MODULE"],
            "first.cue": src["FIRST"], "step.cue": src["STEP"],
        } | group | runtime | {"context.cue": src["POLICY"]}
        phase = "raw-full"
        if lane == "candidate":
            run(phase, ["export"], files, old["ALIAS"])
            assert list(files).count("bridge.cue") == 1
            files = {(old["STAGED"] if n == "bridge.cue" else n): (meet if n == "bridge.cue" else data) for n, data in files.items()}
            phase = "staged-full"
        if case in SCHEMA_NEGATIVES:
            run(phase, ["export"], files, SCHEMA_HEADING)
            continue
        policy = run(phase, ["export"], files)
        tree = json.loads(policy)
        selected = tree["cases"]["binaryRuntime"]["parts"][0]
        assert encode(selected) == encode(value["select"])
        assert all(tree["aliases"][k] == v for k, v in value["aliases"].items())
        # Verify the complete tree, not just the changed leaf: undo the single
        # independently checked mutation *after* the live export.
        tree["aliases"]["index"] = expected["aliases"]["index"]
        selected["field"] = expected["select"]["field"]
        env = {"HOME": str(home), "PATH": "/unusable"}
        sorted_policy = subprocess.run([jq, "-S", "."], input=encode(tree), cwd=home, env=env,
                                       capture_output=True, timeout=10, check=True)
        assert not sorted_policy.stderr and digest(sorted_policy.stdout) == old["CANONICAL"]
        (home / "policy.json").write_bytes(policy)
        proc = subprocess.run([compiler, "tiny.json", "policy.json"], cwd=home, env=env,
                              input=b"", capture_output=True, timeout=10, check=False)
        if case in TYPED:
            assert proc.returncode == 2 and not proc.stdout and TYPED[case] in proc.stderr, (lane, case, proc.stderr)
        else:
            assert proc.returncode == 0 and proc.stdout and not proc.stderr, (lane, case, proc.stderr)
        typed.append({"lane": lane, "case": case, "argv": ["tiny.json", "policy.json"], "status": proc.returncode,
                      "programSha256": digest(PROGRAM), "policySha256": digest(policy),
                      "stdoutSha256": digest(proc.stdout), "stderrSha256": digest(proc.stderr),
                      "diagnostic": TYPED[case].decode() if case in TYPED else None})
    assert r.count == (81 if lane == "candidate" else 75) and len(typed) == 3, (lane, r.count)
    return r.rows, typed


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core_path, binary_path, projector, reviewed, candidate, compiler, jq, output = (Path(x).resolve() for x in sys.argv[1:])
    assert len({reviewed, candidate, compiler, jq}) == 4 and all(p.is_file() for p in (reviewed, candidate, compiler, jq))
    assert hashlib.sha256(core_path.read_bytes()).hexdigest() == CORE
    assert hashlib.sha256(binary_path.read_bytes()).hexdigest() == BINARY
    core = runpy.run_path(str(core_path))
    old = runpy.run_path(str(binary_path))
    digest = old["digest"]
    test = (root / "spec-export/tests/instruction_binary_tables.rs").read_bytes()
    assert digest(test) == old["TEST"]
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 19 and digest(src["BRIDGE"]) == old["BRIDGE"]
    meet = runpy.run_path(str(projector))["closed_cases"](src["BRIDGE"])
    assert digest(meet) == old["MEET"]
    with tempfile.TemporaryDirectory() as temp:
        old_rows, old_typed = replay(core, old, "reviewed", reviewed, compiler, jq, Path(temp) / "reviewed", src, meet)
        new_rows, new_typed = replay(core, old, "candidate", candidate, compiler, jq, Path(temp) / "candidate", src, meet)
    for a, b in zip(old_typed, new_typed, strict=True):
        assert all(a[k] == b[k] for k in a if k not in {"lane", "policySha256"})
    with output.open("x", encoding="utf-8") as stream:
        json.dump({"observations": old_rows + new_rows, "typed": old_typed + new_typed}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Binary Tables phase replay: 75 reviewed calls, 81 candidate calls, six compiler calls")


if __name__ == "__main__":
    main()
