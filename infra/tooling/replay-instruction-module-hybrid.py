"""Replay the Module Cargo hybrid counterexample, malformed cohort, and shell."""

import copy
import hashlib
import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

TEST = "dbde9c3763f0ce1c4dc3e72088ae9334e5fad8856e8f22cbfa9a76a280429177"
CORE = "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e"
TABLES = "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161"
BACKFILL = "0f94121944f6b971212f07e61002a410ea233f105bfc3bea0a38c26ca2cc393e"
CORE_LOCKS = (CORE, TABLES, BACKFILL)
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
STAGED = "instruction-verifier-meet.cue"
HELPERS = ("ModuleText", "ModuleFirst", "ModuleStep", "Module")
NAMES = ("text.cue", "first.cue", "step.cue", "module.cue")
MISSING = ("footer", "op", "op", "module.0.op")
MALFORMED = "#InstructionModuleFirst.op: conflicting values false and string (mismatched types bool and string):"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def definition(helper, body):
    return b"package bootstrap\n#Instruction" + helper.encode() + b": " + body + b"\n"


def chain(cli, api, label, src, raw, want):
    data = []

    def check_tree(raw_data, expected):
        # Python value equality conflates false with 0; keep JSON types distinct.
        assert json.dumps(json.loads(raw_data), sort_keys=True) == json.dumps(expected, sort_keys=True), label

    def pair(r, case, owner, root, reverse=False):
        files = {"ordinary-owner.cue": owner, "unrelated-root.cue": root}
        assert sum(map(len, files.values())) <= 65536
        names = list(files)
        if reverse:
            names.reverse()
        out = r.run(label + "-" + case, "reverse" if reverse else "forward", [], names, overrides=files)
        assert len(out) <= 65536
        return out

    header, footer = want[0]["value"].removesuffix("\n"), want[3]["value"]
    expected = ({"header": header, "footer": footer}, want[1], want[2]["body"][4])
    for key, name, tree in zip(("TEXT", "FIRST", "STEP"), NAMES[:3], expected, strict=True):
        owner, root = raw[name], src[key + "_ROOT"]
        value = pair(api, key, owner, root)
        check_tree(value, tree)
        assert pair(cli, key, owner, root) == value
        assert pair(cli, key, owner, root, True) == value
        data.append(value)
    adapter = src["ROOT"] + b"".join(b"\n#Instruction" + key.encode() + b": " + value
                                      for key, value in zip(HELPERS[:3], data, strict=True))
    whole = pair(api, "Module", src["OWNER"], adapter)
    check_tree(whole, {"module": want})
    assert pair(cli, "Module", src["OWNER"], adapter) == whole
    return (*data, whole)


def binary_data(cli, api, tag, src, want):
    files = {"package.cue": src["PACKAGE"], "binary-raw.cue": src["BINARY"]}
    data = api.run(tag, "Binary", [], list(files), overrides=files)
    assert json.loads(data) == want
    assert cli.run(tag, "Binary", [], list(files), overrides=files) == data
    return data


