"""Replay the standalone renames and original live Group source effects."""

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
    "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161",
    "28c7d33d1ec998f5dc7f6dc0b61e046ef46bb5e00f5c3b3a3bb63505545654c5",
)
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
STAGED = "instruction-verifier-meet.cue"
GROUP = "#InstructionOperandCases"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def once(data, old, new):
    assert data.count(old) == 1, old
    return data.replace(old, new, 1)


def rename(data):
    for old, new in (
        (b"#InstructionOperandCases", b"#IndependentGroup"),
        (b"#InstructionRightOperand", b"#OtherOperand"),
        (b"let L =", b"let LocalLeft ="), (b"let R =", b"let LocalRight ="),
        (b"leftOperand: L", b"leftOperand: LocalLeft"), (b"[L, R]", b"[LocalLeft, LocalRight]"),
    ):
        data = data.replace(old, new)
    return data


def inventory(value):
    if isinstance(value, dict):
        yield "object"
        for v in value.values():
            yield from inventory(v)
    elif isinstance(value, list):
        yield "array"
        for v in value:
            yield from inventory(v)
    else:
        assert isinstance(value, str)
        yield "leaf"


def replay(driver, lane, cue, home, src, meet, tables, expectations):
    r = driver["Replay"](cue, home, {}, lane)
    encode = driver["encoded"]
    group_value, wrapper = expectations["group_value"], expectations["wrapper"]
    want = group_value()
    shape = list(inventory(want))
    assert tuple(shape.count(k) for k in ("leaf", "array", "object")) == (89, 9, 64)
    left_effect = group_value()
    left_effect["leftOperand"] = wrapper("right")
    for name, value in left_effect["cases"].items():
        call = value["parts"][1] if name == "unify" else value
        call["args"][0] = wrapper("right")
    sum_effect = group_value()
    sum_effect["cases"]["sum"]["path"] = "runtime::changed_sum"
    mutations = (
        ("left-field", once(src["GROUP"], b'field: "left"', b'field: "right"'), left_effect),
        ("sum-method", once(src["GROUP"], b"runtime::sum", b"runtime::changed_sum"), sum_effect),
    )
    raw = r.run("setup", "Binary-raw", ["export"], ["package.cue", "binary.cue"],
                overrides={"package.cue": src["PACKAGE"], "binary.cue": src["BINARY"]})
    assert json.loads(raw) == tables
    placed = r.run("setup", "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                   ["binary.json"], overrides={"binary.json": encode(json.loads(raw))})
    binary = {"binary-placed.cue": placed}
    orig = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    right = {"right.cue": src["RIGHT"]}
    right_r = right | {"operand.cue": src["OPERAND"]}
    core = {"core.cue": src["CORE"]}
    module = {f"{key.lower()}.cue": src[key] for key in ("MODULE", "TEXT", "FIRST", "STEP")}
    runtime = {"runtime.cue": src["RUNTIME"]}
    for reverse in (False, True):
        suffix = "-reverse" if reverse else "-forward"

        def invoke(case, phase, flags, inputs, **checks):
            args = list(inputs)
            if reverse:
                args.reverse()
            return r.run(case + suffix, phase, flags, args, overrides=inputs, **checks)

        def isolated(label, group):
            return json.loads(invoke(label, "isolated", ["export", "-e", GROUP], orig | right_r | {"group.cue": group}))

        for attempt in (1, 2):
            assert isolated(f"repeat-{attempt}", src["GROUP"]) == want
        renamed = right | {"renamed-r.cue": rename(src["OPERAND"]), "renamed-group.cue": rename(src["GROUP"]),
                           "root.cue": b"package bootstrap\n#IndependentGroup\n"}
        assert json.loads(invoke("renamed", "isolated", ["export"], renamed)) == want

        def full(label, owner, expected):
            group = right_r | {"group.cue": owner}

            def gate(name, files):
                return invoke(label, name, ["export", "-e", "#Instruction" + name], files)

            assert json.loads(gate("RightField", orig | right)) == {"field": "right"}
            assert json.loads(gate("RightOperand", orig | right_r)) == wrapper("right")
            assert json.loads(gate("OperandCases", orig | group)) == expected
            invoke(label, "Core", ["export"], {"shape.cue": src["SHAPE"]} | core)
            assert json.loads(gate("BinaryTables", orig | binary)) == tables
            gate("BinaryRuntime", orig | group | binary | runtime)
            for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
                gate(name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
            inputs = orig | core | binary | {"unary.cue": src["UNARY"], **{k: module[k] for k in ("text.cue", "first.cue", "step.cue")}}
            inputs |= group | {"module.cue": src["MODULE"]} | runtime | {"context.cue": src["SELECTOR"]}
            phase = "raw-full"
            if lane == "candidate":
                invoke(label, phase, ["export"], inputs, refuse=ALIAS)
                inputs = {(STAGED if n == "bridge.cue" else n): (meet if n == "bridge.cue" else v) for n, v in inputs.items()}
                phase = "staged-full"
            return json.loads(invoke(label, phase, ["export"], inputs))

        for label, owner, expected in mutations:
            assert isolated(label, owner) == expected
            policy = full(label, owner, expected)
            baseline = full(label + "-baseline", src["GROUP"], want)
            assert sha(encode(baseline)) == CANONICAL
            baseline["cases"].update(expected["cases"])
            baseline["cases"]["binaryRuntime"]["parts"][2] = expected["leftOperand"]
            assert policy == baseline, (lane, label, suffix)
    assert r.count == (108 if lane == "candidate" else 100), (lane, r.count)
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, owners, projection, reviewed, candidate, out = (Path(p).resolve() for p in sys.argv[1:])
    assert reviewed != candidate and all(p.is_file() for p in (reviewed, candidate))
    assert tuple(sha(p.read_bytes()) for p in (core, tables, owners)) == LOCKS
    test = (root / "spec-export/tests/instruction_operand_cases.rs").read_bytes()
    assert sha(test) == TEST
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 19 and sha(src["BRIDGE"]) == BRIDGE
    meet = runpy.run_path(str(projection))["closed_cases"](src["BRIDGE"])
    assert sha(meet) == MEET
    driver = runpy.run_path(str(core))
    expected_tables = runpy.run_path(str(tables))["expected"]()
    expected_owners = runpy.run_path(str(owners))
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        a = replay(driver, "reviewed", reviewed, home / "reviewed", src, meet, expected_tables, expected_owners)
        b = replay(driver, "candidate", candidate, home / "candidate", src, meet, expected_tables, expected_owners)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": a + b}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Live Group source effects: 100 reviewed and 108 candidate calls")


if __name__ == "__main__":
    main()
