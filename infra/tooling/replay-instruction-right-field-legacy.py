"""Compare the historical inline Right preference and current live-owner tuple."""

import itertools
import json
import re
import runpy
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

TABLES = "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"
STAGED = "instruction-verifier-meet.cue"
INVERSE = "5881449534f376f9b2448a95429489410c465856aa568612136560d71221c027"
LEGACY = "614eeb08cb376d374b0c70054cf6cb35d779713303e23dd5d4a2c6715afd0afd"
LEGACY_MEET = "9bfdeb395b3e5f09c956c544422567220180fa4d16b7710baffc3a3b14f98b58"
CONTEXTS = "3108862ff17d2f06666299813e5939de7a6659a12f8294cba9cb9cd039715393"
MASKS = (*[1 << i for i in range(9)], 0, 511, 341, 170)
PREF = b'*"right" | "left"'
FLIPPED = b'"right" | *"left"'


def context(mask, field, sites):
    leaf = f'{{value: value: field: "{field}"}}'
    terms = []
    for i, (_, key, *_) in enumerate(sites):
        if mask & (1 << i):
            body = (f"parts: [_, _, _, _, {leaf}, _]" if i == 0 else
                    f"parts: [_, {{args: [_, {leaf}]}}, _]" if i == 8 else f"args: [_, {leaf}]")
            terms.append(f"{key}: {{{body}}}")
    return ("package bootstrap\n#InstructionLowering & {cases: {" + ",\n".join(terms) + "}}\n").encode()


def mixed(first, step):
    return (f'package bootstrap\n#InstructionLowering & {{module: [_, {{op: "{first}"}}, '
            f'{{body: [_, _, _, _, {{op: "{step}"}}]}}, _]}}\n').encode()


def controls(src, sites, default, forced):
    yield "baseline", src["SELECTOR"], 0, ("firstRule", "nextRule"), ("legacy",)
    routes = ("current", "legacy")
    for mask in MASKS:
        yield f"mask-{mask}", context(mask, forced, sites), mask, ("firstRule", "nextRule"), routes
    if default == "right":
        yield "natural", src["SELECTOR"], 0, ("firstRule", "nextRule"), routes
        yield "left-twice", src["TWICE"], 2, ("firstRule", "nextRule"), routes
        yield "reverse-cursors", src["REVERSE"], 0, ("lastRule", "previousRule"), routes
        for first, step in (("firstRule", "previousRule"), ("lastRule", "nextRule")):
            yield f"{first}-{step}", mixed(first, step), 0, (first, step), routes


