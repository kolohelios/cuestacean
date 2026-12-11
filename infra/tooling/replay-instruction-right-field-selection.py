"""Replay the exact Right Field Cargo route, not the Nix consumer recipe."""

import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

TEST = "5fc419c2a6d4bd646202c95151f1863f71b94d4887932fea90b1a935ce061808"
CORE = "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e"
TABLES = "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161"
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
CLOSED = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
LEAF = 'cases.sum.args.1.value.value.field: conflicting values "right" and "left":'
STAGED = "instruction-verifier-meet.cue"
LOCAL = "75fb37e7c615f9d19fc5d766b7919dbed833a4e436b2afc1dcf767170413ae20"
TWICE = "82c4cb970148a503721d50ed8033b06b1d9828f32a78aa07133b6e1a74c463f4"
EMPTY = "#InstructionLowering.cases.binaryRuntime: 9 errors in empty disjunction:"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source(old, before, after):
    assert old.count(before) == 1, before
    return old.replace(before, after, 1)


def local_sum(meet):
    # Keep all three live values and both intact argument records.
    ref = b"#InstructionOperandCases.cases.sum"
    prior = b"\t\tsum: " + ref + b"\n"
    call = (b"\t\tsum: close({\n\t\t\top: " + ref + b".op\n\t\t\tpath: " + ref + b".path\n"
            b"\t\t\targs: [" + ref + b".args[0], " + ref + b".args[1]]\n\t\t})\n")
    result = source(meet, prior, call)
    assert sha(result) == LOCAL
    return result


def variant(field):
    return f'package bootstrap\n#InstructionRightField: {{field: "{field}"}}\n'.encode()


def materialize(driver, tool, api, home, src, owners):
    home.mkdir()
    cli = driver["Replay"](tool, home / "cli", {}, "native")
    library = driver["Replay"](api, home / "api", {}, "native-api")

    def run(label, owner, field, reverse=False):
        files = {"arbitrary-owner.cue": owner, "other-root.cue": src["ROOT"]}
        paths = list(files)
        if reverse:
            paths.reverse()
        assert sum(map(len, files.values())) <= 65536
        data = library.run(label, "RightField", [], paths, overrides=files)
        assert len(data) <= 65536 and json.loads(data) == {"field": field}
        assert cli.run(label, "RightField", [], paths, overrides=files) == data
        return data

    data = {"right": run("canonical", src["OWNER"], "right")}
    for field, owner in owners.items():
        a = run(f"{field}-forward", owner, field)
        b = run(f"{field}-reverse", owner, field, True)
        assert a == b
        data[field, False], data[field, True] = a, b
    assert (cli.count, library.count) == (5, 5)
    return cli.rows + library.rows, data