def replay(driver, r, cli, api, src, meet, tables, variants, test, shell):
    encode = driver["encoded"]
    orig = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    right = {"right.cue": src["RIGHT"]}
    operand = right | {"r.cue": src["R"]}
    group = operand | {"group.cue": src["GROUP"]}
    runtime = {"runtime.cue": src["RUNTIME"]}
    core = {"core.cue": src["CORE"]}
    canonical, raw_changed, changed, malformed, baseline, changed_module = variants

    def place(label, helper, data):
        return r.run(label, helper + "-import", ["import", "-p", "bootstrap", "-l", "#Instruction" + helper + ":", "--outfile", "-"],
                     ["whole-data.json"], overrides={"whole-data.json": data})

    def import_cohort(label, bodies):
        return {name: place(label, helper, data) for name, helper, data in zip(NAMES, HELPERS, bodies, strict=True)}

    def gates(label, inputs, reverse=False, *, bad=False):
        for name in HELPERS:
            bad_first = bad and name == "ModuleFirst"
            files = {"module-shape.cue": src["SHAPE"]} | inputs
            argv = list(files)
            if reverse:
                argv.reverse()
            r.run(label, name, ["export", "-e", "#Instruction" + name], argv, overrides=files,
                  refuse=MALFORMED if bad_first else None)
            if bad_first:
                return
        assert not bad

    def compose(label, inputs, expected, reverse=False, *, bad=False):
        gates(label, inputs, reverse, bad=bad)
        if bad:
            return None

        def run(phase, flags, files, **checks):
            argv = list(files)
            if reverse:
                argv.reverse()
            return r.run(label, phase, flags, argv, overrides=files, **checks)

        bin_data = binary_data(cli, api, r.lane + "-" + label, src, tables)
        binary = {"binary.cue": place(label, "BinaryTables", bin_data)}
        for name, files in (("RightField", right), ("RightOperand", operand), ("OperandCases", group),
                            ("BinaryTables", binary), ("BinaryRuntime", group | binary | runtime)):
            run(name, ["export", "-e", "#Instruction" + name], orig | files)
        run("Core", ["export"], {"core-shape.cue": src["CORE_SHAPE"]} | core)
        raw = orig | core | group | runtime | binary | {"unary.cue": src["UNARY"]} | inputs | {"context.cue": src["POLICY"]}
        phase = "raw-full"
        files = raw
        if r.lane == "candidate":
            run(phase, ["export"], raw, refuse=ALIAS)
            files = {(STAGED if k == "bridge.cue" else k): (meet if k == "bridge.cue" else v) for k, v in raw.items()}
            phase = "staged-full"
        check_value(run(phase, ["export"], files), expected)
        return raw

    def check_value(out, want):
        value = json.loads(out)
        assert value["module"] == want
        value["module"] = baseline
        assert sha(encode(value)) == CANONICAL

    canonical_module = place("hybrid", "Module", canonical[3])
    hybrid = raw_changed | {"module.cue": canonical_module}
    gates("hybrid", hybrid)
    files = {"shape.cue": src["SHAPE"]} | hybrid
    result = r.run("hybrid", "selected-module", ["export", "-e", "#InstructionModule"], list(files), overrides=files)
    assert json.loads(result) == {"module": baseline}
    compose("fresh-live", raw_changed, changed_module)
    compose("fresh-placed", import_cohort("fresh-placed", changed), changed_module, True)
    compose("malformed", import_cohort("malformed", malformed), None, bad=True)

    shell_rows = shell_controls(r, test, shell, canonical, baseline, compose, import_cohort, check_value)
    assert r.count == (127 if r.lane == "candidate" else 120), (r.lane, r.count)
    return r.rows, shell_rows


