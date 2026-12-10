"""Replay native Right Operand source effects and the original Go consumers."""

import hashlib
import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

TEST = "56dc766d3409f36931f94b5dc680cd17d91d6f310f02800e0800abc073275778"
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
HELPER = "#InstructionRightOperand"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def once(data, old, new):
    assert data.count(old) == 1, old
    return data.replace(old, new, 1)


def variants(src, wrap):
    changed_op = wrap("right")
    changed_op["op"] = "group"
    return (
        ("ordinary", src["RIGHT"], src["OWNER"], "right", wrap("right")),
        ("left-priority", once(src["RIGHT"], b'*"right" | "left"', b'"right" | *"left"'),
         src["OWNER"], "left", wrap("left")),
        ("outer-group", src["RIGHT"], once(src["OWNER"], b'op: "try"', b'op: "group"'), "right", changed_op),
    )


def native_profiles(driver, native, api, home, src, wrap, cases):
    home.mkdir()
    cli = driver["Replay"](native, home / "cli", {}, "native")
    library = driver["Replay"](api, home / "api", {}, "native-api")
    failures = []
    selected = {}

    def pair(tag, phase, owner, root, reverse=False, *, refuse=None, typed=None):
        inputs = {"unprivileged-a.cue": owner, "unrelated-b.cue": root}
        argv = list(inputs)
        assert sum(len(s) for s in inputs.values()) <= 65536
        # The original API always receives owner then companion; only the CLI reverses.
        out = library.run(tag, phase, [phase if typed else "export"], argv, overrides=inputs)
        if reverse:
            argv.reverse()
        if refuse is None:
            assert typed is None and out == cli.run(tag, phase, [], argv, overrides=inputs)
            return out
        assert out == typed
        cwd = cli.home
        for name in argv:
            (cwd / name).write_bytes(inputs[name])
        p = subprocess.run([native, *(cwd / n for n in argv)], cwd=cwd, env={"HOME": str(cwd), "PATH": "/unusable"},
                           input=b"", capture_output=True, timeout=15, check=False)
        assert p.returncode == 2 and not p.stdout and p.stderr == (refuse + "\n").encode(), (tag, p)
        failures.append({"lane": "native", "case": tag, "phase": phase, "argv": argv,
                         "inputSha256": [sha(inputs[n]) for n in argv], "status": 2,
                         "stdoutSha256": sha(p.stdout), "stderrSha256": sha(p.stderr), "heading": refuse})

    def right_data(tag, raw, field):
        data = pair(tag, "Right", raw, src["RIGHT_ROOT"])
        assert json.loads(data) == {"field": field} and (field != "right" or len(data) == 23)
        return data

    def materialize(tag, right, operand, field, want, reverse):
        data = right_data(tag, right, field)
        adapter = src["ROOT"] + b"\n#InstructionRightField: " + data
        result = pair(tag, "RightOperand", operand, adapter, reverse)
        assert json.loads(result) == want
        return result

    def rename(text):
        return text.replace(b"#InstructionRightOperand", b"#UnprivilegedOperand").replace(b"#InstructionRightField", b"#IndependentInput")

    for reverse in (False, True):
        order = "reverse" if reverse else "forward"
        for n in (1, 2):
            out = materialize(f"repeat-{n}-{order}", src["RIGHT"], src["OWNER"], "right", wrap("right"), reverse)
            assert len(out) == 120
        tag = "renamed-" + order
        data = right_data(tag, src["RIGHT"], "right")
        owner = rename(src["OWNER"])
        missing = b"package bootstrap\n#UnprivilegedOperand\n"
        pair(tag, "missing-dependency", owner, missing, reverse,
             refuse="unknown reference: #IndependentInput", typed=b'Error::Unknown("#IndependentInput")\n')
        placed = rename(src["ROOT"] + b"\n#InstructionRightField: " + data)
        assert json.loads(pair(tag, "recovery", owner, placed, reverse)) == wrap("right")
        # The separate library guard uses this fixed orientation in both iterations.
        pair(tag, "marked-profile", src["RIGHT"] + b"\n#InstructionRightOperand\n", src["OWNER"],
             refuse="unsupported: scalar projection document profile",
             typed=b'Error::Unsupported("scalar projection document profile")\n')
        for label, right, operand, field, want in cases:
            selected[label, reverse] = materialize(label + "-" + order, right, operand, field, want, reverse)
    assert (cli.count, len(failures), library.count) == (24, 4, 28)
    assert all(selected[label, False] == selected[label, True] for label, *_ in cases)
    return cli.rows + failures + library.rows, selected


