"""Replay the current Runtime dependency modes and actual Cargo shell consumer."""

import copy
import hashlib
import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

SELECTION = "f9d294129ff539339e7887677b497161744012abfebe319965fff89b6e3562fd"
LEGACY = "2e662ac16affa385d8b76d4a71f83d7bc5d313ce60b466727d7b5e5ed361e1f6"
EFFECTS = "e334698ae733cad5f06593f34a8de1d8f3a4f0d50366aee2bf4b11f8a5120a31"
OWNERS = "28c7d33d1ec998f5dc7f6dc0b61e046ef46bb5e00f5c3b3a3bb63505545654c5"
NAMES = ("right.cue", "r.cue", "group.cue", "binary.cue", "runtime.cue")


def fixtures(test, src, expected, lib, history, owners, encode):
    paths = test.decode().split("const SITES:", 1)[1].split("fn wrapped", 1)[0]
    sites = [path[1:].split("/") for path in re.findall(r'"(/cases/[^"\n]+)"', paths)]
    assert len(sites) == 9
    branch = test.decode().split("fn true_backfills_explicit_dependency_modes_and_actual_shell_fail_stop_recovery()", 1)[1]

    def body(tree):
        return b"package bootstrap\n#InstructionBinaryRuntime: " + encode(tree) + b"\n"

    def format_context(name, *args, **values):
        source, = re.findall(r'let ' + name + r'\s*=\s*format!\(\s*"((?:\\.|[^"\\])*)"', branch)
        decoded = json.loads('"' + source.replace("\n", r"\n") + '"')
        return decoded.format(*args, **values).encode()

    want = lib["runtime_value"](expected, "right")
    missing = copy.deepcopy(want)
    assert missing.pop("op") == "concat"
    unknown = want | {"op": "unknownRuntimeOpcode"}
    long = copy.deepcopy(want)
    long["parts"][4] = lib["wrapper"]("x" * 129)
    group = encode(owners["group_value"]()).decode()
    whole = format_context("whole", want=encode(want).decode())
    all_left = history["context"](511, "left", sites)
    whole_r = format_context("whole_r", left=encode(lib["wrapper"]("left")).decode())
    group_ctx = format_context("ctx", group=group)
    binary_ctx = format_context("binary", encode(want["parts"][0]).decode())
    old = b'op: "call", path: "runtime::text"'
    assert src["CORE"].count(old) == 1
    bad_core = src["CORE"].replace(old, b'path: "runtime::text"')
    return (sites, body(missing), body({}), body(unknown), body(long), whole, all_left, whole_r, group_ctx, binary_ctx, bad_core, branch)


def refuse(r, tag, phase, files, flags, reverse, contains, lib):
    names = list(files)
    if reverse:
        names.reverse()
    for k in names:
        (r.home / k).write_bytes(files[k])
    p = subprocess.run([r.cue, *flags, *(r.home / k for k in names)], cwd=r.home,
                       env={"HOME": str(r.home), "PATH": "/unusable"}, input=b"",
                       capture_output=True, timeout=15, check=False)
    lines = p.stderr.decode().splitlines()
    witnesses = [line for line in lines if all(part in line for part in contains)]
    assert p.returncode == 1 and not p.stdout and witnesses, (r.lane, tag, phase, p.returncode, contains, lines[:16])
    r.count += 1
    digest = lib["digest"]
    r.rows.append({"lane": r.lane, "case": tag, "phase": phase, "argv": [*flags, *names],
                   "inputSha256": [digest(files[k]) for k in names], "status": 1,
                   "stdoutSha256": digest(p.stdout), "stderrSha256": digest(p.stderr),
                   "heading": lines[0], "witnesses": witnesses})


