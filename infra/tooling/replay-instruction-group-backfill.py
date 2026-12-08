"""Replay the exact Cargo Group backfill routes and unadapted shell consumer."""

import hashlib
import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

TEST = "b46968b1273ad9c556a8389b043a5c8474bf4e32cbca4423109d70300a161c5f"
CORE = "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e"
TABLES = "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161"
OWNERS = "28c7d33d1ec998f5dc7f6dc0b61e046ef46bb5e00f5c3b3a3bb63505545654c5"
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"
ALL_LEFT = "af396f28396c425793e3feac9a9e0ab574ce0cf317cfc579da9c1c93ae8648ff"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
STAGED = "instruction-verifier-meet.cue"
PROVIDERS = ("right.cue", "operand.cue", "group.cue")
GROUP = "#InstructionOperandCases"
MISSING = {
    "RightField": "#InstructionRightField.field: incomplete value string:",
    "RightOperand": "#InstructionRightOperand.op: incomplete value string:",
    "OperandCases": "#InstructionOperandCases.cases.greater.args.0.op: incomplete value string:",
}
MISSING_OP = "#InstructionOperandCases.cases.sum.op: incomplete value string:"
WRONG = {
    "reviewed": "#InstructionLowering.cases.sum: 10 errors in empty disjunction:",
    "candidate": "#InstructionLowering.cases.sum: 2 errors in empty disjunction:",
}
WRONG_LEAF = 'cases.sum.op: conflicting values "call" and "unknownGroupOpcode":'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source(body):
    return b"package bootstrap\n" + body + b"\n"


def fixtures(encode, owners, sites):
    group, wrap = owners["group_value"], owners["wrapper"]
    missing = group()
    assert missing["cases"]["sum"].pop("op") == "call"
    wrong = group()
    wrong["cases"]["sum"]["op"] = "unknownGroupOpcode"
    left, right = encode(wrap("left")), encode(wrap("right"))
    whole = source(b"#InstructionLowering & {cases:" + encode(group()["cases"]) +
                   b" & {binaryRuntime:{parts:[_,_," + left + b",_," + right + b",_]}}}")
    terms = []
    for i, (_, name, *_) in enumerate(sites):
        wrapped = left.decode()
        body = (f"parts:[_,_,_,_,{wrapped},_]" if i == 0 else
                f"parts:[_,{{args:[_,{wrapped}]}},_]" if i == 8 else f"args:[_,{wrapped}]")
        terms.append(f"{name}:{{{body}}}")
    all_left = source(("#InstructionLowering & {cases:{" + ",".join(terms) + "}}").encode())
    prefix = GROUP.encode() + b": "
    return source(prefix + encode(missing)), source(prefix + encode(wrong)), whole, all_left


def shell_controls(r, shell, test, check):
    script = test.split(b"fn real_backfills_dependency_modes_actual_shell_fail_stop_and_recovery()", 1)[1]
    script = script.split(b'r#"', 1)[1].split(b'"#,', 1)[0]
    assert script.count(b"'{cue}'") == 8 and b"\n  : > full-export-started\n" in script
    assert "'" not in str(r.cue)
    script = script.replace(b"{{", b"{").replace(b"}}", b"}").replace(b"{cue}", str(r.cue).encode())
    (r.home / "consume.sh").write_bytes(script)
    marker = r.home / "full-export-started"
    rows = []
    cases = [(i, mode) for i in range(3) for mode in ("normal", "conditional", "disjunction")]
    cases.append((None, "normal"))
    for absent, mode in cases:
        providers = [name if absent != i else "" for i, name in enumerate(PROVIDERS)]
        assert not marker.exists()
        args = ["consume.sh", *providers, mode]
        out = subprocess.run([shell, *args], cwd=r.home, env={"HOME": str(r.home), "PATH": "/unusable"},
                             input=b"", capture_output=True, timeout=15, check=False)
        if absent is None:
            want = 0 if r.lane == "reviewed" else 1
            heading = None if want == 0 else ALIAS
            assert marker.is_file()
            marker.unlink()
        else:
            want = 1 if mode == "normal" else 17
            heading = MISSING[("RightField", "RightOperand", "OperandCases")[absent]]
            assert not marker.exists()
        assert out.returncode == want, (r.lane, args, out.returncode, out.stderr[:300])
        if want:
            assert not out.stdout and out.stderr.decode().splitlines()[0] == heading, (r.lane, args, out.stderr[:300])
        else:
            assert not out.stderr
            check(out.stdout)
        rows.append({"lane": r.lane, "argv": args, "status": want, "heading": heading,
                     "fullStarted": absent is None, "scriptSha256": sha(script),
                     "stdoutSha256": sha(out.stdout), "stderrSha256": sha(out.stderr)})
    return rows


