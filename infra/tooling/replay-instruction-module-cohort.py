"""Replay the complete Module cohort and its live and placed Cargo consumers."""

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
RESTORED = "4ee28528b98d8a47d9c39566f18457d4b3ef77b22428a180df84764071db6582"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
STAGED = "instruction-verifier-meet.cue"
HELPERS = ("ModuleText", "ModuleFirst", "ModuleStep", "Module")
BASENAMES = ("text.cue", "first.cue", "step.cue", "module.cue")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def replace_once(data, before, after):
    assert data.count(before) == 1
    return data.replace(before, after, 1)


def restored_bridge(src):
    prefix = b"package bootstrap\n\n#InstructionModule: {\n"
    owner = src["OWNER"]
    assert owner.startswith(prefix) and owner.endswith(b"}\n")
    bridge = replace_once(src["BRIDGE"], b"#InstructionModule: close({module: _})\n\n", b"")
    bridge = replace_once(bridge, b"\tmodule: #InstructionModule.module\n", owner[len(prefix):-2])
    assert bridge.count(b'#InstructionModuleText.header + "\\n"') == bridge.count(b"\tmodule: [{") == 1
    assert b"#InstructionModule.module" not in bridge and sha(bridge) == RESTORED
    return bridge


def rename(data):
    for old, new in ((b"ModuleText", b"Text"), (b"ModuleFirst", b"First"),
                     (b"ModuleStep", b"Step"), (b"Module", b"Module")):
        data = data.replace(b"#Instruction" + old, b"#Other" + new)
    return data


def native_cohort(cli, api, src, expected_module):
    def pair(r, case, phase, owner, root, reverse=False):
        files = {"ordinary-owner.cue": owner, "unrelated-root.cue": root}
        assert sum(map(len, files.values())) <= 65536
        argv = list(files)
        if reverse:
            argv.reverse()
        out = r.run(case, phase, [], argv, overrides=files)
        assert len(out) <= 65536
        return out

    expectation = (
        {"header": expected_module[0]["value"].removesuffix("\n"), "footer": expected_module[3]["value"]},
        {"op": "firstRule"}, {"op": "nextRule"},
    )
    data = []
    for name, want in zip(("TEXT", "FIRST", "STEP"), expectation, strict=True):
        tag = "upstream-" + name.lower()
        operands = src[name], src[name + "_ROOT"]
        body = pair(api, tag, "forward", *operands)
        assert json.loads(body) == want
        assert pair(cli, tag, "forward", *operands) == body
        assert pair(cli, tag, "reverse", *operands, reverse=True) == body
        data.append(body)
    adapter = src["ROOT"] + b"".join(b"\n#Instruction" + helper.encode() + b": " + body
                                      for helper, body in zip(HELPERS[:3], data, strict=True))
    module_data = pair(api, "cohort", "Module", src["OWNER"], adapter)
    assert len(module_data) == 1396 and json.loads(module_data) == {"module": expected_module}
    assert pair(cli, "cohort", "Module", src["OWNER"], adapter) == module_data
    renamed = rename(src["OWNER"]), rename(adapter)
    for reverse in (False, True):
        order = "reverse" if reverse else "forward"
        for rep in (1, 2):
            tag = f"repeat-{rep}-{order}"
            assert pair(api, tag, "Module", src["OWNER"], adapter, reverse) == module_data
            assert pair(cli, tag, "Module", src["OWNER"], adapter, reverse) == module_data
        assert json.loads(pair(cli, "renamed-" + order, "Module", *renamed, reverse=reverse)) == {"module": expected_module}
    assert (cli.count, api.count) == (13, 8)
    return (*data, module_data), adapter, renamed


