"""Replay Unary's replacement bridge, live contexts, and required slots."""

import copy
import hashlib
import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

TEST = "398181b008ecd227f7d71d7799b658068a716149e29e5df437e755c01933b49a"
EFFECTS = "e334698ae733cad5f06593f34a8de1d8f3a4f0d50366aee2bf4b11f8a5120a31"
BACKFILL = "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161"
ROWS = (
    ("lowerExclusiveBound", "lower_exclusive_bound"), ("upperExclusiveBound", "upper_exclusive_bound"),
    ("lowerBound", "lower_bound"), ("upperBound", "upper_bound"), ("negate", "negate"),
    ("logicalNot", "logical_not"), ("length", "length"), ("stringLength", "string_length"),
    ("listLength", "list_length"), ("recordLength", "record_length"),
)
SLOTS = tuple(("aliases", key) for key, _ in ROWS) + (("cases", "unaryRuntime"),)


def unary():
    def text(value):
        return {"op": "text", "value": value}

    return {"aliases": {key: "unaryRuntime" for key, _ in ROWS}, "cases": {"unaryRuntime": {
        "op": "concat", "parts": [
            {"op": "select", "field": "op", "cases": {key: text("runtime::" + method) for key, method in ROWS}},
            text("("), {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": "value"}}}, text(")"),
        ]}}}


def incomplete(r, tag, phase, files, reverse, slots, digest):
    names = list(files)
    if reverse:
        names.reverse()
    for key in names:
        (r.home / key).write_bytes(files[key])
    out = subprocess.run([r.cue, "export", *(r.home / k for k in names)], cwd=r.home,
                         env={"HOME": str(r.home), "PATH": "/unusable"}, input=b"",
                         capture_output=True, timeout=15, check=False)
    stderr = out.stderr.decode()
    lines = stderr.splitlines()
    actual = [line.split(":", 1)[0].removeprefix("#InstructionLowering.") for line in lines if "incomplete value" in line]
    expected = [".".join(slot) for slot in slots]
    assert out.returncode == 1 and not out.stdout and stderr.count("incomplete value") == len(slots), (r.lane, tag, lines[:18])
    assert sorted(actual) == sorted(expected), (r.lane, tag, actual, expected)
    r.count += 1
    r.rows.append({"lane": r.lane, "case": tag, "phase": phase, "argv": ["export", *names],
                   "inputSha256": [digest(files[k]) for k in names], "status": 1,
                   "stdoutSha256": digest(out.stdout), "stderrSha256": digest(out.stderr),
                   "heading": lines[0], "missingSlots": actual})


