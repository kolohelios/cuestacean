"""Isolate historical inline Group alias and case admission in the natural tuple."""

import json
import re
import runpy
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

LOCKS = (
    "14987642a45312ce254bd098917f3077bb86f2aefd1cafc0bef580303d4cd5b1",  # Group inverse
    "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e",  # runner
    "5881449534f376f9b2448a95429489410c465856aa568612136560d71221c027",  # historical builder
    "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161",  # Binary expectation
)
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"
CLOSURE = "#InstructionLowering.aliases.length: field not allowed:"
EXTRAS = {"aliases": "unaryRuntime", "cases": {"op": "text", "value": "unused"}}
CONTEXTS = {
    "natural": None,
    "aliases": b'package bootstrap\n#InstructionLowering & {aliases: {unknown: "unaryRuntime"}}\n',
    "cases": b'package bootstrap\n#InstructionLowering & {cases: {unknown: {op: "text", value: "unused"}}}\n',
}


def sha(data):
    return sha256(data).hexdigest()


def forms(raw, builder, group):
    once = builder["once"]
    plain = once(raw.decode(), "\t\t#InstructionBinaryTables.aliases\n",
                 '\t\tfor key, value in #InstructionBinaryTables.aliases {"\\(key)": value}\n')

    def aliases(text):
        text = once(text, "\tlet R = #InstructionRightOperand\n\taliases: {\n",
                    "\tlet R = #InstructionRightOperand\n\taliases: close({\n")
        return once(text, "\n\t}\n\tmodule: [{", "\n\t})\n\tmodule: [{")

    def cases(text):
        text = once(text, '\tcases: {\n\t\t"null": _', '\tcases: close({\n\t\t"null": _')
        return once(text, "\t\tlistSlice: _\n\t}\n}", "\t\tlistSlice: _\n\t})\n}")

    both = cases(aliases(plain)).encode()
    assert both == builder["historical_meet"](raw) and sha(both) == group["PROJECTED"]
    result = {"raw": raw, "projected-open": plain.encode(), "aliases-only": aliases(plain).encode(),
              "cases-only": cases(plain).encode(), "closed": both}
    assert tuple(sha(result[name]) for name in ("projected-open", "aliases-only", "cases-only")) == (
        "c7d0d491ed9915a91462983e7b407bbd560d68a786380b681628bc5530c95a08",
        "fec52ecf9794482cc0ae593f189a53d45c5cccc696cd00be4ae1b21f37e6571e",
        "9f1af9fe7ec288088c98fe425b44bf3cbe9e07de7158199137aeda1dde57d83b",
    )
    return result


def rejection(lane, bridge, test):
    if lane == "candidate" and bridge == "raw":
        return CLOSURE
    if test == "aliases" and bridge in ("raw", "aliases-only", "closed"):
        return "aliases.unknown: field not allowed:"
    if test == "cases" and bridge in ("cases-only", "closed"):
        return "cases.unknown: field not allowed:"
    return None


def replay(r, src, bridges, encode, binary_want):
    data = r.run("setup", "Binary-raw", ["export"], ["package.cue", "binary.cue"],
                 overrides={"package.cue": src["PACKAGE"], "binary.cue": src["BINARY"]})
    assert json.loads(data) == binary_want
    placed = r.run("setup", "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                   ["binary.json"], overrides={"binary.json": encode(json.loads(data))})
    original = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    legacy = original | {"bridge.cue": bridges["raw"]}
    right = {"right.cue": src["RIGHT"]}
    operand = {"operand.cue": src["OPERAND"]}
    core = {"core.cue": src["CORE"]}
    binary = {"binary-placed.cue": placed}
    module = {f"{k.lower()}.cue": src[k] for k in ("MODULE", "TEXT", "FIRST", "STEP")}
    for reverse in (False, True):
        order = "reverse" if reverse else "forward"

        def run(tag, phase, flags, files, **checks):
            argv = list(files)
            return r.run(f"{tag}-{order}", phase, flags, argv[::-1] if reverse else argv, overrides=files, **checks)

        def gate(name, files):
            return run("legacy-gates", name, ["export", "-e", "#Instruction" + name], files)

        gate("RightField", original | right)
        gate("RightOperand", original | right | operand)
        run("legacy-gates", "Core", ["export"], {"shape.cue": src["SHAPE"]} | core)
        gate("BinaryTables", legacy | binary)
        for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
            gate(name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
        base = legacy | core | binary | {"unary.cue": src["UNARY"]} | {k: module[k] for k in ("text.cue", "first.cue", "step.cue")}
        base |= right | operand | {"context.cue": src["SELECTOR"]}
        for role, bridge in bridges.items():
            files = base | {"bridge.cue": bridge}
            for test, extra in CONTEXTS.items():
                operands = files if extra is None else files | {"extra.cue": extra}
                refuse = rejection(r.lane, role, test)
                out = run(test, role + "-full", ["export"], operands, refuse=refuse)
                if refuse is None:
                    value = json.loads(out)
                    if test != "natural":
                        assert encode(value[test].pop("unknown")) == encode(EXTRAS[test])
                    assert sha(encode(value)) == CANONICAL, (r.lane, order, role, test)
    assert r.count == 48, (r.lane, r.count)
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, group, core, historical, tables, reviewed, candidate, output = (Path(x).resolve() for x in sys.argv[1:])
    assert reviewed != candidate and all(p.is_file() for p in (reviewed, candidate))
    helpers = group, core, historical, tables
    assert tuple(sha(p.read_bytes()) for p in helpers) == LOCKS
    group, driver, builder, binary = (runpy.run_path(str(p)) for p in helpers)
    test = (root / "spec-export/tests/instruction_operand_cases.rs").read_bytes()
    assert sha(test) == group["TEST"]
    src = {key: (root / path).read_bytes() for key, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 19 and sha(src["BRIDGE"]) == BRIDGE
    old = group["historical"](src, builder)
    assert sha(old) == group["LEGACY"]
    bridges = forms(old, builder, group)
    with tempfile.TemporaryDirectory() as temp:
        observations = []
        for lane, pin in (("reviewed", reviewed), ("candidate", candidate)):
            r = driver["Replay"](pin, Path(temp) / lane, {}, lane)
            observations += replay(r, src, bridges, driver["encoded"], binary["expected"]())
    with output.open("x", encoding="utf-8") as receipt:
        json.dump({"bridgeSha256": {k: sha(v) for k, v in bridges.items()}, "observations": observations},
                  receipt, indent=2, sort_keys=True)
        receipt.write("\n")
    print("Historical inline Group admission: 60 full exports and 36 prerequisite calls")


if __name__ == "__main__":
    main()