def replay(driver, lane, cue, home, src, old, current, legacy, sites, expected_tables, base, inverse):
    r = driver["Replay"](cue, home, {}, lane)
    encode = driver["encoded"]
    core = {"core.cue": src["CORE"]}
    module = {f"{n.lower()}.cue": src[n] for n in ("MODULE", "TEXT", "FIRST", "STEP")}
    for reverse, default in itertools.product((False, True), ("right", "left")):
        order = "reverse" if reverse else "forward"
        forced = "left" if default == "right" else "right"
        owner, historical, historical_meet = ((src["OWNER"], old, legacy) if default == "right"
                                               else tuple(inverse(x) for x in (src["OWNER"], old, legacy)))
        right = {"right.cue": owner}
        operand = right | {"operand.cue": src["OPERAND"]}
        group = operand | {"group.cue": src["GROUP"]}
        runtime = {"runtime.cue": src["RUNTIME"]}
        for label, ctx, mask, cursors, routes in controls(src, sites, default, forced):
            for route in routes:
                live = route == "current"
                tag = f"{route}-{default}-{order}-{label}"
                bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"] if live else historical}

                def invoke(phase, flags, inputs, refuse=None, fixed_order=False):
                    argv = list(inputs)
                    if reverse and not fixed_order:
                        argv.reverse()
                    return r.run(tag, phase, flags, argv, overrides=inputs, refuse=refuse)

                def gate(name, inputs):
                    return invoke(name, ["export", "-e", "#Instruction" + name], inputs)

                if live:
                    assert json.loads(gate("RightField", bridge | right)) == {"field": default}
                    gate("RightOperand", bridge | operand)
                    gate("OperandCases", bridge | group)
                invoke("Core", ["export"], {"core-shape.cue": src["CORE_SHAPE"]} | core)
                raw = invoke("Binary-raw", ["export"], {"package.cue": src["PACKAGE"], "binary.cue": src["BINARY"]})
                assert json.loads(raw) == expected_tables
                binary_import = invoke("Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                                       {"data.json": raw}, fixed_order=True)
                binary = {"binary-placed.cue": binary_import}
                assert json.loads(gate("BinaryTables", bridge | binary)) == expected_tables
                if live:
                    gate("BinaryRuntime", bridge | group | binary | runtime)
                for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
                    gate(name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
                inputs = bridge | core | binary | {"unary.cue": src["UNARY"], **{k: module[k] for k in ("text.cue", "first.cue", "step.cue")}}
                if live:
                    inputs |= right | {"module.cue": src["MODULE"], "operand.cue": src["OPERAND"], "group.cue": src["GROUP"]} | runtime
                inputs["context.cue"] = ctx
                phase = "raw-full"
                if lane == "candidate":
                    invoke(phase, ["export"], inputs, base["ALIAS"])
                    name, meet = ((STAGED, current) if live else ("historical-closed.cue", historical_meet))
                    inputs = {(name if k == "bridge.cue" else k): (meet if k == "bridge.cue" else v) for k, v in inputs.items()}
                    phase = "staged-full"
                policy = json.loads(invoke(phase, ["export"], inputs))
                for i, path in enumerate(sites):
                    node = policy
                    for key in path:
                        node = node[int(key) if isinstance(node, list) else key]
                    field = forced if mask & (1 << i) else default
                    assert node == {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": field}}}, (lane, tag, path)
                    node["value"]["value"]["field"] = "right"
                first, step = policy["module"][1], policy["module"][2]["body"][4]
                assert (first, step) == ({"op": cursors[0]}, {"op": cursors[1]}), (lane, tag)
                first["op"], step["op"] = "firstRule", "nextRule"
                assert base["sha"](encode(policy)) == CANONICAL, (lane, tag)
    assert r.count == (1528 if lane == "candidate" else 1400), (lane, r.count)
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, backfill, core, tables, probe, reviewed, candidate, out = (Path(v).resolve() for v in sys.argv[1:])
    assert reviewed != candidate and reviewed.is_file() and candidate.is_file()
    assert sha256(backfill.read_bytes()).hexdigest() == INVERSE
    base = runpy.run_path(str(backfill))
    sha = base["sha"]
    assert sha(core.read_bytes()) == base["HELPER"] and sha(tables.read_bytes()) == TABLES
    test = (root / "spec-export/tests/instruction_right_field.rs").read_bytes()
    assert sha(test) == base["TEST"]
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 20 and sha(src["BRIDGE"]) == base["BRIDGE"]
    inventory = test.decode().split("const SITES:", 1)[1].split("fn executable", 1)[0]
    leaves = re.findall(r'"(/cases/[^"\n]+)"', inventory)
    assert len(leaves) == len(set(leaves)) == 9 and all(p.endswith("/value/value/field") for p in leaves)
    sites = tuple(tuple(p.split("/")[1:-3]) for p in leaves)
    contexts = [context(mask, answer, sites) for answer, mask in itertools.product(("left", "right"), MASKS)]
    contexts += [mixed("firstRule", "previousRule"), mixed("lastRule", "nextRule")]
    assert sha(b"".join(x + b"\0" for x in contexts)) == CONTEXTS
    old = base["original_bridge"](src)
    legacy = base["historical_meet"](old)
    current = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert (sha(old), sha(legacy), sha(current)) == (LEGACY, LEGACY_MEET, base["MEET"])
    driver = runpy.run_path(str(core))
    expected_tables = runpy.run_path(str(tables))["expected"]()

    def inverse(data):
        return base["once"](data, PREF, FLIPPED)

    assert inverse(legacy) == base["historical_meet"](inverse(old))
    with tempfile.TemporaryDirectory() as temp:
        a = replay(driver, "reviewed", reviewed, Path(temp) / "reviewed", src, old, current, legacy, sites, expected_tables, base, inverse)
        b = replay(driver, "candidate", candidate, Path(temp) / "candidate", src, old, current, legacy, sites, expected_tables, base, inverse)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": a + b, "historicalBridgeSha256": [LEGACY, sha(inverse(old))],
                   "historicalMeetSha256": [LEGACY_MEET, sha(inverse(legacy))],
                   "contextInventorySha256": CONTEXTS}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Right Field legacy replay: 62 pairs and four historical baselines per pin; 2928 Go calls")


if __name__ == "__main__":
    main()