def replay(driver, lane, cue, home, src, meet, expected_tables, cases, selected, sites, wrap):
    r = driver["Replay"](cue, home, {}, lane)
    encode = driver["encoded"]
    raw = r.run("setup", "Binary-raw", ["export"], ["package.cue", "binary.cue"],
                overrides={"package.cue": src["PACKAGE"], "binary.cue": src["BINARY"]})
    assert json.loads(raw) == expected_tables
    placed = r.run("setup", "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                   ["data.json"], overrides={"data.json": encode(json.loads(raw))})
    binary = {"binary-placed.cue": placed}
    orig = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    core = {"core.cue": src["CORE"]}
    module = {f"{k.lower()}.cue": src[k] for k in ("MODULE", "TEXT", "FIRST", "STEP")}
    runtime = {"runtime.cue": src["RUNTIME"]}
    for reverse in (False, True):
        suffix = "-reverse" if reverse else "-forward"

        def invoke(label, phase, flags, inputs, **checks):
            argv = list(inputs)
            if reverse:
                argv.reverse()
            return r.run(label + suffix, phase, flags, argv, overrides=inputs, **checks)

        for n in (1, 2):
            roots = {"right.cue": src["RIGHT"], "owner.cue": src["OWNER"], "root.cue": src["ROOT"]}
            assert json.loads(invoke(f"repeat-{n}", "standalone", ["export"], roots)) == wrap("right")

        def full(label, right, operand, field, want):
            rf = {"right.cue": right}
            ro = rf | {"operand.cue": operand}
            group = ro | {"group.cue": src["GROUP"]}

            def gate(name, inputs):
                return invoke(label, name, ["export", "-e", "#Instruction" + name], inputs)

            assert json.loads(gate("RightField", orig | rf)) == {"field": field}
            assert json.loads(gate("RightOperand", orig | ro)) == want
            gate("OperandCases", orig | group)
            invoke(label, "Core", ["export"], {"shape.cue": src["SHAPE"]} | core)
            assert json.loads(gate("BinaryTables", orig | binary)) == expected_tables
            gate("BinaryRuntime", orig | group | binary | runtime)
            for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
                gate(name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
            inputs = orig | core | binary | {"unary.cue": src["UNARY"], **{k: module[k] for k in ("text.cue", "first.cue", "step.cue")}}
            inputs |= ro | {"module.cue": src["MODULE"], "group.cue": src["GROUP"]} | runtime | {"context.cue": src["SELECTOR"]}
            phase = "raw-full"
            if lane == "candidate":
                invoke(label, phase, ["export"], inputs, refuse=ALIAS)
                inputs = {(STAGED if n == "bridge.cue" else n): (meet if n == "bridge.cue" else data) for n, data in inputs.items()}
                phase = "staged-full"
            tree = json.loads(invoke(label, phase, ["export"], inputs))
            complete = encode(tree)
            for path in sites:
                obj = tree
                for part in path:
                    obj = obj[int(part) if isinstance(obj, list) else part]
                assert obj == want, (lane, label, path)
                obj["op"], obj["value"]["value"]["field"] = "try", "right"
            assert sha(encode(tree)) == CANONICAL, (lane, label, suffix)
            return complete

        for label, right, operand, field, want in cases:
            data = r.run(label + suffix, "R-import", ["import", "-p", "bootstrap", "-l", HELPER + ":", "--outfile", "-"],
                         ["data.json"], overrides={"data.json": selected[label, reverse]})
            assert full(label + "-live", right, operand, field, want) == full(label + "-placed", right, data, field, want)
    assert r.count == (156 if lane == "candidate" else 144), (lane, r.count)
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, owners, probe, reviewed, candidate, native, api, out = (Path(p).resolve() for p in sys.argv[1:])
    tools = (reviewed, candidate, native, api)
    assert len(set(tools)) == len(tools) and all(t.is_file() for t in tools)
    assert tuple(sha(p.read_bytes()) for p in (core, tables, owners)) == LOCKS
    test = (root / "spec-export/tests/instruction_right_operand.rs").read_bytes()
    assert sha(test) == TEST
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 21 and sha(src["BRIDGE"]) == BRIDGE
    inventory = test.decode().split("const SITES:", 1)[1].split("fn source", 1)[0]
    sites = tuple(tuple(p.split("/")[1:]) for p in re.findall(r'"(/cases/[^"\n]+)"', inventory))
    assert len(sites) == len(set(sites)) == 9
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert sha(meet) == MEET
    driver = runpy.run_path(str(core))
    expected_tables = runpy.run_path(str(tables))["expected"]()
    wrap = runpy.run_path(str(owners))["wrapper"]
    cases = variants(src, wrap)
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        rows, selected = native_profiles(driver, native, api, home / "native", src, wrap, cases)
        rows += replay(driver, "reviewed", reviewed, home / "reviewed", src, meet, expected_tables, cases, selected, sites, wrap)
        rows += replay(driver, "candidate", candidate, home / "candidate", src, meet, expected_tables, cases, selected, sites, wrap)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Native R source effects: 144 reviewed and 156 candidate Go calls, plus 28 CLI and 28 API calls")


if __name__ == "__main__":
    main()
