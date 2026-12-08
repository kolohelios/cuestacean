"""Replay both exact live Runtime tuples, including the historical inline Runtime."""

import hashlib
import itertools
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

TEST = "57253eb7312b474df95d53dc47c0418b9f3b56a8c808211ab4ffe185be4eab3d"
CORE = "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e"
TABLES = "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161"
ORIGINAL = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
CURRENT = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
HISTORICAL = "d6477e77d9a1492011d1bbb003f7bd6615f9078d1a41832ea21d03954c6c9666"
PROJECTED = "90dc65344e0dce7cc5f532519dde7247868e94f1ee7b27b0a05681adb14075fe"
CONTEXTS = "2a9afe7bc09825f0a0aeff1b0a75a37fc1ffda617983e0fe2f7ff486d2875d49"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
MASKS = (0, 511, 1, 2, 4, 8, 16, 32, 64, 128, 256, 170, 341, 255, 7, 85)
GROUP = (b"sum", b"less", b"lessEqual", b"greater", b"greaterEqual", b"notEqual", b"remainder", b"unify")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def once(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new, 1)


def historical(src):
    module_prefix = b"package bootstrap\n\n#InstructionModule: {\n"
    runtime_prefix = b"package bootstrap\n\n#InstructionBinaryRuntime: {\n"
    assert src["MODULE"].startswith(module_prefix) and src["MODULE"].endswith(b"}\n")
    assert src["RUNTIME"].startswith(runtime_prefix) and src["RUNTIME"].endswith(b"}\n")
    module = src["MODULE"][len(module_prefix):-2]
    b = once(src["BRIDGE"], b"#InstructionModule: close({module: _})\n\n", b"")
    b = once(b, b"\tmodule: #InstructionModule.module\n", module)
    before, shape = b.split(b"#InstructionBinaryRuntimeShape:")
    _, after = shape.split(b"// Executable recursion")
    b = before + b"// Executable recursion" + after
    lets, body = src["RUNTIME"][len(runtime_prefix):-2].split(b"\top: ")
    body = body.rstrip().replace(b"\n\t\t", b"\n\t\t\t").replace(b"\n\t]", b"\n\t\t]}")
    root = b"#InstructionLowering: #LoweringPolicy & {\n"
    b = once(b, root, root + lets)
    b = once(b, b"\t\tbinaryRuntime:    #InstructionBinaryRuntime", b"\t\tbinaryRuntime: {op: " + body)
    prefix, rest = b.split(b"\tcases: {\n")
    cases, suffix = rest.split(b"\n\t}\n}")
    cases = re.sub(rb"(?m)^(\t\t[^\n]*?) +_$", rb"\1 _", cases)
    return prefix + b"\tcases: {\n" + cases + b"\n\t}\n}" + suffix


def historical_meet(b):
    b = once(b, b"\t\t#InstructionBinaryTables.aliases\n",
             b'\t\tfor key, value in #InstructionBinaryTables.aliases {"\\(key)": value}\n')
    b = once(b, b"\taliases: {\n", b"\taliases: close({\n")
    b = once(b, b"\t}\n\tmodule: [{\n", b"\t})\n\tmodule: [{\n")
    b = once(b, b"\tcases: {\n\t\t#InstructionOperandCases.cases\n", b"\tcases: close({\n")
    for name in GROUP:
        b = once(b, b"\t\t" + name + b": _\n", b"\t\t" + name + b": #InstructionOperandCases.cases." + name + b"\n")
    return once(b, b"\t\tlistSlice: _\n\t}\n}", b"\t\tlistSlice: _\n\t})\n}")


def context(mask, field, sites):
    terms = []
    for i, path in enumerate(sites):
        if not (mask & (1 << i)):
            continue
        components = path[1:]
        value = f'"{field}"'
        for position in reversed(range(len(components))):
            part = components[position]
            if part.isdecimal():
                index = int(part)
                length = {("parts", 4): 6, ("parts", 1): 3, ("args", 1): 2}[components[position - 1], index]
                items = ["_"] * length
                items[index] = value
                value = "[" + ",".join(items) + "]"
            else:
                value = "{" + part + ":" + value + "}"
        terms.append(value)
    return ("package bootstrap\n#InstructionLowering & {cases:" + (" & ".join(terms) or "{}") + "}\n").encode()


def controls(sites):
    assert len(set(MASKS)) == len(MASKS) == 16
    for mask, answer in itertools.product(MASKS, ("left", "right")):
        yield f"mask-{mask}-{answer}", context(mask, answer, sites), mask, answer, "firstRule", "nextRule"
    for first, step, twice in itertools.product(("firstRule", "lastRule"), ("nextRule", "previousRule"), (False, True)):
        s = 'cases:{sum:{args:[_,{value:{value:{field:"left"}}}]}},' if twice else ""
        text = f'package bootstrap\n#InstructionLowering & {{{s}module:[_,{{op:"{first}"}},{{body:[_,_,_,_,{{op:"{step}"}}]}},_]}}\n'
        yield f"cursor-{first}-{step}-{'twice' if twice else 'natural'}", text.encode(), 2 if twice else 0, "left", first, step


