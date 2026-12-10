"""Replay the later Right Operand missing, malformed, and shell phases."""

import copy
import hashlib
import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

LOCKS = (
    "c73a751dea946e679351189084b32345b96b49b6b5703b62193d209cc5be175e",
    "a11170ca94139ac5781c9011b94e1a0aa174785fe1cc88e3f7c2cf6d7884a3c4",
    "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161",
)
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"
ENCLOSING = "#InstructionLowering.cases.binaryRuntime: 9 errors in empty disjunction:"
PATHS = (("op",), ("value", "op"), ("value", "value", "op"), ("value", "value", "field"))


def wrapper(field):
    return {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": field}}}


def parent(tree, path):
    for key in path[:-1]:
        tree = tree[key]
    return tree


def contexts(lib, encode):
    leaf = encode(wrapper("left")).decode()
    terms = []
    for i, (name, *_) in enumerate(lib["SITES"]):
        term = (f"parts:[_,_,_,_,{leaf},_]" if i == 0 else
                f"parts:[_,{{args:[_,{leaf}]}},_]" if i == 8 else f"args:[_,{leaf}]")
        terms.append(f"{name}:{{{term}}}")
    return lib["source"]("#InstructionLowering & {cases:{" + ",".join(terms) + "}}")


def shell_controls(r, shell, test, empty, live, lib, prepare):
    branch = test.split(b"// Normal/if/|| shell callers", 1)[1]
    script = branch.split(b'r#"', 1)[1].split(b'"#,', 1)[0]
    script = script.replace(b"{{", b"{").replace(b"}}", b"}").replace(b"{cue}", str(r.cue).encode())
    assert script.count(str(r.cue).encode()) == 8
    (r.home / "consume.sh").write_bytes(script)
    marker = r.home / "full-export-started"
    rows = []
    complete = None
    for case, operand, source in (("absent", "", empty), ("empty", "operand.cue", empty),
                                  ("restored", "operand.cue", live)):
        restored = case == "restored"
        if not restored:
            complete = prepare(case)
        assert complete is not None
        (r.home / "operand.cue").write_bytes(source)
        for mode in (("normal",) if restored else ("normal", "conditional", "disjunction")):
            argv = ["consume.sh", mode, operand]
            assert not marker.exists()
            result = subprocess.run([shell, *argv], cwd=r.home, env={"HOME": str(r.home), "PATH": "/unusable"},
                                    input=b"", capture_output=True, timeout=12, check=False)
            expected = int(r.lane == "candidate") if restored else (1 if mode == "normal" else 17)
            heading = (lib["ALIAS"] if restored else lib["R_EMPTY"]) if expected else None
            assert result.returncode == expected and marker.is_file() == restored
            if expected:
                assert not result.stdout and result.stderr.decode().splitlines()[0] == heading
            else:
                assert not result.stderr and json.loads(result.stdout) == complete
            rows.append({"lane": r.lane, "case": case, "argv": argv, "status": expected, "fullStarted": restored,
                         "heading": heading, "scriptSha256": lib["digest"](script),
                         "operandSha256": lib["digest"](source) if operand else None,
                         "stdoutSha256": lib["digest"](result.stdout), "stderrSha256": lib["digest"](result.stderr)})
    return rows


def replay(r, src, test, lib, runtime, meet, tab, encode, shell):
    digest = lib["digest"]
    raw = r.run("setup", "binary-raw", ["export"], ["package.cue", "binary.cue"],
                overrides={"package.cue": src["PACKAGE"], "binary.cue": src["BINARY"]})
    assert json.loads(raw) == tab
    placed = r.run("setup", "binary-place", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                   ["data.json"], overrides={"data.json": encode(json.loads(raw))})
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    right = {"right.cue": src["RIGHT"]}
    binary = {"binary-placed.cue": placed}
    core = {"core.cue": src["CORE"]}
    module = {k.lower() + ".cue": src[k] for k in ("MODULE", "TEXT", "FIRST", "STEP")}
    all_left = contexts(lib, encode)

    def operand(tree):
        return {"operand.cue": lib["source"]("#InstructionRightOperand:" + encode(tree).decode())}

    def call(case, phase, flags, files, reverse, expected=()):
        case += "-reverse" if reverse else "-forward"
        if expected:
            return runtime["refuse"](r, case, phase, files, flags, reverse, expected, lib)
        argv = list(files)
        return r.run(case, phase, flags, argv[::-1] if reverse else argv, overrides=files)

    def policy(case, owner, ctx, reverse, *, stop=(), fail=()):
        def gate(name, files, expected=()):
            return call(case, name, ["export", "-e", "#Instruction" + name], files, reverse, expected)

        gate("RightField", bridge | right)
        gate("RightOperand", bridge | right | owner, stop)
        if stop:
            return None
        group = right | owner | {"group.cue": src["GROUP"]}
        gate("OperandCases", bridge | group)
        call(case, "Core", ["export"], {"shape.cue": src["SHAPE"]} | core, reverse)
        gate("BinaryTables", bridge | binary)
        gate("BinaryRuntime", bridge | group | binary | {"runtime.cue": src["RUNTIME"]})
        for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
            gate(name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
        files = bridge | core | binary | {"unary.cue": src["UNARY"]}
        files |= {k: module[k] for k in ("text.cue", "first.cue", "step.cue")} | right | owner
        files |= {"module.cue": src["MODULE"], "group.cue": src["GROUP"], "runtime.cue": src["RUNTIME"], "context.cue": ctx}
        phase = "raw-full"
        if r.lane == "candidate":
            argv = list(files)
            r.run(case + ("-reverse" if reverse else "-forward"), phase, ["export"],
                  argv[::-1] if reverse else argv, overrides=files, refuse=lib["ALIAS"])
            files = runtime["staged"](files, lib, meet)
            phase = "staged-full"
        if fail:
            call(case, phase, ["export"], files, reverse, fail)
            assert r.rows[-1]["heading"] == ENCLOSING
            return None
        return call(case, phase, ["export"], files, reverse)

    missing = [("absent", {}, PATHS[0]), ("empty", operand({}), PATHS[0])]
    for path in PATHS:
        tree = wrapper("right")
        del parent(tree, path)[path[-1]]
        missing.append(("missing-" + ".".join(path), operand(tree), path))
    for reverse in (False, True):
        for case, owner, path in missing:
            files = bridge | right | owner
            expected = ("#InstructionRightOperand." + ".".join(path) + ": incomplete value string:",)
            call(case, "isolated-eval", ["eval", "-e", "#InstructionRightOperand"], files, reverse)
            call(case, "isolated-export", ["export", "-e", "#InstructionRightOperand"], files, reverse, expected)
            policy(case, owner, all_left, reverse, stop=expected)
        for path in PATHS:
            for label, replacement in (("integer", 7), ("unknown", "unknownInstructionOpcode")):
                case = label + "-" + ".".join(path)
                tree = wrapper("right")
                parent(tree, path)[path[-1]] = replacement
                owner = operand(tree)
                conflict = ("string and 7 (mismatched types string and int)" if r.lane == "candidate"
                            else "7 and string (mismatched types int and string)")
                shape = (f"#InstructionRightOperand.{'.'.join(path)}: conflicting values {conflict}:",) if label == "integer" else ()
                out = call(case, "isolated-export", ["export", "-e", "#InstructionRightOperand"], bridge | right | owner, reverse, shape)
                if label == "unknown":
                    assert json.loads(out) == tree
                if label == "unknown" and path[-1] == "op":
                    policy(case, owner, src["SELECTOR"], reverse, fail=(ENCLOSING,))
        for label, data, reason in (
            ("wrong-container", {"op": "try", "value": []}, ("#InstructionRightOperand.value:", "mismatched types")),
            ("extra-field", {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": "right", "extra": 1}}},
             ("#InstructionRightOperand.value.value.extra: field not allowed:",)),
        ):
            call(label, "isolated-eval", ["eval", "-e", "#InstructionRightOperand"], bridge | right | operand(data), reverse, reason)
        for label, field in (("long-field", "x" * 129), ("empty-field", "")):
            owner = operand(wrapper(field))
            if not field:
                out = call(label, "isolated-export", ["export", "-e", "#InstructionRightOperand"], bridge | right | owner, reverse)
                assert json.loads(out) == wrapper(field)
                policy(label, owner, src["SELECTOR"], reverse, fail=(ENCLOSING,))
                continue
            value = json.loads(policy(label, owner, src["SELECTOR"], reverse))
            check_policy(value, field, lib, encode)
    shells = []

    def prepare(selected):
        value = json.loads(policy("shell-prepare-" + selected, {"operand.cue": src["OWNER"]}, all_left, False))
        check_policy(value, "left", lib, encode)
        shells.append(value)
        return value

    rows = shell_controls(r, shell, test, operand({})["operand.cue"], src["OWNER"], lib, prepare)
    assert shells[0] == shells[1]
    assert r.count == (216 if r.lane == "candidate" else 204) and len(rows) == 7
    return r.rows, rows


def check_policy(value, field, lib, encode):
    value = copy.deepcopy(value)
    for path in lib["SITES"]:
        node = value["cases"]
        for key in path:
            node = node[key]
        assert node == wrapper(field), path
        node["value"]["value"]["field"] = "right"
    assert lib["digest"](encode(value)) == CANONICAL


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, backfill, runtime, tables, probe, reviewed, candidate, shell, out = (Path(p).resolve() for p in sys.argv[1:])
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    assert tuple(digest(p) for p in (backfill, runtime, tables)) == LOCKS
    lib, runner, tab = (runpy.run_path(str(path)) for path in (backfill, runtime, tables))
    assert digest(core) == lib["HELPER"]
    assert len({reviewed, candidate, shell}) == 3 and all(p.is_file() for p in (reviewed, candidate, shell))
    test = (root / "spec-export/tests/instruction_right_operand.rs").read_bytes()
    assert lib["digest"](test) == lib["TEST"]
    src = {k: (root / path).read_bytes() for k, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 21 and lib["digest"](src["BRIDGE"]) == lib["BRIDGE"]
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert lib["digest"](meet) == lib["MEET"]
    driver = runpy.run_path(str(core))
    rows, shells = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for lane, cue in (("reviewed", reviewed), ("candidate", candidate)):
            r = driver["Replay"](cue, Path(tmp) / lane, {}, lane)
            a, b = replay(r, src, test, lib, runner, meet, tab["expected"](), driver["encoded"], shell)
            print(lane, len(a), len(b))
            rows.extend(a)
            shells.extend(b)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows, "shellControls": shells}, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
