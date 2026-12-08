"""Replay the historical inline Group while retaining live Right and R owners."""

import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

TEST = "b46968b1273ad9c556a8389b043a5c8474bf4e32cbca4423109d70300a161c5f"
LOCKS = (
    "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e",
    "5881449534f376f9b2448a95429489410c465856aa568612136560d71221c027",
    "8b197a75954a38071f47290fe66363aff663251712abdcbfef1d08810d17b427",
)
LEGACY = "3fb5ffe4070ca53816c12f672276c30626c021ca785d558f23b0bcc7f98eea33"
PROJECTED = "c321355a2a44611553fa6275d57e026b599b2ef57213192f0ba7ffff42ca5b85"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def historical(src, builder):
    b = builder["original_bridge"](src).decode()
    once = builder["once"]
    inlined = src["OPERAND"].decode().strip().removeprefix("package bootstrap\n\n#InstructionRightOperand: ")
    inlined = once(inlined, "#InstructionRightField.field", '*"right" | "left"')
    b = once(b, f"\tlet R = {inlined}\n", "\tlet R = #InstructionRightOperand\n")
    original = src["BRIDGE"].decode().splitlines()
    declarations = [next(line for line in original if line.startswith(f"#InstructionRight{helper}:"))
                    for helper in ("Field", "Operand")]
    return once(b, "\n\n\n// Executable recursion", "\n\n" + "\n".join(declarations) + "\n\n// Executable recursion").encode()


def controls(src, mask_probe, encode, sites, forced):
    yield "baseline", src["SELECTOR"], 0, ("firstRule", "nextRule"), True
    for mask in mask_probe["MASKS"]:
        yield f"mask-{mask}", mask_probe["make_context"](encode, sites, mask, forced), mask, ("firstRule", "nextRule"), False
    yield "natural", src["SELECTOR"], 0, ("firstRule", "nextRule"), False
    yield "left-twice", src["TWICE"], None, ("firstRule", "nextRule"), False
    yield "reverse-cursors", src["REVERSE"], 0, ("lastRule", "previousRule"), False
    for label, first, step in [("last-next", "lastRule", "nextRule"), ("first-previous", "firstRule", "previousRule")]:
        text = f'package bootstrap\n#InstructionLowering & {{module:[_,{{op:"{first}"}},{{body:[_,_,_,_,{{op:"{step}"}}]}},_]}}\n'
        yield label, text.encode(), 0, (first, step), False


