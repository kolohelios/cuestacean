"""Replay the exact Cargo Module Text import and inspection phases."""

import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

TEST = "497e0e4525efa04c6756ac5467b00718b94a19709872003865bc1a9d80edca8a"
CORE = "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e"
TABLES = "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161"
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
STAGED = "instruction-verifier-meet.cue"
HEADER_ERRORS = {
    "reviewed": "#InstructionModuleText.header: conflicting values 1 and string (mismatched types int and string):",
    "candidate": "#InstructionModuleText.header: conflicting values string and 1 (mismatched types string and int):",
}
FOOTER_ERRORS = {
    "reviewed": "#InstructionModuleText.footer: conflicting values false and string (mismatched types bool and string):",
    "candidate": "#InstructionModuleText.footer: conflicting values string and false (mismatched types string and bool):",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def text_contract(test):
    # Authored Rust string literals, not captured native or Go output.
    header, footer = re.search(r'const HEADER: &str = concat!\((.*?)\);\nconst FOOTER: &str = (".*?");', test.decode(), re.S).groups()
    pieces = re.findall(r'"(?:[^"\\]|\\.)*"', header)
    assert len(pieces) == 12
    return {"header": "".join(map(json.loads, pieces)), "footer": json.loads(footer)}


def inspect_module(out, label, contract):
    # Inspect the rendered public module, not a preceding helper definition.
    public = out.rsplit(b"\nmodule: [", 1)[1]
    assert re.findall(rb'\bop: +"(\w+)"', public) == [
        b"text", b"firstRule", b"whileRules", b"kind", b"text", b"expression", b"text", b"nextRule", b"text",
    ]
    abstract_header = re.findall(rb'^ +value: #InstructionModuleText\.header \+ """$', public, re.M)
    abstract_footer = re.findall(rb"^ +value: string$", public, re.M)
    assert len(abstract_header) == (label != "header-only")
    assert len(abstract_footer) == (label != "footer-only")
    literals = []
    for body, indent in re.findall(rb'^ +value: """\n(.*?)\n( +)"""$', public, re.M | re.S):
        lines = body.split(b"\n")
        assert all(not line or line.startswith(indent) for line in lines)
        literals.append(b"\n".join(line.removeprefix(indent) for line in lines).decode())
    expected = [",\n"]
    if label == "header-only":
        expected.insert(0, contract["header"] + "\n")
    if label == "footer-only":
        expected.append(contract["footer"])
    assert literals == expected, label


def replay(driver, lane, tool, home, src, meet, expected_tables, contract, native_data):
    r = driver["Replay"](tool, home, {}, lane)
    encode = driver["encoded"]

    def place(label, data):
        return r.run(label, "Text-import", ["import", "-p", "bootstrap", "-l", "#InstructionModuleText:", "--outfile", "-"],
                     ["input.json"], overrides={"input.json": data})

    placed = place("native", native_data)
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    core = {"core.cue": src["CORE"]}
    right = {"right.cue": src["RIGHT"]}
    operand = right | {"operand.cue": src["OPERAND"]}
    group = operand | {"group.cue": src["GROUP"]}
    runtime = {"runtime.cue": src["RUNTIME"]}
    module = {"module.cue": src["MODULE"]}
    cursors = {"first.cue": src["FIRST"], "step.cue": src["STEP"]}

    def policy(label, provider, ctx, reverse, action, refusal=None):
        tag = label + ("-reverse" if reverse else "-forward")

        def invoke(phase, flags, inputs, *, fixed=False, **checks):
            argv = list(inputs)
            if reverse and not fixed:
                argv.reverse()
            return r.run(tag, phase, flags, argv, overrides=inputs, **checks)

        def gate(name, inputs, **checks):
            return invoke(name, ["export", "-e", "#Instruction" + name], inputs, **checks)

        invoke("Core", ["export"], {"core-shape.cue": src["CORE_SHAPE"]} | core)
        raw = invoke("Binary-raw", ["export"], {"binary-package.cue": src["PACKAGE"], "binary-raw.cue": src["BINARY"]})
        assert json.loads(raw) == expected_tables
        imported = invoke("Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                          {"binary.json": raw}, fixed=True)
        binary = {"binary-placed.cue": imported}
        for name, inputs in (("BinaryTables", binary), ("RightField", right), ("RightOperand", operand),
                             ("OperandCases", group), ("BinaryRuntime", group | binary | runtime)):
            gate(name, bridge | inputs)
        text = {} if provider is None else {"provider.cue": provider}
        if action == "export":
            module_inputs = {"module-shape.cue": src["MODULE_SHAPE"]} | module | cursors | text
            gate("ModuleText", module_inputs, refuse=refusal)
            if refusal is not None:
                return None
            for name in ("ModuleFirst", "ModuleStep", "Module"):
                gate(name, module_inputs)
        inputs = bridge | module | core | {"unary.cue": src["UNARY"], "policy.cue": src["POLICY"]}
        inputs |= cursors | group | runtime | binary | text
        if ctx != "natural":
            inputs["context.cue"] = src["TWICE" if ctx == "left-twice" else "REVERSE"]
        stage = "raw-full"
        if lane == "candidate":
            invoke(stage, [action], inputs, refuse=ALIAS)
            inputs = {(STAGED if n == "bridge.cue" else n): (meet if n == "bridge.cue" else data) for n, data in inputs.items()}
            stage = "staged-full"
        return invoke(stage, [action], inputs)

    for ctx in ("natural", "left-twice", "reverse-cursors"):
        forward = None
        for reverse in (False, True):
            raw = policy(ctx + "-live", src["OWNER"], ctx, reverse, "export")
            imported = policy(ctx + "-placed", placed, ctx, reverse, "export")
            assert raw == imported, (lane, ctx, reverse)
            if reverse:
                assert imported == forward, (lane, ctx)
            else:
                forward = imported
            value = json.loads(imported)
            mod = value["module"]
            target = value["cases"]["sum"]["args"][1]
            field = "left" if ctx == "left-twice" else "right"
            assert mod[0] == {"op": "text", "value": contract["header"] + "\n"}
            assert mod[3] == {"op": "text", "value": contract["footer"]}
            early, next_ = ("lastRule", "previousRule") if ctx == "reverse-cursors" else ("firstRule", "nextRule")
            assert (mod[1], mod[2]["body"][4]) == ({"op": early}, {"op": next_})
            assert target == {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": field}}}
            mod[1]["op"], mod[2]["body"][4]["op"], target["value"]["value"]["field"] = "firstRule", "nextRule", "right"
            assert sha(encode(value)) == CANONICAL

    for label, data in (("absent", None), ("empty", {}), ("header-only", {"header": contract["header"]}), ("footer-only", {"footer": contract["footer"]})):
        provider = None if data is None else place(label, encode(data))
        missing = "header" if label == "footer-only" else "footer"
        refusal = f"#InstructionModuleText.{missing}: incomplete value string:"
        for reverse in (False, True):
            out = policy(label + "-eval", provider, "natural", reverse, "eval")
            inspect_module(out, label, contract)
            policy(label + "-export", provider, "natural", reverse, "export", refusal)

    for label, data, refusal in (
        ("integer-header", contract | {"header": 1}, HEADER_ERRORS[lane]),
        ("boolean-footer", contract | {"footer": False}, FOOTER_ERRORS[lane]),
        ("extra-text", contract | {"extra": "forbidden"}, "#InstructionModuleText.extra: field not allowed:"),
    ):
        provider = place(label, encode(data))
        for reverse in (False, True):
            policy(label, provider, "natural", reverse, "export", refusal)
    assert r.count == (381 if lane == "candidate" else 361), (lane, r.count)
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, probe, reviewed, candidate, native, api, out = (Path(p).resolve() for p in sys.argv[1:])
    tools = (reviewed, candidate, native, api)
    assert len(set(tools)) == len(tools) and all(p.is_file() for p in tools)
    assert sha(core.read_bytes()) == CORE and sha(tables.read_bytes()) == TABLES
    test = (root / "spec-export/tests/instruction_module_text.rs").read_bytes()
    assert sha(test) == TEST
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 20 and sha(src["BRIDGE"]) == BRIDGE
    contract = text_contract(test)
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert sha(meet) == MEET
    driver = runpy.run_path(str(core))
    expected_tables = runpy.run_path(str(tables))["expected"]()
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        cli = driver["Replay"](native, home / "native", {}, "native")
        library = driver["Replay"](api, home / "api", {}, "native-api")
        inputs = {"renamed-owner.cue": src["OWNER"], "different-selector.cue": src["SELECTOR"]}
        assert sum(map(len, inputs.values())) <= 65536
        data = library.run("setup", "Text", [], list(inputs), overrides=inputs)
        assert len(data) <= 65536 and json.loads(data) == contract
        assert cli.run("setup", "Text", [], list(inputs), overrides=inputs) == data
        rows = replay(driver, "reviewed", reviewed, home / "reviewed", src, meet, expected_tables, contract, data)
        rows += replay(driver, "candidate", candidate, home / "candidate", src, meet, expected_tables, contract, data)
        assert cli.run("recovery", "Text", [], list(inputs), overrides=inputs) == data
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": cli.rows + library.rows + rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Module Text: 361 reviewed, 381 candidate, two native CLI and one API call")


if __name__ == "__main__":
    main()
