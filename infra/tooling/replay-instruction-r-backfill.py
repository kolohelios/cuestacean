"""Compare the two exact Right Operand backfill counterfactuals."""

import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

TEST = "56dc766d3409f36931f94b5dc680cd17d91d6f310f02800e0800abc073275778"
HELPER = "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e"
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
STAGED = "instruction-verifier-meet.cue"
RIGHT_EMPTY = "#InstructionRightField.field: incomplete value string:"
RIGHT_INTEGER = {
    "reviewed": "#InstructionRightField.field: conflicting values 42 and string (mismatched types int and string):",
    "candidate": "#InstructionRightField.field: conflicting values string and 42 (mismatched types string and int):",
}
R_EMPTY = "#InstructionRightOperand.op: incomplete value string:"
SITES = (
    ("binaryRuntime", "parts", 4), ("sum", "args", 1), ("less", "args", 1),
    ("lessEqual", "args", 1), ("greater", "args", 1), ("greaterEqual", "args", 1),
    ("notEqual", "args", 1), ("remainder", "args", 1), ("unify", "parts", 1, "args", 1),
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def source(body):
    return f"package bootstrap\n{body}\n".encode()


def scenario(driver, cue, home, src, meet, lane):
    r = driver["Replay"](cue, home, {}, lane)
    wrapper = {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": "left"}}}
    leaf = driver["encoded"](wrapper).decode()
    terms = []
    for i, (name, *_) in enumerate(SITES):
        term = (f"parts:[_,_,_,_,{leaf},_]" if i == 0 else
                f"parts:[_,{{args:[_,{leaf}]}},_]" if i == 8 else f"args:[_,{leaf}]")
        terms.append(f"{name}:{{{term}}}")
    context = source("#InstructionLowering & {cases:{" + ",".join(terms) + "}}")
    raw = r.run("setup", "binary-raw", ["export"], ["package.cue", "binary.cue"],
                overrides={"package.cue": src["PACKAGE"], "binary.cue": src["BINARY"]})
    # Probe::prepare_policy parses and reserializes Go DATA before its own import.
    placed = r.run("setup", "binary-place", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                   ["data.json"], overrides={"data.json": driver["encoded"](json.loads(raw))})
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    right = {"right.cue": src["RIGHT"]}
    operand = {"operand.cue": src["OWNER"]}
    binary = {"binary-placed.cue": placed}
    module = {f"{n.lower()}.cue": src[n] for n in ("MODULE", "TEXT", "FIRST", "STEP")}
    completed = []
    for reverse in (False, True):
        order = "reverse" if reverse else "forward"

        def run(case, stage, flags, files, refuse=None):
            names = list(files)
            if reverse:
                names.reverse()
            return r.run(f"{case}-{order}", stage, flags, names, overrides=files, refuse=refuse)

        def gate(case, helper, files, refuse=None):
            return run(case, helper, ["export", "-e", "#Instruction" + helper], files, refuse)

        for case, data, refuse in (("empty-right", b"#InstructionRightField:{}", RIGHT_EMPTY),
                                    ("integer-right", b"#InstructionRightField:{field:42}", RIGHT_INTEGER[lane])):
            gate(case, "RightField", bridge | {"right.cue": source(data.decode())}, refuse)

        # Original checked consumer: Right succeeds and the R gate stops before
        # Group, Runtime, Core, Binary, Module, or the context is loaded.
        gate("ordinary-missing-r", "RightField", bridge | right)
        run("ordinary-missing-r", "isolated-eval", ["eval", "-e", "#InstructionRightOperand"], bridge | right)
        gate("ordinary-missing-r", "RightOperand", bridge | right, R_EMPTY)

        for absent, owners in (("R", right), ("Right", operand)):
            case = "bypass-missing-" + absent
            if absent == "R":
                gate(case, "RightField", bridge | right)
            run(case, "Core", ["export"], {"shape.cue": src["SHAPE"], "core.cue": src["CORE"]})
            gate(case, "BinaryTables", bridge | binary)
            for helper in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
                gate(case, helper, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
            inputs = bridge | {"core.cue": src["CORE"]} | binary | {
                "unary.cue": src["UNARY"], "text.cue": src["TEXT"], "first.cue": src["FIRST"], "step.cue": src["STEP"],
            } | owners | {"module.cue": src["MODULE"], "group.cue": src["GROUP"], "runtime.cue": src["RUNTIME"], "context.cue": context}
            if lane == "candidate":
                run(case, "raw-full", ["export"], inputs, ALIAS)
                assert list(inputs).count("bridge.cue") == 1
                inputs = {(STAGED if n == "bridge.cue" else n): (meet if n == "bridge.cue" else v) for n, v in inputs.items()}
            out = run(case, "staged-full" if lane == "candidate" else "raw-full", ["export"], inputs)
            policy = json.loads(out)
            for path in SITES:
                node = policy["cases"]
                for key in path:
                    node = node[key]
                assert driver["encoded"](node) == leaf.encode(), (lane, case, path)
            completed.append(driver["encoded"](policy))
    assert len(completed) == 4 and all(x == completed[0] for x in completed)
    assert r.count == (46 if lane == "candidate" else 42), (lane, r.count)
    return r.rows, completed[0]


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, helper, projector, reviewed, candidate, output = (Path(x).resolve() for x in sys.argv[1:])
    assert reviewed != candidate and all(p.is_file() for p in (reviewed, candidate))
    test = (root / "spec-export/tests/instruction_right_operand.rs").read_bytes()
    assert digest(test) == TEST and digest(helper.read_bytes()) == HELPER
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 21 and digest(src["BRIDGE"]) == BRIDGE
    meet = runpy.run_path(str(projector))["closed_cases"](src["BRIDGE"])
    assert digest(meet) == MEET
    driver = runpy.run_path(str(helper))
    with tempfile.TemporaryDirectory() as temp:
        old, old_policy = scenario(driver, reviewed, Path(temp) / "reviewed", src, meet, "reviewed")
        new, new_policy = scenario(driver, candidate, Path(temp) / "candidate", src, meet, "candidate")
    assert old_policy == new_policy
    with output.open("x", encoding="utf-8") as stream:
        json.dump({"observations": old + new, "completeValueSha256": digest(old_policy)}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Right Operand backfill replay: 42 reviewed calls and 46 candidate calls")


if __name__ == "__main__":
    main()
