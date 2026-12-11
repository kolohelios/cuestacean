"""Replay Module source effects with fresh coherent native cohorts."""

import copy
import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

TEST = "dbde9c3763f0ce1c4dc3e72088ae9334e5fad8856e8f22cbfa9a76a280429177"
LOCKS = (
    "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e",
    "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161",
    "0f94121944f6b971212f07e61002a410ea233f105bfc3bea0a38c26ca2cc393e",
)
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
STAGED = "instruction-verifier-meet.cue"
NAMES = ("TEXT", "FIRST", "STEP", "OWNER")
HELPERS = ("ModuleText", "ModuleFirst", "ModuleStep", "Module")
FILES = ("text.cue", "first.cue", "step.cue", "module.cue")
CURSORS = (("firstRule", "nextRule"), ("lastRule", "previousRule"),
           ("lastRule", "nextRule"), ("firstRule", "previousRule"))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def replace(data, old, new):
    assert data.count(old) == 1, old
    return data.replace(old, new, 1)


def prefer(owner, old, new):
    a, b = ('"' + x + '"' for x in (old, new))
    return replace(replace(owner, ("*" + a).encode(), a.encode()), b.encode(), ("*" + b).encode())


def select_cursors(src, module, first, step):
    sources = {key: src[key] for key in NAMES}
    if first != "firstRule":
        sources["FIRST"] = prefer(src["FIRST"], "firstRule", "lastRule")
    if step != "nextRule":
        sources["STEP"] = prefer(src["STEP"], "nextRule", "previousRule")
    want = copy.deepcopy(module)
    want[1]["op"], want[2]["body"][4]["op"] = first, step
    return sources, want


def effects(src, baseline):
    baseline_sources = {key: src[key] for key in NAMES}
    yield "unchanged", baseline_sources, baseline
    for label, source, old, new, slot, expected in (
        ("header", "TEXT", 'use serde_json::Value;', 'use serde_json::Value; // module header', 0, None),
        ("footer", "TEXT", 'kind => Err', '_kind => Err', 3, None),
        ("arrow", "OWNER", 'value: " => "', 'value: "  => "', 1, "  => "),
        ("comma", "OWNER", 'value: ",\\n"', 'value: ", \\n"', 3, ", \n"),
        ("body-order", "OWNER", '{op: "kind"}, {op: "text", value: " => "}, {op: "expression"}',
         '{op: "expression"}, {op: "text", value: " => "}, {op: "kind"}', None, None),
    ):
        sources = baseline_sources | {source: replace(src[source], old.encode(), new.encode())}
        want = copy.deepcopy(baseline)
        if source == "TEXT":
            assert want[slot]["value"].count(old) == 1
            want[slot]["value"] = want[slot]["value"].replace(old, new, 1)
        elif slot is None:
            want[2]["body"][0], want[2]["body"][2] = {"op": "expression"}, {"op": "kind"}
        else:
            want[2]["body"][slot]["value"] = expected
        yield label, sources, want
    for label, pair in (("first-priority", CURSORS[2]), ("step-priority", CURSORS[3])):
        sources, want = select_cursors(src, baseline, *pair)
        yield label, sources, want
    sources = baseline_sources | {
        "FIRST": replace(src["FIRST"], b'*"firstRule"', b'*"lastRule"'),
        "STEP": replace(src["STEP"], b'*"nextRule"', b'*"previousRule"'),
    }
    want = copy.deepcopy(baseline)
    want[1]["op"], want[2]["body"][4]["op"] = CURSORS[1]
    yield "both-preferred-literals", sources, want


def cursor_context(first, step):
    return (f'package bootstrap\n#InstructionLowering & {{module:[_,{{op:"{first}"}},'
            f'{{body:[_,_,_,_,{{op:"{step}"}}]}},_]}}\n').encode()