def replay(driver, mask_probe, lane, cue, home, src, old, meets, sites):
    r = driver["Replay"](cue, home, {}, lane)
    encode = driver["encoded"]
    body = r.run("setup", "Binary-raw", ["export"], ["package.cue", "binary.cue"],
                 overrides={"package.cue": src["PACKAGE"], "binary.cue": src["BINARY"]})
    placed = r.run("setup", "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                   ["binary.json"], overrides={"binary.json": encode(json.loads(body))})
    original = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    operand = {"operand.cue": src["OPERAND"]}
    group = {"group.cue": src["GROUP"]}
    runtime = {"runtime.cue": src["RUNTIME"]}
    binary = {"binary-placed.cue": placed}
    module = {f"{n.lower()}.cue": src[n] for n in ("MODULE", "TEXT", "FIRST", "STEP")}
    core = {"core.cue": src["CORE"]}
    for reverse in (False, True):
        order = "reverse" if reverse else "forward"
        for default, forced in (("right", "left"), ("left", "right")):
            assert src["RIGHT"].count(b'*"right" | "left"') == 1
            right = {"right.cue": src["RIGHT"] if default == "right" else src["RIGHT"].replace(b'*"right" | "left"', b'"right" | *"left"')}
            for case, context, mask, cursors, legacy_only in controls(src, mask_probe, encode, sites, forced):
                for route in (("legacy",) if legacy_only else ("current", "legacy")):
                    tag = f"{route}-{default}-{order}-{case}"

                    def run(phase, flags, inputs, refuse=None):
                        argv = list(inputs)
                        if reverse:
                            argv.reverse()
                        return r.run(tag, phase, flags, argv, overrides=inputs, refuse=refuse)

                    def gate(name, inputs):
                        run(name, ["export", "-e", "#Instruction" + name], inputs)

                    bridge = original | ({"bridge.cue": old} if route == "legacy" else {})
                    # Unlike historical inline R, this legacy route still gates R.
                    gate("RightField", original | right)
                    gate("RightOperand", original | right | operand)
                    if route == "current":
                        gate("OperandCases", original | right | operand | group)
                    run("Core", ["export"], {"shape.cue": src["SHAPE"]} | core)
                    gate("BinaryTables", bridge | binary)
                    if route == "current":
                        gate("BinaryRuntime", bridge | right | operand | group | binary | runtime)
                    for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
                        gate(name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
                    inputs = bridge | core | binary | {"unary.cue": src["UNARY"], **{k: module[k] for k in ("text.cue", "first.cue", "step.cue")}} | right | operand
                    if route == "current":
                        inputs |= group | {"module.cue": module["module.cue"]} | runtime
                    inputs["context.cue"] = context
                    if lane == "candidate":
                        run("raw-full", ["export"], inputs, ALIAS)
                        name, meet = meets[route]
                        assert list(inputs).count("bridge.cue") == 1
                        inputs = {(name if n == "bridge.cue" else n): (meet if n == "bridge.cue" else data) for n, data in inputs.items()}
                    out = run("staged-full" if lane == "candidate" else "raw-full", ["export"], inputs)
                    tree = json.loads(out)
                    for i, path in enumerate(sites):
                        node = tree
                        for key in path:
                            node = node[int(key) if isinstance(node, list) else key]
                        field = ("left" if i == 1 else default) if mask is None else (forced if mask & (1 << i) else default)
                        assert node == {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": field}}}, (tag, path)
                        node["value"]["value"]["field"] = "right"
                    first, step = tree["module"][1], tree["module"][2]["body"][4]
                    assert (first, step) == ({"op": cursors[0]}, {"op": cursors[1]}), tag
                    first["op"], step["op"] = "firstRule", "nextRule"
                    assert sha(encode(tree)) == mask_probe["CANONICAL"], tag
    assert r.count == (1626 if lane == "candidate" else 1478), (lane, r.count)
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, field, masks, probe, reviewed, candidate, out = (Path(x).resolve() for x in sys.argv[1:])
    assert reviewed != candidate and all(p.is_file() for p in (reviewed, candidate))
    test = (root / "spec-export/tests/instruction_operand_cases.rs").read_bytes()
    assert sha(test) == TEST and tuple(sha(p.read_bytes()) for p in (core, field, masks)) == LOCKS
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 19
    sites = tuple(p.split("/")[1:] for p in re.findall(r'"(/cases/[^"\n]+)"', test.decode().split("const SITES:", 1)[1].split("fn wrap", 1)[0]))
    assert len(sites) == 9
    mask_probe = runpy.run_path(str(masks))
    assert sha(src["BRIDGE"]) == mask_probe["ORIGINAL"]
    builder = runpy.run_path(str(field))
    old = historical(src, builder)
    assert sha(old) == LEGACY
    legacy = builder["historical_meet"](old)
    current = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert sha(legacy) == PROJECTED and sha(current) == mask_probe["CURRENT"]
    meets = {"current": ("instruction-verifier-meet.cue", current), "legacy": ("historical-closed.cue", legacy)}
    driver = runpy.run_path(str(core))
    with tempfile.TemporaryDirectory() as temp:
        a = replay(driver, mask_probe, "reviewed", reviewed, Path(temp) / "reviewed", src, old, meets, sites)
        b = replay(driver, mask_probe, "candidate", candidate, Path(temp) / "candidate", src, old, meets, sites)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": a + b, "legacyBridgeSha256": LEGACY, "legacyMeetSha256": PROJECTED}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Group legacy replay: 72 comparisons per route, four historical baselines, 3104 Go calls")


if __name__ == "__main__":
    main()