def replay(driver, lane, cue, home, cli, api, src, meet, tables, module, cohort, adapter, renamed):
    r = driver["Replay"](cue, home, {}, lane)
    encode = driver["encoded"]
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    right = {"right.cue": src["RIGHT"]}
    operand = right | {"r.cue": src["R"]}
    group = operand | {"group.cue": src["GROUP"]}
    runtime = {"runtime.cue": src["RUNTIME"]}
    core = {"core.cue": src["CORE"]}
    for reverse in (False, True):
        order = "reverse" if reverse else "forward"

        def invoke(case, phase, flags, inputs, *, fixed_order=False, **checks):
            argv = list(inputs)
            if reverse and not fixed_order:
                argv.reverse()
            return r.run(case + "-" + order, phase, flags, argv, overrides=inputs, **checks)

        def place(case, helper, data):
            return invoke(case, helper + "-import", ["import", "-p", "bootstrap", "-l", "#Instruction" + helper + ":", "--outfile", "-"],
                          {"whole-data.json": data}, fixed_order=True)

        for rep in (1, 2):
            out = invoke(f"repeat-{rep}", "Module", ["export"], {"ordinary-owner.cue": src["OWNER"], "unrelated-root.cue": adapter})
            assert json.loads(out) == {"module": module}
        renamed_out = invoke("renamed", "Module", ["export"], {"arbitrary.cue": renamed[0], "different.cue": renamed[1]})
        assert json.loads(renamed_out) == {"module": module}

        def compose(case, providers):
            def gate(helper, inputs):
                return invoke(case, helper, ["export", "-e", "#Instruction" + helper], inputs)

            for helper in HELPERS:
                gate(helper, {"module-shape.cue": src["SHAPE"]} | providers)
            native_inputs = {"package.cue": src["PACKAGE"], "binary-raw.cue": src["BINARY"]}
            tag = f"{lane}-{case}-{order}"
            data = api.run(tag, "Binary", [], list(native_inputs), overrides=native_inputs)
            assert json.loads(data) == tables
            assert cli.run(tag, "Binary", [], list(native_inputs), overrides=native_inputs) == data
            binary = {"binary.cue": place(case, "BinaryTables", data)}
            for helper, inputs in (("RightField", right), ("RightOperand", operand), ("OperandCases", group),
                                   ("BinaryTables", binary), ("BinaryRuntime", group | binary | runtime)):
                gate(helper, bridge | inputs)
            invoke(case, "Core", ["export"], {"core-shape.cue": src["CORE_SHAPE"]} | core)
            inputs = bridge | core | group | runtime | binary | {"unary.cue": src["UNARY"]} | providers | {"context.cue": src["POLICY"]}
            phase = "raw-full"
            if lane == "candidate":
                invoke(case, phase, ["export"], inputs, refuse=ALIAS)
                inputs = {(STAGED if n == "bridge.cue" else n): (meet if n == "bridge.cue" else data) for n, data in inputs.items()}
                phase = "staged-full"
            body = json.loads(invoke(case, phase, ["export"], inputs))
            assert body["module"] == module and sha(encode(body)) == CANONICAL
            return body

        live = compose("live", dict(zip(BASENAMES, (src[k] for k in ("TEXT", "FIRST", "STEP", "OWNER")), strict=True)))
        imports = (place("placed", helper, data) for helper, data in zip(HELPERS, cohort, strict=True))
        placed = compose("placed", dict(zip(BASENAMES, imports, strict=True)))
        assert live == placed
    assert r.count == (66 if lane == "candidate" else 62), (lane, r.count)
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, backfill, projection, reviewed, candidate, native, api, out = (Path(p).resolve() for p in sys.argv[1:])
    tools = (reviewed, candidate, native, api)
    assert len(set(tools)) == len(tools) and all(p.is_file() for p in tools)
    assert tuple(sha(p.read_bytes()) for p in (core, tables, backfill)) == LOCKS
    test = (root / "spec-export/tests/instruction_module.rs").read_bytes()
    assert sha(test) == TEST
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 23 and sha(src["BRIDGE"]) == BRIDGE
    original = restored_bridge(src)
    meet = runpy.run_path(str(projection))["closed_cases"](src["BRIDGE"])
    assert sha(meet) == MEET
    driver = runpy.run_path(str(core))
    expected_tables = runpy.run_path(str(tables))["expected"]()
    module = runpy.run_path(str(backfill))["expected"](test)
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        cli = driver["Replay"](native, home / "native", {}, "native")
        library = driver["Replay"](api, home / "api", {}, "native-api")
        cohort, adapter, renamed = native_cohort(cli, library, src, module)
        rows = replay(driver, "reviewed", reviewed, home / "reviewed", cli, library, src, meet, expected_tables, module, cohort, adapter, renamed)
        rows += replay(driver, "candidate", candidate, home / "candidate", cli, library, src, meet, expected_tables, module, cohort, adapter, renamed)
        assert (cli.count, library.count) == (21, 16)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": cli.rows + library.rows + rows, "restoredBridgeSha256": sha(original)}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Module cohort: 62 reviewed, 66 candidate, 21 native CLI and 16 API calls")


if __name__ == "__main__":
    main()