def verify(tree, sites, field, forced, encode, label):
    for i, path in enumerate(sites):
        node = tree
        for part in path:
            node = node[int(part) if isinstance(node, list) else part]
        expected = "left" if forced and i == 1 else field
        assert node == {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": expected}}}, (label, path)
        node["value"]["value"]["field"] = "right"
    assert sha(encode(tree)) == CANONICAL, label


def replay(driver, lane, cue, home, src, meet, sites, expected_tables, owners, data):
    r = driver["Replay"](cue, home, {}, lane)
    encode = driver["encoded"]

    def place(case, phase, label, value):
        return r.run(case, phase, ["import", "-p", "bootstrap", "-l", label + ":", "--outfile", "-"],
                     ["data.json"], overrides={"data.json": value})

    selected = place("setup", "RightField-import", "#InstructionRightField", data["right"])
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    core = {"core.cue": src["CORE"]}
    module = {f"{key.lower()}.cue": src[key] for key in ("MODULE", "TEXT", "FIRST", "STEP")}
    for reverse in (False, True):
        order = "reverse" if reverse else "forward"
        placed = {field: place(f"{field}-{order}", "RightField-import", "#InstructionRightField", data[field, reverse])
                  for field in owners}
        cases = [
            ("selected-natural", selected, "SELECTOR", "right"),
            ("live-natural", src["OWNER"], "SELECTOR", "right"),
            ("live-forced", src["OWNER"], "TWICE", "right"),
            ("selected-forced", selected, "TWICE", "right"),
        ]
        for field, owner in owners.items():
            cases += [(field + "-selected", placed[field], "SELECTOR", field),
                      (field + "-live", owner, "SELECTOR", field)]
        cases += [("empty", variant(""), "SELECTOR", ""), ("long", variant("x" * 129), "SELECTOR", "x" * 129)]
        for case, provider, context, field in cases:
            tag = f"{case}-{order}"

            def invoke(phase, flags, inputs, **checks):
                argv = list(inputs)
                if reverse:
                    argv.reverse()
                return r.run(tag, phase, flags, argv, overrides=inputs, **checks)

            def gate(name, inputs):
                return invoke(name, ["export", "-e", "#Instruction" + name], inputs)

            right = {"right.cue": provider}
            operand = right | {"operand.cue": src["OPERAND"]}
            group = operand | {"group.cue": src["GROUP"]}
            runtime = {"runtime.cue": src["RUNTIME"]}
            if case in ("empty", "long"):
                isolated = invoke("isolated-RightField", ["export", "-e", "#InstructionRightField"], bridge | right)
                assert json.loads(isolated) == {"field": field}
            assert json.loads(gate("RightField", bridge | right)) == {"field": field}
            gate("RightOperand", bridge | operand)
            gate("OperandCases", bridge | group)
            invoke("Core", ["export"], {"core-shape.cue": src["CORE_SHAPE"]} | core)
            # Cargo imports the actual Go stdout, no compaction or reserialization.
            raw = invoke("Binary-raw", ["export"], {"package.cue": src["PACKAGE"], "binary.cue": src["BINARY"]})
            assert json.loads(raw) == expected_tables
            binary = {"binary-placed.cue": place(tag, "Binary-import", "#InstructionBinaryTables", raw)}
            assert json.loads(gate("BinaryTables", bridge | binary)) == expected_tables
            gate("BinaryRuntime", bridge | group | binary | runtime)
            for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
                gate(name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
            inputs = bridge | core | binary | {"unary.cue": src["UNARY"], **{k: module[k] for k in ("text.cue", "first.cue", "step.cue")}}
            inputs |= right | {"module.cue": src["MODULE"], "operand.cue": src["OPERAND"], "group.cue": src["GROUP"]}
            inputs |= runtime | {"context.cue": src[context]}
            phase = "raw-full"
            if lane == "candidate":
                invoke(phase, ["export"], inputs, refuse=ALIAS)
                inputs = {(STAGED if n == "bridge.cue" else n): (meet if n == "bridge.cue" else v) for n, v in inputs.items()}
                phase = "staged-full"
            if case == "empty":
                invoke(phase, ["export"], inputs, refuse=EMPTY)
                continue
            if case == "selected-forced":
                if lane == "reviewed":
                    invoke(phase, ["export"], inputs, refuse=LEAF)
                else:
                    # Two explicit diagnostic arms, not an export retry/fallback.
                    invoke(phase, ["export"], inputs, refuse="cases.sum.args: field not allowed:")
                    local = local_sum(meet)
                    witness = {("local-sum-meet.cue" if n == STAGED else n): (local if n == STAGED else v)
                               for n, v in inputs.items()}
                    invoke("local-sum-full", ["export"], witness, refuse=LEAF)
                continue
            out = invoke(phase, ["export"], inputs)
            verify(json.loads(out), sites, field, case == "live-forced", encode, (lane, tag))
    assert r.count == (291 if lane == "candidate" else 269), (lane, r.count)
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, probe, reviewed, candidate, native, api, out = (Path(v).resolve() for v in sys.argv[1:])
    tools = (reviewed, candidate, native, api)
    assert len(set(tools)) == len(tools) and all(p.is_file() for p in tools)
    assert sha(core.read_bytes()) == CORE and sha(tables.read_bytes()) == TABLES
    test = (root / "spec-export/tests/instruction_right_field.rs").read_bytes()
    assert sha(test) == TEST
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 20 and sha(src["BRIDGE"]) == BRIDGE and sha(src["TWICE"]) == TWICE
    inventory = test.decode().split("const SITES:", 1)[1].split("fn executable", 1)[0]
    leaves = re.findall(r'"(/cases/[^"\n]+)"', inventory)
    assert len(leaves) == len(set(leaves)) == 9 and all(p.endswith("/value/value/field") for p in leaves)
    assert leaves[1] == "/cases/sum/args/1/value/value/field"
    sites = tuple(tuple(p.split("/")[1:-3]) for p in leaves)
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert sha(meet) == CLOSED
    driver = runpy.run_path(str(core))
    expected_tables = runpy.run_path(str(tables))["expected"]()
    owners = {"left": source(src["OWNER"], b'*"right" | "left"', b'"right" | *"left"'),
              "value": source(src["OWNER"], b'*"right"', b'*"value"')}
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        rows, data = materialize(driver, native, api, home / "native", src, owners)
        rows += replay(driver, "reviewed", reviewed, home / "reviewed", src, meet, sites, expected_tables, owners, data)
        rows += replay(driver, "candidate", candidate, home / "candidate", src, meet, sites, expected_tables, owners, data)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Right Field selection replay: 269 reviewed, 291 candidate, five native CLI and five API calls")


if __name__ == "__main__":
    main()
