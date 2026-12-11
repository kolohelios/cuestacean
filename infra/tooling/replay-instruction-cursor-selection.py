"""Replay the fixed live-versus-selected Module First/Step Cargo test."""

import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

TEST = "d5b65d7c2c5c79e15f5acb815cef004945438c1982d92847351806037199989c"
DRIVER = "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e"
TABLES = "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161"
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"
CONTEXTS = "3765d118451a6a724d87bda048ca78003e044b4b46c1187a80d4887b4d784872"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
FIRST_CONFLICT = 'module.1.op: conflicting values "firstRule" and "lastRule":'
STEP_CONFLICT = 'module.2.body.4.op: conflicting values "nextRule" and "previousRule":'
CHOICES = (("firstRule", "nextRule"), ("lastRule", "previousRule"),
           ("lastRule", "nextRule"), ("firstRule", "previousRule"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def context(first, step):
    return (f'package bootstrap\n#InstructionLowering & {{module:[_,{{op:"{first}"}},'
            f'{{body:[_,_,_,_,{{op:"{step}"}}]}},_]}}\n').encode()


def materialize(driver, native, api, home, src):
    home.mkdir()
    cli = driver["Replay"](native, home / "cli", {}, "native")
    library = driver["Replay"](api, home / "api", {}, "native-api")
    data = {}
    for label, (first, step) in [("baseline", CHOICES[0]), *((f"cursor-{i}", pair) for i, pair in enumerate(CHOICES))]:
        result = []
        for name, preferred, other, expected in (("FIRST", "firstRule", "lastRule", first),
                                                  ("STEP", "nextRule", "previousRule", step)):
            owner = src[name]
            if expected != preferred:
                p, o = f'"{preferred}"'.encode(), f'"{other}"'.encode()
                assert owner.count(b"*" + p) == owner.count(o) == 1
                owner = owner.replace(b"*" + p, p).replace(o, b"*" + o)
            tool_input = {"renamed-owner.cue": owner, "other-root.cue": src[name + "_ROOT"]}
            assert sum(map(len, tool_input.values())) <= 65536
            out = library.run(label, name, [], list(tool_input), overrides=tool_input)
            assert len(out) <= 65536 and json.loads(out) == {"op": expected}
            assert cli.run(label, name, [], list(tool_input), overrides=tool_input) == out
            result.append(out)
        data[label] = result
    assert (cli.count, library.count) == (10, 10) and data["baseline"] == data["cursor-0"]
    return cli.rows + library.rows, data


def policy(r, encode, src, meet, expected_tables, label, first, step, ctx, reverse, expected, *, action="export", conflict=False):
    tag = label + ("-reverse" if reverse else "-forward")

    def invoke(phase, flags, inputs, *, fixed=False, **checks):
        names = list(inputs)
        if reverse and not fixed:
            names.reverse()
        return r.run(tag, phase, flags, names, overrides=inputs, **checks)

    orig = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    core = {"core.cue": src["CORE"]}
    invoke("Core", ["export"], {"core-shape.cue": src["CORE_SHAPE"]} | core)
    raw = invoke("Binary-raw", ["export"], {"binary-package.cue": src["PACKAGE"], "binary-raw.cue": src["BINARY"]})
    assert json.loads(raw) == expected_tables
    binary_data = invoke("Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                         {"binary.json": raw}, fixed=True)
    binary = {"binary-placed.cue": binary_data}
    right = {"right.cue": src["RIGHT"]}
    operand = right | {"operand.cue": src["OPERAND"]}
    group = operand | {"group.cue": src["GROUP"]}
    runtime = {"runtime.cue": src["RUNTIME"]}
    for name, files in (("BinaryTables", binary), ("RightField", right), ("RightOperand", operand),
                        ("OperandCases", group), ("BinaryRuntime", group | binary | runtime)):
        invoke(name, ["export", "-e", "#Instruction" + name], orig | files)
    module = {"module.cue": src["MODULE"]}
    text = {"text.cue": src["TEXT"]}
    cursors = {"first.cue": first, "step.cue": step}
    if action == "export":
        for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
            invoke(name, ["export", "-e", "#Instruction" + name],
                   {"module-shape.cue": src["MODULE_SHAPE"]} | module | text | cursors)
    operands = orig | module | core | text | {"unary.cue": src["UNARY"]} | binary | group | runtime | cursors | {"context.cue": ctx}
    stage = "raw-full"
    if r.lane == "candidate":
        invoke(stage, [action], operands, refuse=ALIAS)
        operands = {("instruction-verifier-meet.cue" if n == "bridge.cue" else n): (meet if n == "bridge.cue" else data)
                    for n, data in operands.items()}
        stage = "staged-full"
    if conflict:
        invoke(stage, [action], operands, refuse=FIRST_CONFLICT, witness=STEP_CONFLICT)
        return
    assert action == "export"
    data = json.loads(invoke(stage, [action], operands))
    f, s = data["module"][1], data["module"][2]["body"][4]
    wrapper = data["cases"]["sum"]["args"][1]
    want_first, want_step, want_sum = expected
    assert (f, s) == ({"op": want_first}, {"op": want_step}), tag
    assert wrapper == {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": want_sum}}}, tag
    f["op"], s["op"], wrapper["value"]["value"]["field"] = "firstRule", "nextRule", "right"
    assert digest(encode(data)) == CANONICAL, tag


def replay(driver, lane, tool, home, src, meet, expected_tables, data):
    r = driver["Replay"](tool, home, {}, lane)
    encode = driver["encoded"]

    def place(label):
        return tuple(r.run(label, "import-" + name,
                           ["import", "-p", "bootstrap", "-l", "#InstructionModule" + name + ":", "--outfile", "-"],
                           ["data.json"], overrides={"data.json": value})
                     for name, value in zip(("First", "Step"), data[label], strict=True))

    live = src["FIRST"], src["STEP"]
    base = place("baseline")

    def run(label, operands, ctx, reverse, expected=None, **options):
        policy(r, encode, src, meet, expected_tables, label, *operands, ctx, reverse, expected, **options)

    for i, (first, step) in enumerate(CHOICES):
        key = f"cursor-{i}"
        selected = place(key)
        for reverse in (False, True):
            run(key + "-live", live, context(first, step), reverse, (first, step, "right"))
            run(key + "-selected", selected, src["SELECTOR"], reverse, (first, step, "right"))
    for key, selected_ctx, field in (("natural", src["SELECTOR"], "right"), ("left-twice", src["TWICE"], "left")):
        for reverse in (False, True):
            run(key + "-live", live, selected_ctx, reverse, (*CHOICES[0], field))
            run(key + "-selected", base, selected_ctx, reverse, (*CHOICES[0], field))
    for reverse in (False, True):
        run("reverse-live", live, src["REVERSE"], reverse, (*CHOICES[1], "right"))
        run("reverse-selected-export", base, src["REVERSE"], reverse, conflict=True)
        run("reverse-selected-eval", base, src["REVERSE"], reverse, action="eval", conflict=True)
    assert r.count == (422 if lane == "candidate" else 392), (lane, r.count)
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, probe, reviewed, candidate, native, api, out = (Path(v).resolve() for v in sys.argv[1:])
    tools = (reviewed, candidate, native, api)
    assert len(set(tools)) == len(tools) and all(p.is_file() for p in tools)
    assert digest(core.read_bytes()) == DRIVER and digest(tables.read_bytes()) == TABLES
    test = (root / "spec-export/tests/instruction_module_controls.rs").read_bytes()
    assert digest(test) == TEST
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 21 and digest(src["BRIDGE"]) == BRIDGE
    assert digest(b"".join(context(*pair) + b"\0" for pair in CHOICES)) == CONTEXTS
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert digest(meet) == MEET
    driver = runpy.run_path(str(core))
    expected_tables = runpy.run_path(str(tables))["expected"]()
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        rows, data = materialize(driver, native, api, home / "native", src)
        rows += replay(driver, "reviewed", reviewed, home / "reviewed", src, meet, expected_tables, data)
        rows += replay(driver, "candidate", candidate, home / "candidate", src, meet, expected_tables, data)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Module cursor selection: 392 reviewed, 422 candidate, ten native CLI and ten API calls")


if __name__ == "__main__":
    main()