def native_chain(cli, api, label, src, sources, module, *, compare_module_orders):
    def pair(r, name, phase, owner, root, reverse=False):
        inputs = {"ordinary-owner.cue": owner, "unrelated-root.cue": root}
        assert sum(len(s) for s in inputs.values()) <= 65536
        args = list(inputs)
        if reverse:
            args.reverse()
        out = r.run(label + "-" + name, phase, [], args, overrides=inputs)
        assert len(out) <= 65536
        return out

    want = (
        {"header": module[0]["value"].removesuffix("\n"), "footer": module[3]["value"]},
        module[1], module[2]["body"][4],
    )
    values = []
    for key, expected in zip(NAMES[:3], want, strict=True):
        owner, root = sources[key], src[key + "_ROOT"]
        data = pair(api, key, "forward", owner, root)
        assert json.loads(data) == expected, (label, key)
        assert pair(cli, key, "forward", owner, root) == data
        assert pair(cli, key, "reverse", owner, root, True) == data
        values.append(data)
    adapter = src["ROOT"] + b"".join(b"\n#Instruction" + helper.encode() + b": " + data
                                      for helper, data in zip(HELPERS[:3], values, strict=True))
    body = pair(api, "Module", "forward", sources["OWNER"], adapter)
    assert json.loads(body) == {"module": module}, label
    assert pair(cli, "Module", "forward", sources["OWNER"], adapter) == body
    if compare_module_orders:
        assert pair(cli, "Module", "reverse", sources["OWNER"], adapter, True) == body, label
    return tuple([*values, body])


def policy(r, cli, api, case, src, meet, tables, context, reverse, *, raw=None, cohort=None):
    assert (raw is None) != (cohort is None)
    order = "reverse" if reverse else "forward"
    label = f"{case}-{order}"

    def run(phase, flags, inputs, *, fixed=False, **checks):
        argv = list(inputs)
        if reverse and not fixed:
            argv.reverse()
        return r.run(label, phase, flags, argv, overrides=inputs, **checks)

    def placed(helper, data):
        return run(helper + "-import", ["import", "-p", "bootstrap", "-l", "#Instruction" + helper + ":", "--outfile", "-"],
                   {"whole-data.json": data}, fixed=True)

    def gate(helper, inputs):
        return run(helper, ["export", "-e", "#Instruction" + helper], inputs)

    bodies = ((raw[key] for key in NAMES) if raw is not None else
              (placed(helper, data) for helper, data in zip(HELPERS, cohort, strict=True)))
    providers = dict(zip(FILES, bodies, strict=True))
    for helper in HELPERS:
        gate(helper, {"module-shape.cue": src["SHAPE"]} | providers)
    binary_inputs = {"package.cue": src["PACKAGE"], "binary-raw.cue": src["BINARY"]}
    binary_tag = r.lane + "-" + label
    binary_data = api.run(binary_tag, "Binary", [], list(binary_inputs), overrides=binary_inputs)
    assert json.loads(binary_data) == tables
    assert cli.run(binary_tag, "Binary", [], list(binary_inputs), overrides=binary_inputs) == binary_data
    binary = {"binary.cue": placed("BinaryTables", binary_data)}
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    right = {"right.cue": src["RIGHT"]}
    operand = right | {"r.cue": src["R"]}
    group = operand | {"group.cue": src["GROUP"]}
    runtime = {"runtime.cue": src["RUNTIME"]}
    core = {"core.cue": src["CORE"]}
    for name, inputs in (("RightField", right), ("RightOperand", operand), ("OperandCases", group),
                         ("BinaryTables", binary), ("BinaryRuntime", group | binary | runtime)):
        gate(name, bridge | inputs)
    run("Core", ["export"], {"core-shape.cue": src["CORE_SHAPE"]} | core)
    files = bridge | core | group | runtime | binary | {"unary.cue": src["UNARY"]} | providers | {"context.cue": context}
    key = "raw-full"
    if r.lane == "candidate":
        run(key, ["export"], files, refuse=ALIAS)
        files = {(STAGED if name == "bridge.cue" else name): (meet if name == "bridge.cue" else data) for name, data in files.items()}
        key = "staged-full"
    return json.loads(run(key, ["export"], files))