def check_value(tree, sites, mask, answer, default, first, step, encode, tag):
    for i, path in enumerate(sites):
        node = tree
        for part in path[:-3]:
            node = node[int(part) if isinstance(node, list) else part]
        field = answer if mask & (1 << i) else default
        assert node == {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": field}}}, (tag, path)
        node["value"]["value"]["field"] = "right"
    head, tail = tree["module"][1], tree["module"][2]["body"][4]
    assert head == {"op": first} and tail == {"op": step}, tag
    head["op"], tail["op"] = "firstRule", "nextRule"
    assert sha(encode(tree)) == CANONICAL, tag


def replay(driver, lane, cue, home, src, old, meets, sites, cases, expected_tables):
    r = driver["Replay"](cue, home, {}, lane)
    encode = driver["encoded"]
    raw = r.run("setup", "Binary-raw", ["export"], ["package.cue", "binary-owner.cue"],
                overrides={"package.cue": src["PACKAGE"], "binary-owner.cue": src["BINARY"]})
    assert json.loads(raw) == expected_tables
    binary = r.run("setup", "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                   ["binary.json"], overrides={"binary.json": encode(json.loads(raw))})
    binary_input = {"binary.cue": binary}
    runtime = {"runtime.cue": src["RUNTIME"]}
    core = {"core.cue": src["CORE"]}
    module = {f"{name.lower()}.cue": src[name] for name in ("MODULE", "TEXT", "FIRST", "STEP")}
    right_marker = b'*"right" | "left"'
    assert src["RIGHT"].count(right_marker) == 1
    for reverse, default in itertools.product((False, True), ("right", "left")):
        order = "reverse" if reverse else "forward"
        right = {"right.cue": src["RIGHT"] if default == "right" else src["RIGHT"].replace(right_marker, b'"right" | *"left"')}
        operand = right | {"r.cue": src["R"]}
        group = operand | {"group.cue": src["GROUP"]}
        for label, context_bytes, mask, answer, first, step in cases:
            for route in ("current", "legacy"):
                tag = f"{route}-{default}-{order}-{label}"
                bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": old if route == "legacy" else src["BRIDGE"]}

                def run(phase, flags, inputs, refuse=None):
                    names = list(inputs)
                    if reverse:
                        names.reverse()
                    return r.run(tag, phase, flags, names, overrides=inputs, refuse=refuse)

                def gate(name, inputs):
                    run(name, ["export", "-e", "#Instruction" + name], inputs)

                # Probe::full uses the historical bridge in its isolated gates too.
                gate("RightField", bridge | right)
                gate("RightOperand", bridge | operand)
                gate("OperandCases", bridge | group)
                gate("BinaryTables", bridge | binary_input)
                if route == "current":
                    gate("BinaryRuntime", bridge | group | binary_input | runtime)
                run("Core", ["export"], {"shape.cue": src["SHAPE"]} | core)
                for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
                    gate(name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
                inputs = bridge | {"unary.cue": src["UNARY"], **{k: module[k] for k in ("text.cue", "first.cue", "step.cue")}}
                inputs |= group | binary_input
                if route == "current":
                    inputs |= runtime
                inputs |= core
                if route == "current":
                    inputs["module.cue"] = src["MODULE"]
                inputs["context.cue"] = context_bytes
                phase = "raw-full"
                if lane == "candidate":
                    run(phase, ["export"], inputs, ALIAS)
                    name, meet = meets[route]
                    assert list(inputs).count("bridge.cue") == 1
                    inputs = {(name if k == "bridge.cue" else k): (meet if k == "bridge.cue" else data) for k, data in inputs.items()}
                    phase = "staged-full"
                tree = json.loads(run(phase, ["export"], inputs))
                check_value(tree, sites, mask, answer, default, first, step, encode, tag)
    assert r.count == (3682 if lane == "candidate" else 3362), (lane, r.count)
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, probe, reviewed, candidate, out = (Path(v).resolve() for v in sys.argv[1:])
    assert reviewed != candidate and all(p.is_file() for p in (reviewed, candidate))
    assert sha(core.read_bytes()) == CORE and sha(tables.read_bytes()) == TABLES
    test = (root / "spec-export/tests/instruction_binary_runtime.rs").read_bytes()
    assert sha(test) == TEST
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 17 and sha(src["BRIDGE"]) == ORIGINAL
    inventory = test.decode().split("const SITES:", 1)[1].split("fn wrapped", 1)[0]
    leaves = re.findall(r'"(/cases/[^"\n]+)"', inventory)
    assert len(leaves) == len(set(leaves)) == 9 and all(p.endswith("/value/value/field") for p in leaves)
    sites = tuple(tuple(p.split("/")[1:]) for p in leaves)
    cases = tuple(controls(sites))
    assert len(cases) == 40 and len({case[1] for case in cases[:32]}) == 31
    assert sha(b"".join(case[1] + b"\0" for case in cases)) == CONTEXTS
    old = historical(src)
    assert sha(old) == HISTORICAL
    legacy = historical_meet(old)
    current = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert sha(legacy) == PROJECTED and sha(current) == CURRENT
    meets = {"current": ("instruction-verifier-meet.cue", current), "legacy": ("historical-closed.cue", legacy)}
    driver = runpy.run_path(str(core))
    expected_tables = runpy.run_path(str(tables))["expected"]()
    with tempfile.TemporaryDirectory() as temp:
        a = replay(driver, "reviewed", reviewed, Path(temp) / "reviewed", src, old, meets, sites, cases, expected_tables)
        b = replay(driver, "candidate", candidate, Path(temp) / "candidate", src, old, meets, sites, cases, expected_tables)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": a + b, "legacyBridgeSha256": HISTORICAL,
                   "legacyMeetSha256": PROJECTED, "contextInventorySha256": CONTEXTS}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Runtime legacy replay: 160 comparisons per route per pin, 7044 Go calls")


if __name__ == "__main__":
    main()