def policy(r, invoke, tag, src, provider, context, reverse, op, tab, meet, lib, slots=()):
    def run(phase, flags, files, *, forward=False, **checks):
        return invoke(r, tag, phase, flags, files, reverse and not forward, **checks)

    def gate(name, files):
        return run(name, ["export", "-e", "#Instruction" + name], files)

    core = {"core.cue": src["CORE"]}
    run("Core", ["export"], {"core-shape.cue": src["CORE_SHAPE"]} | core)
    raw = run("Binary-produce", ["export"], {"binary-package.cue": src["PACKAGE"], "binary-raw.cue": src["BINARY"]})
    assert json.loads(raw) == tab
    imported = run("Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                   {"binary.json": raw}, forward=True)
    binary = {"binary-placed.cue": imported}
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    right = {"right.cue": src["RIGHT"]}
    operand = right | {"operand.cue": src["OPERAND"]}
    group = operand | {"group.cue": src["GROUP"]}
    runtime = {"runtime.cue": src["RUNTIME"]}
    assert json.loads(gate("BinaryTables", bridge | binary)) == tab
    for name, files in (("RightField", right), ("RightOperand", operand), ("OperandCases", group),
                        ("BinaryRuntime", group | binary | runtime)):
        gate(name, bridge | files)
    module = {"module.cue": src["MODULE"], "module-text.cue": src["TEXT"], "first.cue": src["FIRST"], "step.cue": src["STEP"]}
    if op == "export":
        for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
            gate(name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
    files = bridge | core | {"selector.cue": src["SELECTOR"], "module-text.cue": src["TEXT"]} | module | group | runtime | binary | provider
    if context:
        files["context.cue"] = src[context]
    phase = "raw-full"
    if r.lane == "candidate":
        run(phase, [op], files, refuse=lib["ALIAS"])
        files = {(lib["STAGED"] if k == "bridge.cue" else k): (meet if k == "bridge.cue" else v) for k, v in files.items()}
        phase = "staged-full"
    if op == "export" and slots:
        return incomplete(r, tag, phase, files, reverse, slots, lib["digest"])
    return run(phase, [op], files)


def replay(driver, home, pins, api, cli, src, want, tab, lib, effects, meet):
    invoke, encode, digest = effects["invoke"], driver["encoded"], lib["digest"]
    a = driver["Replay"](api, home / "api", {}, "native-api")
    n = driver["Replay"](cli, home / "native", {}, "native")
    sources = {"helper.cue": src["PACKAGE"], "different-name.cue": src["TABLES"]}
    native = invoke(a, "native", "Unary-produce", ["export"], sources)
    assert len(native) == 2107 and json.loads(native) == want
    common, rows = None, a.rows
    for lane, cue in pins:
        r = driver["Replay"](cue, home / lane, {}, lane)
        accepted = []
        for context, field, first, step in ((None, "right", "firstRule", "nextRule"),
                                            ("TWICE", "left", "firstRule", "nextRule"),
                                            ("REVERSE", "right", "lastRule", "previousRule")):
            baseline = None
            for reverse in (False, True):
                for route, data in (("live", {"raw.cue": src["TABLES"]}), ("native", {"data.json": native})):
                    tag = f"{context or 'natural'}-{'reverse' if reverse else 'forward'}-{route}"
                    value = json.loads(policy(r, invoke, tag, src, data, context, reverse, "export", tab, meet, lib))
                    assert value["formatVersion"] == 1 and value["cases"]["unaryRuntime"] == want["cases"]["unaryRuntime"]
                    assert all(value["aliases"][k] == v for k, v in want["aliases"].items())
                    normalized = copy.deepcopy(value)
                    rhs = normalized["cases"]["sum"]["args"][1]["value"]["value"]
                    f, s = normalized["module"][1], normalized["module"][2]["body"][4]
                    assert (rhs["field"], f["op"], s["op"]) == (field, first, step)
                    rhs["field"], f["op"], s["op"] = "right", "firstRule", "nextRule"
                    assert digest(encode(normalized)) == effects["CANONICAL"]
                    if baseline is None:
                        baseline = value
                    assert value == baseline
            accepted.append(digest(encode(baseline)))
        if common is None:
            common = accepted
        assert common == accepted
        for selected in (None, *SLOTS):
            data = {}
            slots = SLOTS if selected is None else (selected,)
            if selected is not None:
                value = copy.deepcopy(want)
                del value[selected[0]][selected[1]]
                data["partial.json"] = encode(value)
            for reverse in (False, True):
                for op in ("eval", "export"):
                    tag = f"missing-{'all' if selected is None else selected[1]}-{'reverse' if reverse else 'forward'}-{op}"
                    policy(r, invoke, tag, src, data, None, reverse, op, tab, meet, lib, slots)
        assert r.count == (744 if lane == "candidate" else 684)
        rows += r.rows
    assert json.loads(invoke(n, "recovery", "Unary-export", [], sources)) == want
    return rows + n.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, effects, probe, reviewed, candidate, api, cli, out = (Path(p).resolve() for p in sys.argv[1:])
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    assert (digest(tables), digest(effects)) == (BACKFILL, EFFECTS)
    lib = runpy.run_path(str(tables))
    assert digest(core) == lib["CORE_REPLAY"]
    assert len({reviewed, candidate, api, cli}) == 4 and all(p.is_file() for p in (reviewed, candidate, api, cli))
    test = (root / "spec-export/tests/instruction_unary_tables.rs").read_bytes()
    assert lib["digest"](test) == TEST
    src = {k: (root / path).read_bytes() for k, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 19 and lib["digest"](src["BRIDGE"]) == lib["BRIDGE"]
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert lib["digest"](meet) == lib["MEET"]
    driver = runpy.run_path(str(core))
    pins = (("reviewed", reviewed), ("candidate", candidate))
    with tempfile.TemporaryDirectory() as tmp:
        rows = replay(driver, Path(tmp), pins, api, cli, src, unary(), lib["expected"](), lib, runpy.run_path(str(effects)), meet)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Unary replacement: 684 reviewed, 744 candidate, one native API and one native CLI call")


if __name__ == "__main__":
    main()