def replay(driver, cli, api, lanes, src, meet, tables, module):
    encode = driver["encoded"]
    natural = src["POLICY"]
    original = {key: src[key] for key in NAMES}

    def take(r, case, ctx, reverse, **kwargs):
        return policy(r, cli, api, case, src, meet, tables, ctx, reverse, **kwargs)

    baseline = take(lanes[0], "baseline", natural, False, raw=original)
    assert baseline["module"] == module and sha(encode(baseline)) == CANONICAL
    assert take(lanes[1], "baseline", natural, False, raw=original) == baseline
    specs = list(effects(src, module))
    assert len(specs) == 9
    for label, sources, want in specs:
        assert (want == module) == (label == "unchanged"), label
        data = native_chain(cli, api, label, src, sources, want, compare_module_orders=True)
        predicted = baseline | {"module": want}
        for r in lanes:
            for reverse in (False, True):
                assert take(r, label + "-live", natural, reverse, raw=sources) == predicted, label
                assert take(r, label + "-placed", natural, reverse, cohort=data) == predicted, label
    canonical = native_chain(cli, api, "recovery", src, original, module, compare_module_orders=False)
    for i, pair in enumerate(CURSORS):
        label = f"cursor-{i}"
        sources, want = select_cursors(src, module, *pair)
        selected = native_chain(cli, api, label, src, sources, want, compare_module_orders=False)
        expected = baseline | {"module": want}
        for r in lanes:
            for reverse in (False, True):
                assert take(r, label + "-live", cursor_context(*pair), reverse, raw=original) == expected
                assert take(r, label + "-placed", natural, reverse, cohort=selected) == expected
    twice = copy.deepcopy(baseline)
    twice["cases"]["sum"]["args"][1]["value"]["value"]["field"] = "left"
    _, rev_module = select_cursors(src, module, *CURSORS[1])
    for r in lanes:
        for reverse in (False, True):
            assert take(r, "left-twice", src["TWICE"], reverse, raw=original) == twice
            assert take(r, "reverse-cursors", src["REVERSE"], reverse, raw=original) == baseline | {"module": rev_module}
            assert take(r, "canonical-recovery", natural, reverse, cohort=canonical) == baseline
        assert r.count == (879 if r.lane == "candidate" else 820), (r.lane, r.count)
    assert (cli.count, api.count) == (225, 174)


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, backfill, probe, reviewed, candidate, native, api, out = (Path(p).resolve() for p in sys.argv[1:])
    tools = (reviewed, candidate, native, api)
    assert len(set(tools)) == len(tools) and all(p.is_file() for p in tools)
    assert tuple(sha(p.read_bytes()) for p in (core, tables, backfill)) == LOCKS
    test = (root / "spec-export/tests/instruction_module.rs").read_bytes()
    assert sha(test) == TEST
    src = {key: (root / path).read_bytes() for key, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 23 and sha(src["BRIDGE"]) == BRIDGE
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert sha(meet) == MEET
    driver = runpy.run_path(str(core))
    expected_tables = runpy.run_path(str(tables))["expected"]()
    module = runpy.run_path(str(backfill))["expected"](test)
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        cli = driver["Replay"](native, home / "native", {}, "native")
        library = driver["Replay"](api, home / "api", {}, "native-api")
        lanes = tuple(driver["Replay"](tool, home / lane, {}, lane)
                      for lane, tool in (("reviewed", reviewed), ("candidate", candidate)))
        replay(driver, cli, library, lanes, src, meet, expected_tables, module)
        rows = cli.rows + library.rows + [row for r in lanes for row in r.rows]
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Module source effects: 820 reviewed, 879 candidate, 225 native CLI and 174 API calls")


if __name__ == "__main__":
    main()