def replay(r, src, lib, meet, expected, encode, invoke, inputs, history, shell):
    sites, missing, empty, unknown, long, whole, all_left, whole_r, group_ctx, binary_ctx, bad_core, branch = inputs
    raw = invoke(r, "setup", "Binary-produce", ["export"], {"package.cue": src["PACKAGE"], "binary-owner.cue": src["BINARY"]})
    assert json.loads(raw) == expected
    binary = invoke(r, "setup", "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                    {"binary.json": encode(json.loads(raw))})
    standard = dict(zip(NAMES, (src["RIGHT"], src["R"], src["GROUP"], binary, src["RUNTIME"]), strict=True))
    module = {k.lower() + ".cue": src[k] for k in ("MODULE", "TEXT", "FIRST", "STEP")}
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}

    def gate_files(providers, names):
        return bridge | {k: providers[k] for k in names if k in providers}

    def policy(tag, providers, ctx, reverse=False, mode="Accepted", *, core=None, stop=None, negative=()):
        core = src["CORE"] if core is None else core
        order = "reverse" if reverse else "forward"
        tag = f"{tag}-{order}"
        stages = (
            ("RightField", gate_files(providers, NAMES[:1]), mode != "MissingRight"),
            ("RightOperand", gate_files(providers, NAMES[:2]), mode not in ("MissingRight", "MissingR")),
            ("OperandCases", gate_files(providers, NAMES[:3]), mode not in ("MissingRight", "MissingR", "MissingGroup")),
            ("BinaryTables", gate_files(providers, NAMES[3:4]), mode != "MissingBinary"),
            ("BinaryRuntime", gate_files(providers, NAMES), mode in ("Accepted", "MissingCore")),
            ("Core", {"shape.cue": src["SHAPE"], "core.cue": core}, mode != "MissingCore"),
            *((k, {"module-shape.cue": src["MODULE_SHAPE"]} | module, True) for k in ("ModuleText", "ModuleFirst", "ModuleStep", "Module")),
        )
        for phase, files, enabled in stages:
            if not enabled:
                continue
            flags = ["export"] if phase == "Core" else ["export", "-e", "#Instruction" + phase]
            if stop and phase == stop[0]:
                refuse(r, tag, phase, files, flags, reverse, (*stop[1:], "incomplete value"), lib)
                return None
            invoke(r, tag, phase, flags, files, reverse)
        assert stop is None
        files = bridge | {"unary.cue": src["UNARY"]} | {k: module[k] for k in ("text.cue", "first.cue", "step.cue")}
        files |= providers | {"core.cue": core, "module.cue": src["MODULE"], "context.cue": ctx}
        return full(r, invoke, tag, files, reverse, negative, lib, meet)

    def omitted(name):
        return {k: v for k, v in standard.items() if k != name}

    baseline = policy("natural", standard, src["SELECTOR"])
    assert lib["digest"](encode(baseline)) == lib["CANONICAL"]
    for reverse in (False, True):
        order = "reverse" if reverse else "forward"
        for tag, providers, ctx in (("runtime-op", standard | {"runtime.cue": missing}, src["SELECTOR"]),
                                    ("absent-runtime", omitted("runtime.cue"), whole)):
            policy(tag + "-ordinary", providers, ctx, reverse, stop=("BinaryRuntime", "#InstructionBinaryRuntime.op:"))
            assert policy(tag + "-bypass", providers, ctx, reverse, "MissingRuntime") == baseline
        for slot, mode, ctx, first_gate in (("right.cue", "MissingRight", all_left, "RightField"),
                                           ("r.cue", "MissingR", whole_r, "RightOperand")):
            providers = omitted(slot)
            if mode == "MissingR":
                policy("missing-r-field-only", providers, all_left, reverse, mode,
                       negative=("cases.binaryRuntime.parts.4.op: incomplete value",))
            value = policy(mode + "-bypass", providers, ctx, reverse, mode)
            history["check_value"](value, sites, 511, "left", "right", "firstRule", "nextRule", encode, (r.lane, order, mode))
            policy(mode + "-ordinary", providers, ctx, reverse, stop=(first_gate, "#Instruction" + first_gate + "."))
        for slot, mode, ctx, first_gate in (("group.cue", "MissingGroup", group_ctx, "OperandCases"),
                                           ("binary.cue", "MissingBinary", binary_ctx, "BinaryTables")):
            providers = omitted(slot)
            assert policy(mode + "-bypass", providers, ctx, reverse, mode) == baseline
            policy(mode + "-ordinary", providers, ctx, reverse, stop=(first_gate, "#Instruction" + first_gate + "."))
        if r.lane == "reviewed":
            policy("missing-core-bypass", standard, src["SELECTOR"], reverse, "MissingCore",
                   core=bad_core, negative=("cases.text: incomplete value",))
        else:
            # Record the divergent staged admission only if the full schema
            # supplies the independent canonical value, not merely any JSON.
            assert policy("missing-core-bypass", standard, src["SELECTOR"], reverse, "MissingCore",
                          core=bad_core) == baseline
        assert policy("restored-core-bypass", standard, src["SELECTOR"], reverse, "MissingCore") == baseline
        policy("missing-core-retains-runtime", omitted("runtime.cue"), src["SELECTOR"], reverse, "MissingCore", stop=("BinaryRuntime", "#InstructionBinaryRuntime.op:"))
        policy("missing-core-ordinary", standard, src["SELECTOR"], reverse, core=bad_core, stop=("Core", "cases.text.op:"))
        providers = standard | {"runtime.cue": unknown}
        invoke(r, "unknown-runtime-" + order, "isolated", ["export", "-e", lib["HELPER"]], gate_files(providers, NAMES), reverse)
        policy("unknown-runtime", providers, src["SELECTOR"], reverse,
               negative=("cases.binaryRuntime.op:", 'conflicting values "concat" and "unknownRuntimeOpcode"'))
        value = policy("long-runtime", standard | {"runtime.cue": long}, src["SELECTOR"], reverse)
        predicted = copy.deepcopy(baseline)
        predicted["cases"]["binaryRuntime"]["parts"][4] = lib["wrapper"]("x" * 129)
        assert value == predicted
    assert policy("shell-prepare", standard, whole) == baseline
    shell_rows = run_shell(r, shell, branch, missing, empty, src, baseline, lib, invoke, meet)
    assert r.count == (319 if r.lane == "candidate" else 296)
    return r.rows, shell_rows