def shell_controls(r, test, shell, canonical, baseline, compose, import_cohort, check_value):
    section = test.split(b"// Quad gate's real shell pipeline:", 1)[1]
    script = section.split(b'r#"', 1)[1].split(b'"#,', 1)[0]
    assert script.count(b"'{cue}'") == 2 and b"\n  : > full-export-started\n" in script
    assert "'" not in str(r.cue)
    script = script.replace(b"{{", b"{").replace(b"}}", b"}").replace(b"{cue}", str(r.cue).encode())
    (r.home / "consume.sh").write_bytes(script)
    marker = r.home / "full-export-started"
    rows = []
    for slot in (*range(4), None):
        label = "shell-recovery" if slot is None else "shell-" + HELPERS[slot]
        files = compose(label, import_cohort(label, canonical), baseline)
        assert all((r.home / name).read_bytes() == data for name, data in files.items())
        if slot is not None:
            empty = definition(HELPERS[slot], b"{}")
            (r.home / NAMES[slot]).write_bytes(empty)
            files[NAMES[slot]] = empty
        for mode in (("normal",) if slot is None else ("normal", "conditional", "disjunction")):
            assert not marker.exists()
            args = ["consume.sh", mode]
            p = subprocess.run([shell, *args], cwd=r.home, env={"HOME": str(r.home), "PATH": "/unusable"},
                               input=b"", capture_output=True, timeout=15, check=False)
            reached = slot is None
            want = int(r.lane == "candidate") if reached else (1 if mode == "normal" else 17)
            assert p.returncode == want and marker.exists() == reached, (r.lane, label, mode, p.returncode, p.stderr[:200])
            heading = None
            if want:
                heading = ALIAS if reached else f"#Instruction{HELPERS[slot]}.{MISSING[slot]}: incomplete value string:"
                assert not p.stdout and p.stderr.decode().splitlines()[0] == heading, (r.lane, label, mode, p.stderr[:200])
            else:
                assert not p.stderr
                check_value(p.stdout, baseline)
            rows.append({"lane": r.lane, "case": label, "argv": args, "status": want,
                         "fullStarted": reached, "heading": heading, "scriptSha256": sha(script),
                         "inputSha256": {k: sha(v) for k, v in files.items()},
                         "stdoutSha256": sha(p.stdout), "stderrSha256": sha(p.stderr)})
    assert marker.is_file() and len(rows) == 13
    return rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, backfill, probe, reviewed, candidate, native, api, shell, out = (Path(p).resolve() for p in sys.argv[1:])
    tools = (reviewed, candidate, native, api, shell)
    assert len(set(tools)) == len(tools) and all(p.is_file() for p in tools)
    assert tuple(sha(p.read_bytes()) for p in (core, tables, backfill)) == CORE_LOCKS
    test = (root / "spec-export/tests/instruction_module.rs").read_bytes()
    assert sha(test) == TEST
    src = {key: (root / path).read_bytes() for key, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 23 and sha(src["BRIDGE"]) == BRIDGE
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert sha(meet) == MEET
    driver = runpy.run_path(str(core))
    expected_tables = runpy.run_path(str(tables))["expected"]()
    baseline = runpy.run_path(str(backfill))["expected"](test)
    changed = copy.deepcopy(baseline)
    changed[0]["value"], changed[3]["value"] = "different\n", "different"
    changed[1]["op"], changed[2]["body"][4]["op"] = "lastRule", "previousRule"
    invalid = copy.deepcopy(baseline)
    invalid[1]["op"] = False
    raw = dict(zip(NAMES, (src[k] for k in ("TEXT", "FIRST", "STEP", "OWNER")), strict=True))
    hybrid = raw | {NAMES[0]: definition(HELPERS[0], b'{header:"different",footer:"different"}'),
                    NAMES[1]: definition(HELPERS[1], b'{op:"lastRule"}'),
                    NAMES[2]: definition(HELPERS[2], b'{op:"previousRule"}')}
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        cli = driver["Replay"](native, home / "native", {}, "native")
        library = driver["Replay"](api, home / "api", {}, "native-api")
        c = chain(cli, library, "canonical", src, raw, baseline)
        fresh = chain(cli, library, "fresh", src, hybrid, changed)
        bad = chain(cli, library, "malformed", src, raw | {NAMES[1]: definition(HELPERS[1], b"{op:false}")}, invalid)
        args = (cli, library, src, meet, expected_tables, (c, hybrid, fresh, bad, baseline, changed), test, shell)
        a, a_shell = replay(driver, driver["Replay"](reviewed, home / "reviewed", {}, "reviewed"), *args)
        b, b_shell = replay(driver, driver["Replay"](candidate, home / "candidate", {}, "candidate"), *args)
        assert (cli.count, library.count) == (35, 26)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": cli.rows + library.rows + a + b, "shellControls": a_shell + b_shell}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Module hybrid: 120 reviewed, 127 candidate, 35 native CLI, 26 API and 26 shell calls")


if __name__ == "__main__":
    main()
