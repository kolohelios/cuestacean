"""Replay the exporter test's exact live Right Operand mask comparisons."""

import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path


TEST = "56dc766d3409f36931f94b5dc680cd17d91d6f310f02800e0800abc073275778"
DRIVER = "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e"
INVERSE = "5881449534f376f9b2448a95429489410c465856aa568612136560d71221c027"
ORIGINAL = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
CURRENT = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
LEGACY = "0f24a8a8fe5867d8b438bcfa3501dcf5a9a6e407dffe4c72dcc4d48f67e35c7b"
PROJECTED = "7ec8b726d218c465cc848028c3acff76ba6dabc9319fde6ed8826833f2945eeb"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
MASKS = (*[1 << i for i in range(9)], 0, 511, 341, 170)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def make_context(encode, sites, mask, field):
    leaf = encode({"value": {"value": {"field": field}}}).decode()
    terms = []
    for i, (_, name, *_) in enumerate(sites):
        if mask & (1 << i):
            body = (f"parts:[_,_,_,_,{leaf},_]" if i == 0 else
                    f"parts:[_,{{args:[_,{leaf}]}},_]" if i == 8 else f"args:[_,{leaf}]")
            terms.append(f"{name}:{{{body}}}")
    return ("package bootstrap\n#InstructionLowering & {cases:{" + ",".join(terms) + "}}\n").encode()


def replay(driver, cue, lane, home, src, old, meets, sites):
    r = driver["Replay"](cue, home, {}, lane)
    encode = driver["encoded"]
    raw = r.run("setup", "Binary-raw", ["export"], ["package.cue", "binary.cue"],
                overrides={"package.cue": src["PACKAGE"], "binary.cue": src["BINARY"]})
    placed = r.run("setup", "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                   ["data.json"], overrides={"data.json": encode(json.loads(raw))})
    original = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    module = {f"{n.lower()}.cue": src[n] for n in ("MODULE", "TEXT", "FIRST", "STEP")}
    group = {"operand.cue": src["OWNER"], "group.cue": src["GROUP"], "runtime.cue": src["RUNTIME"]}
    binary = {"binary-placed.cue": placed}
    core = {"core.cue": src["CORE"]}
    for reverse in (False, True):
        order = "reverse" if reverse else "forward"
        for default, forced in (("right", "left"), ("left", "right")):
            provider = src["RIGHT"]
            assert provider.count(b'*"right" | "left"') == 1
            if default == "left":
                provider = provider.replace(b'*"right" | "left"', b'"right" | *"left"')
            right = {"right.cue": provider}
            for mask in (None, *MASKS):
                for route in (("legacy",) if mask is None else ("current", "legacy")):
                    tag = f"{route}-{default}-{order}-{mask if mask is not None else 'baseline'}"

                    def run(stage, flags, files, refuse=None):
                        args = list(files)
                        if reverse:
                            args.reverse()
                        return r.run(tag, stage, flags, args, overrides=files, refuse=refuse)

                    def gate(name, files):
                        run(name, ["export", "-e", "#Instruction" + name], files)

                    bridge = original | ({"bridge.cue": old} if route == "legacy" else {})
                    if route == "current":
                        gate("RightField", original | right)
                        gate("RightOperand", original | right | {"operand.cue": group["operand.cue"]})
                        gate("OperandCases", original | right | {k: group[k] for k in ("operand.cue", "group.cue")})
                    run("Core", ["export"], {"shape.cue": src["SHAPE"]} | core)
                    gate("BinaryTables", bridge | binary)
                    if route == "current":
                        gate("BinaryRuntime", bridge | right | {k: group[k] for k in ("operand.cue", "group.cue")} | binary | {"runtime.cue": group["runtime.cue"]})
                    for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
                        gate(name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
                    inputs = bridge | core | binary | {"unary.cue": src["UNARY"], **{k: module[k] for k in ("text.cue", "first.cue", "step.cue")}} | right
                    if route == "current":
                        inputs |= {"operand.cue": group["operand.cue"], "module.cue": module["module.cue"],
                                   "group.cue": group["group.cue"], "runtime.cue": group["runtime.cue"]}
                    inputs["context.cue"] = src["SELECTOR"] if mask is None else make_context(encode, sites, mask, forced)
                    if lane == "candidate":
                        run("raw-full", ["export"], inputs, ALIAS)
                        assert list(inputs).count("bridge.cue") == 1
                        name, meet = meets[route]
                        inputs = {(name if n == "bridge.cue" else n): (meet if n == "bridge.cue" else data) for n, data in inputs.items()}
                    out = run("staged-full" if lane == "candidate" else "raw-full", ["export"], inputs)
                    tree = json.loads(out)
                    for i, path in enumerate(sites):
                        node = tree
                        for k in path:
                            node = node[int(k) if isinstance(node, list) else k]
                        field = forced if mask is not None and mask & (1 << i) else default
                        expected = {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": field}}}
                        assert encode(node) == encode(expected), (lane, tag, path, node)
                        node["value"]["value"]["field"] = "right"
                    assert sha(encode(tree)) == CANONICAL, (lane, tag)
    assert r.count == (1074 if lane == "candidate" else 966), (lane, r.count)
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, driver_path, inverse_path, projector, reviewed, candidate, out = (Path(x).resolve() for x in sys.argv[1:])
    assert reviewed != candidate and all(p.is_file() for p in (reviewed, candidate))
    test = (root / "spec-export/tests/instruction_right_operand.rs").read_bytes()
    assert sha(test) == TEST and sha(driver_path.read_bytes()) == DRIVER and sha(inverse_path.read_bytes()) == INVERSE
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 21 and sha(src["BRIDGE"]) == ORIGINAL
    sites = tuple(p.split("/")[1:] for p in re.findall(r'"(/cases/[^"\n]+)"', test.decode().split("const SITES:", 1)[1].split("fn source", 1)[0]))
    assert len(sites) == 9
    base = runpy.run_path(str(inverse_path))
    old = base["original_bridge"](src | {"OPERAND": src["OWNER"]}).decode()
    # This inverse keeps a separate raw Right owner. The Right Field version
    # inlines its preference. Restore exactly the two differences from Rust.
    old = base["once"](old, "\n\n\n// Executable recursion", "\n\n#InstructionRightField: close({field: string})\n\n// Executable recursion")
    old = base["once"](old, '*"right" | "left"', "#InstructionRightField.field").encode()
    assert sha(old) == LEGACY
    legacy = base["historical_meet"](old)
    current = runpy.run_path(str(projector))["closed_cases"](src["BRIDGE"])
    assert sha(legacy) == PROJECTED and sha(current) == CURRENT
    meets = {"current": ("instruction-verifier-meet.cue", current), "legacy": ("historical-closed.cue", legacy)}
    driver = runpy.run_path(str(driver_path))
    with tempfile.TemporaryDirectory() as temp:
        a = replay(driver, reviewed, "reviewed", Path(temp) / "reviewed", src, old, meets, sites)
        b = replay(driver, candidate, "candidate", Path(temp) / "candidate", src, old, meets, sites)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": a + b, "legacyBridgeSha256": LEGACY, "legacyMeetSha256": PROJECTED}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Right Operand mask replay: 52 masks per route, four historical baselines, 2040 Go calls")


if __name__ == "__main__":
    main()