def full(r, invoke, tag, files, reverse, negative, lib, meet):
    phase = "raw-full"
    if r.lane == "candidate":
        invoke(r, tag, phase, ["export"], files, reverse, refuse=lib["ALIAS"])
        files = staged(files, lib, meet)
        phase = "staged-full"
    if negative:
        refuse(r, tag, phase, files, ["export"], reverse, negative, lib)
        if r.lane == "reviewed" and tag.startswith("missing-core-bypass-"):
            refuse(r, tag, "same-bridge-control", staged(files, lib, meet), ["export"], reverse, negative, lib)
        return None
    return json.loads(invoke(r, tag, phase, ["export"], files, reverse))


def staged(files, lib, meet):
    return {(lib["STAGED"] if k == "bridge.cue" else k): (meet if k == "bridge.cue" else v) for k, v in files.items()}


def run_shell(r, shell, branch, missing, empty, src, baseline, lib, invoke, meet):
    script = branch.split('r#"', 1)[1].split('"#,', 1)[0]
    script = script.replace("{{", "{").replace("}}", "}").replace("{cue}", str(r.cue))
    assert script.count("'" + str(r.cue) + "'") == 8
    (r.home / "consume.sh").write_text(script, encoding="utf-8")
    marker = r.home / "full-export-started"
    names = "schema.cue bridge.cue right.cue r.cue group.cue binary.cue runtime.cue core.cue unary.cue module.cue text.cue first.cue step.cue context.cue".split()
    digest, rows = lib["digest"], []
    for label, fixture in (("missing-op", missing), ("empty-runtime", empty), ("restored", src["RUNTIME"])):
        (r.home / "runtime.cue").write_bytes(fixture)
        files = {k: (r.home / k).read_bytes() for k in names}
        for mode in (("normal",) if label == "restored" else ("normal", "conditional", "disjunction")):
            assert not marker.exists()
            p = subprocess.run([shell, "consume.sh", mode], cwd=r.home, env={"HOME": str(r.home), "PATH": "/unusable"},
                               input=b"", capture_output=True, timeout=15, check=False)
            reached = label == "restored"
            status = int(r.lane == "candidate") if reached else (1 if mode == "normal" else 17)
            assert marker.exists() == reached and p.returncode == status, (r.lane, label, mode, p.returncode, p.stderr[:400])
            heading = None
            if status:
                assert not p.stdout and p.stderr
                heading = p.stderr.decode().splitlines()[0]
                assert (heading == lib["ALIAS"] if reached else heading.startswith("#InstructionBinaryRuntime.op: incomplete value")), heading
            else:
                assert not p.stderr and json.loads(p.stdout) == baseline
            rows.append({"lane": r.lane, "case": label, "argv": ["consume.sh", mode], "status": status,
                         "fullStarted": reached, "heading": heading, "scriptSha256": digest(script.encode()),
                         "inputSha256": {k: digest(v) for k, v in files.items()}, "stdoutSha256": digest(p.stdout),
                         "stderrSha256": digest(p.stderr)})
        if label == "restored" and r.lane == "candidate":
            files = staged(files, lib, meet)
            assert json.loads(invoke(r, "shell-restored", "staged-direct", ["export"], files)) == baseline
    assert marker.is_file() and len(rows) == 7
    return rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, selection, legacy, effects, owners, probe, reviewed, candidate, shell, out = (Path(p).resolve() for p in sys.argv[1:])
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    assert tuple(digest(p) for p in (selection, legacy, effects, owners)) == (SELECTION, LEGACY, EFFECTS, OWNERS)
    lib = runpy.run_path(str(selection))
    assert (digest(core), digest(tables)) == (lib["CORE"], lib["TABLES"])
    assert len({reviewed, candidate, shell}) == 3 and all(p.is_file() for p in (reviewed, candidate, shell))
    test = (root / "spec-export/tests/instruction_binary_runtime.rs").read_bytes()
    assert lib["digest"](test) == lib["TEST"]
    src = {k: (root / path).read_bytes() for k, path in re.findall(r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 17 and lib["digest"](src["BRIDGE"]) == lib["BRIDGE"]
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert lib["digest"](meet) == lib["MEET"]
    driver, history = runpy.run_path(str(core)), runpy.run_path(str(legacy))
    tables = runpy.run_path(str(tables))["expected"]()
    invoke = runpy.run_path(str(effects))["invoke"]
    inputs = fixtures(test, src, tables, lib, history, runpy.run_path(str(owners)), driver["encoded"])
    rows, shells = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for lane, cue in (("reviewed", reviewed), ("candidate", candidate)):
            r = driver["Replay"](cue, Path(tmp) / lane, {}, lane)
            a, b = replay(r, src, lib, meet, tables, driver["encoded"], invoke, inputs, history, shell)
            print(lane, len(a))
            rows.extend(a)
            shells.extend(b)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows, "shellControls": shells}, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