def replay(driver, lane, cue, home, src, meet, expected_tables, sites, owners, test, shell):
    r = driver["Replay"](cue, home, {}, lane)
    encode = driver["encoded"]
    missing, wrong, whole, all_left = fixtures(encode, owners, sites)
    raw = r.run("setup", "Binary-raw", ["export"], ["package.cue", "binary.cue"],
                overrides={"package.cue": src["PACKAGE"], "binary.cue": src["BINARY"]})
    assert json.loads(raw) == expected_tables
    placed = r.run("setup", "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                   ["binary.json"], overrides={"binary.json": encode(json.loads(raw))})
    binary = {"binary-placed.cue": placed}
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    core = {"core.cue": src["CORE"]}
    module = {f"{k.lower()}.cue": src[k] for k in ("MODULE", "TEXT", "FIRST", "STEP")}
    runtime = {"runtime.cue": src["RUNTIME"]}
    live = dict(zip(PROVIDERS, (src["RIGHT"], src["OPERAND"], src["GROUP"]), strict=True))
    missing_group = live | {"group.cue": missing}
    wrong_group = live | {"group.cue": wrong}
    missing_owners = [{k: live[k] for k in PROVIDERS if k != name} for name in PROVIDERS]

    def invoke(label, phase, flags, inputs, reverse, **checks):
        argv = list(inputs)
        if reverse:
            argv.reverse()
        return r.run(label + ("-reverse" if reverse else "-forward"), phase, flags, argv, overrides=inputs, **checks)

    def check(out, left=False):
        value = json.loads(out)
        for path in sites:
            node = value
            for part in path:
                node = node[int(part) if isinstance(node, list) else part]
            assert node == owners["wrapper"]("left" if left else "right"), (lane, path)
        assert sha(encode(value)) == (ALL_LEFT if left else CANONICAL)

    def full(label, providers, context, reverse, mode, stop=None, *, left=False, bad_op=False):
        def run(phase, flags, inputs, **checks):
            return invoke(label, phase, flags, inputs, reverse, **checks)

        def gate(name, inputs, **checks):
            return run(name, ["export", "-e", "#Instruction" + name], inputs, **checks)

        for name, names, enabled in (
            ("RightField", PROVIDERS[:1], mode != "missing-right"),
            ("RightOperand", PROVIDERS[:2], mode not in ("missing-right", "missing-operand")),
            ("OperandCases", PROVIDERS, mode == "accepted"),
        ):
            if enabled:
                files = {name: providers[name] for name in names if name in providers}
                gate(name, bridge | files, refuse=MISSING[name] if stop == name else None)
                if stop == name:
                    return
        assert stop is None, (label, stop)
        run("Core", ["export"], {"shape.cue": src["SHAPE"]} | core)
        gate("BinaryTables", bridge | binary)
        if mode == "accepted":
            gate("BinaryRuntime", bridge | providers | binary | runtime)
        for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
            gate(name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
        prefix = bridge | core | binary | {"unary.cue": src["UNARY"], **{k: module[k] for k in ("text.cue", "first.cue", "step.cue")}}
        inputs = prefix | providers | {"module.cue": src["MODULE"]} | runtime | {"context.cue": context}
        phase = "raw-full"
        if lane == "candidate":
            run(phase, ["export"], inputs, refuse=ALIAS)
            inputs = {(STAGED if n == "bridge.cue" else n): (meet if n == "bridge.cue" else data) for n, data in inputs.items()}
            phase = "staged-full"
        if bad_op:
            run(phase, ["export"], inputs, refuse=WRONG[lane], witness=WRONG_LEAF)
        else:
            check(run(phase, ["export"], inputs), left)

    natural = src["SELECTOR"]
    full("baseline", live, natural, False, "accepted")
    invoke("missing-op", "isolated", ["export", "-e", GROUP], bridge | missing_group, False, refuse=MISSING_OP)
    for reverse in (False, True):
        full("bypass-op", missing_group, natural, reverse, "bypass-group")
        full("bypass-group", missing_owners[2], whole, reverse, "bypass-group")
        full("bypass-right", missing_owners[0], all_left, reverse, "missing-right", left=True)
        full("bypass-operand", missing_owners[1], all_left, reverse, "missing-operand", left=True)
        for name, absent in zip(("RightField", "RightOperand", "OperandCases"), missing_owners, strict=True):
            full("missing-" + name, absent, whole, reverse, "accepted", stop=name)
        shaped = invoke("wrong-op", "isolated", ["export", "-e", GROUP], bridge | wrong_group, reverse)
        expected = owners["group_value"]()
        expected["cases"]["sum"]["op"] = "unknownGroupOpcode"
        assert json.loads(shaped) == expected
        full("wrong-op", wrong_group, natural, reverse, "accepted", bad_op=True)
        full("recovery", live, natural, reverse, "accepted")
    full("shell-preparation", live, whole, False, "accepted")
    assert all((r.home / name).read_bytes() == data
               for name, data in (bridge | live | {"context.cue": whole}).items())
    shell_rows = shell_controls(r, shell, test, check)
    if lane == "candidate":
        # The shell's final operand order differs from Probe::full. This is an
        # explicitly staged direct control, not success of the unadapted shell.
        files = {"schema.cue": src["SCHEMA"], STAGED: meet} | core | binary | {"unary.cue": src["UNARY"]} | module | live | runtime | {"context.cue": whole}
        check(invoke("shell-tuple", "staged-full", ["export"], files, False))
    assert r.count == (164 if lane == "candidate" else 149), (lane, r.count)
    return r.rows, shell_rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, owner_probe, probe, reviewed, candidate, shell, out = (Path(v).resolve() for v in sys.argv[1:])
    assert len({reviewed, candidate, shell}) == 3 and all(p.is_file() for p in (reviewed, candidate, shell))
    assert tuple(sha(p.read_bytes()) for p in (core, tables, owner_probe)) == (CORE, TABLES, OWNERS)
    test = (root / "spec-export/tests/instruction_operand_cases.rs").read_bytes()
    assert sha(test) == TEST
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 19 and sha(src["BRIDGE"]) == BRIDGE
    inventory = test.decode().split("const SITES:", 1)[1].split("fn wrap", 1)[0]
    sites = tuple(tuple(p.split("/")[1:]) for p in re.findall(r'"(/cases/[^"\n]+)"', inventory))
    assert len(sites) == len(set(sites)) == 9
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert sha(meet) == MEET
    driver = runpy.run_path(str(core))
    owners = runpy.run_path(str(owner_probe))
    expected_tables = runpy.run_path(str(tables))["expected"]()
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        a, a_shell = replay(driver, "reviewed", reviewed, home / "reviewed", src, meet, expected_tables, sites, owners, test, shell)
        b, b_shell = replay(driver, "candidate", candidate, home / "candidate", src, meet, expected_tables, sites, owners, test, shell)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": a + b, "shellControls": a_shell + b_shell}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Group backfill: 149 reviewed and 164 candidate direct calls, plus 20 shell controls")


if __name__ == "__main__":
    main()
