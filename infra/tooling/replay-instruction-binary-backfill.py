"""Check the fixed Binary Tables fail-stop route and its explicit bypass."""

import hashlib
import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


TEST = "938e247f3ff748f7ae8cfb44e9c45a337f252f6b9be699a65449bd00c2bf163a"
CORE_REPLAY = "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e"
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "d6f9f6cc2dc8d8108082c0c0c82f1351ae54059021e50c11f5000584c1d79f21"
MISSING = "#InstructionBinaryTables.select.op: incomplete value string:"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
STAGED = "instruction-verifier-meet.cue"
ROWS = (
    ("index", "index"), ("difference", "difference"), ("product", "product"),
    ("divide", "divide"), ("modulo", "modulo"), ("quotient", "quotient"),
    ("recordIndex", "record_index"), ("listIndex", "list_index"),
    ("logicalAnd", "logical_and"), ("logicalOr", "logical_or"), ("equal", "equal"),
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def expected():
    # The full eleven-row Rust contract, not Go or native export output.
    return {
        "aliases": {key: "binaryRuntime" for key, _ in ROWS},
        "select": {"op": "select", "field": "op", "cases": {
            key: {"op": "text", "value": f"runtime::{method}"} for key, method in ROWS
        }},
    }


def replay(driver, lane, cue, jq, home, src, meet):
    r = driver["Replay"](cue, home, {}, lane)
    encode = driver["encoded"]
    wanted = expected()
    missing = expected()
    assert missing["select"].pop("op") == "select"
    placed = {}
    for name, value in (("missing", missing), ("restored", wanted)):
        placed[name] = r.run(name, "import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                             ["data.json"], overrides={"data.json": encode(value)})

    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    right = {"right.cue": src["RIGHT"]}
    operand = right | {"operand.cue": src["OPERAND"]}
    group = operand | {"group.cue": src["GROUP"]}
    module = {f"{name.lower()}.cue": src[name] for name in ("MODULE", "TEXT", "FIRST", "STEP")}
    for reverse in (False, True):
        order = "reverse" if reverse else "forward"

        def invoke(case, phase, argv, inputs, refuse=None):
            names = list(inputs)
            if reverse:
                names.reverse()
            return r.run(f"{case}-{order}", phase, argv, names, overrides=inputs, refuse=refuse)

        def gate(case, name, inputs, refuse=None):
            return invoke(case, name, ["export", "-e", "#Instruction" + name], inputs, refuse)

        for case in ("ordinary-missing", "bypass", "restored"):
            provider = {"placed.cue": placed["restored" if case == "restored" else "missing"]}
            if case != "bypass":
                stopped = case == "ordinary-missing"
                table = gate(case, "BinaryTables", bridge | provider, MISSING if stopped else None)
                if stopped:
                    # The test's checked entry point returns before *any* later gate.
                    continue
                assert encode(json.loads(table)) == encode(wanted)
            invoke(case, "Core", ["export"], {"core-shape.cue": src["CORE_SHAPE"], "core.cue": src["CORE"]})
            for name, inputs in (("RightField", right), ("RightOperand", operand), ("OperandCases", group)):
                gate(case, name, bridge | inputs)
            runtime = {"runtime.cue": src["RUNTIME"]}
            if case != "bypass":
                gate(case, "BinaryRuntime", bridge | group | provider | runtime)
            for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
                gate(case, name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)

            # Exact file placement and tuple from full_unchecked(). Only the
            # candidate's staged call changes the one bridge operand in place.
            inputs = bridge | {"core.cue": src["CORE"]} | provider | {
                "unary.cue": src["UNARY"], "text.cue": src["TEXT"], "module.cue": src["MODULE"],
                "first.cue": src["FIRST"], "step.cue": src["STEP"],
            } | group | runtime | {"context.cue": src["POLICY"]}
            if lane == "candidate":
                invoke(case, "raw-full", ["export"], inputs, ALIAS)
                assert list(inputs).count("bridge.cue") == 1
                inputs = {(STAGED if n == "bridge.cue" else n): (meet if n == "bridge.cue" else data) for n, data in inputs.items()}
            out = invoke(case, "staged-full" if lane == "candidate" else "raw-full", ["export"], inputs)
            value = json.loads(out)
            assert encode(value["cases"]["binaryRuntime"]["parts"][0]) == encode(wanted["select"])
            assert all(value["aliases"][key] == alias for key, alias in wanted["aliases"].items())
            normalized = subprocess.run([jq, "-S", "."], input=out, cwd=home, env={"HOME": str(home), "PATH": "/unusable"},
                                        capture_output=True, timeout=10, check=True)
            assert not normalized.stderr and digest(normalized.stdout) == CANONICAL
    assert r.count == (48 if lane == "candidate" else 44), (lane, r.count)
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, driver_file, probe, reviewed, candidate, jq, output = (Path(v).resolve() for v in sys.argv[1:])
    assert reviewed != candidate and all(p.is_file() for p in (reviewed, candidate, jq))
    assert digest(driver_file.read_bytes()) == CORE_REPLAY
    driver = runpy.run_path(str(driver_file))
    test = (root / "spec-export/tests/instruction_binary_tables.rs").read_bytes()
    assert digest(test) == TEST
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 19 and digest(src["BRIDGE"]) == BRIDGE
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert digest(meet) == MEET
    rows = []
    with tempfile.TemporaryDirectory() as temp:
        for lane, cue in (("reviewed", reviewed), ("candidate", candidate)):
            rows.extend(replay(driver, lane, cue, jq, Path(temp) / lane, src, meet))
    with output.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows, "completeSortedSha256": CANONICAL}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Binary Tables backfill replay: 44 reviewed calls and 48 candidate calls")


if __name__ == "__main__":
    main()
