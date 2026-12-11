"""Replay the original Module shape inventory and its separate opcode check."""

import copy
import hashlib
import json
import re
import runpy
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HYBRID = "222f8bc2135ec86f8be16e6831a4ad228f884581cf50cb0502b395578711db54"
NAMES = ("text.cue", "first.cue", "step.cue", "module.cue")
HELPERS = ("ModuleText", "ModuleFirst", "ModuleStep", "Module")
MISSING = ("footer", "op", "op", "module.0.op")
UNKNOWN = "unknownModuleOpcode"


def inventory(value, path=()):
    if isinstance(value, dict):
        yield "object", path
        for key, child in sorted(value.items()):
            yield from inventory(child, (*path, key))
    elif isinstance(value, list):
        yield "array", path
        for index, child in enumerate(value):
            yield from inventory(child, (*path, index))
    else:
        assert isinstance(value, str)
        yield "leaf", path


def at(value, path):
    for key in path:
        value = value[key]
    return value


def name(path):
    return ".".join(map(str, path))


def refusal(r, case, phase, command, files, reason, path, digest, *, reverse=False):
    inputs = list(files)
    if reverse:
        inputs.reverse()
    for key in inputs:
        (r.home / key).write_bytes(files[key])
    out = subprocess.run([r.cue, *command, *(r.home / n for n in inputs)], cwd=r.home,
                         env={"HOME": str(r.home), "PATH": "/unusable"}, input=b"",
                         capture_output=True, timeout=15, check=False)
    r.count += 1
    lines = out.stderr.decode().splitlines()
    witnesses = [line for line in lines if line.startswith(path + ":") and reason in line]
    assert out.returncode == 1 and not out.stdout and witnesses, (r.lane, case, phase, out.returncode, lines[:8], path, reason)
    r.rows.append({"lane": r.lane, "case": case, "phase": phase, "argv": [*command, *inputs],
                   "inputSha256": [digest(files[k]) for k in inputs], "status": 1,
                   "stdoutSha256": digest(out.stdout), "stderrSha256": digest(out.stderr),
                   "heading": lines[0], "witnesses": witnesses})
    return lines[0]


def replay(r, cli, api, s, baseline, native_module, tab, meet, lib, encode):
    definition, digest = lib["definition"], lib["sha"]
    base = dict(zip(NAMES[:3], (s[k] for k in ("TEXT", "FIRST", "STEP")), strict=True))
    arbitrary = copy.deepcopy(baseline)
    arbitrary["module"][0]["op"] = UNKNOWN

    def place(case, helper, data):
        return r.run(case, helper + "-import", ["import", "-p", "bootstrap", "-l", "#Instruction" + helper + ":", "--outfile", "-"],
                     ["whole-data.json"], overrides={"whole-data.json": data})

    def data(value):
        return base | {"module.cue": definition("Module", encode(value))}

    def gate(case, op, providers, reverse=False, stop=None):
        files = {"module-shape.cue": s["SHAPE"]} | providers
        inputs = list(files)
        if reverse:
            inputs.reverse()
        for i, helper in enumerate(HELPERS):
            selector = "#Instruction" + helper
            phase = op + "-" + helper
            command = [op, "-e", selector]
            if stop is not None and i == stop[0]:
                _, reason, field = stop
                path = selector + ("." + field if field else "")
                refusal(r, case, phase, command, files, reason, path, digest, reverse=reverse)
                return False
            out = r.run(case, phase, command, inputs, overrides=files)
            if op == "export" and helper == "Module":
                want = baseline if case == "canonical" else arbitrary
                assert json.loads(out) == want
        assert stop is None
        return True

    def consume(case, owners, reverse=False, stop=None):
        if not gate(case, "export", owners, reverse, stop):
            return False
        assert not reverse and case == "unknown-first-module-opcode"
        full_opcode_negative(r, cli, api, s, case, owners, tab, meet, lib, place)
        return True

    providers = base | {"module.cue": place("canonical", "Module", native_module)}
    gate("canonical", "export", providers)
    tree = list(inventory(baseline))
    assert Counter(k for k, _ in tree) == {"leaf": 13, "object": 10, "array": 2}
    for kind, path in tree:
        if kind != "leaf":
            continue
        for wrong in (False, True):
            want = copy.deepcopy(baseline)
            parent = at(want, path[:-1])
            if wrong:
                parent[path[-1]] = False
            else:
                del parent[path[-1]]
            for reverse in (False, True):
                case = f"{'wrong-type' if wrong else 'missing-leaf'}-{name(path)}-{'reverse' if reverse else 'forward'}"
                reason = "conflicting values" if wrong else "incomplete value string"
                inputs = data(want)
                if not wrong:
                    gate(case, "eval", inputs, reverse)
                stop = (3, reason, name(path))
                gate(case, "export", inputs, reverse, stop)
                # Enter the ordinary consumer at its quad prelude. A refusal
                # prevents all remaining gates, Binary setup, and full export.
                assert not consume(case + "-ordinary", inputs, reverse, stop)
    for kind, path in tree:
        if kind == "object":
            want = copy.deepcopy(baseline)
            at(want, path)["extra"] = "forbidden"
            gate(f"extra-{name(path) or 'root'}", "export", data(want),
                 stop=(3, "field not allowed", name((*path, "extra"))))
    for kind, path in tree:
        if kind != "array":
            continue
        for longer in (False, True):
            want = copy.deepcopy(baseline)
            target = at(want, path)
            if longer:
                target.append(copy.deepcopy(target[0]))
            else:
                target.pop()
            case = f"{'long' if longer else 'short'}-{name(path)}"
            gate(case, "export", data(want), True, (3, "incompatible list lengths", name(path)))
    for i, (file, helper, missing) in enumerate(zip(NAMES, HELPERS, MISSING, strict=True)):
        for empty in (False, True):
            case = f"{'empty' if empty else 'absent'}-{helper}"
            inputs = dict(providers)
            if empty:
                inputs[file] = definition(helper, b"{}")
            else:
                del inputs[file]
            gate(case, "eval", inputs)
            gate(case, "export", inputs, True, (i, "incomplete value string", missing))
    for i, label, body, missing in ((0, "abstract-text", b"{header:string,footer:string}", "footer"),
                                     (0, "header-only", b'{header:"h"}', "footer"),
                                     (0, "footer-only", b'{footer:"f"}', "header"),
                                     (1, "empty-first", b"{}", "op"),
                                     (2, "empty-step", b"{}", "op"),
                                     (3, "empty-module", b"{}", "module.0.op")):
        inputs = providers | {NAMES[i]: definition(HELPERS[i], body)}
        gate("forward-" + label, "export", inputs, stop=(i, "incomplete value string", missing))

    case = "unknown-first-module-opcode"
    owners = data(arbitrary)
    gate(case + "-shape", "export", owners)
    assert consume(case, owners)
    assert r.count == 661 + (r.lane == "candidate"), (r.lane, r.count)
    return r.rows


def full_opcode_negative(r, cli, api, s, case, owners, tab, meet, lib, place):
    binary_data = lib["binary_data"](cli, api, r.lane + "-" + case, s, tab)
    binary = {"binary.cue": place(case, "BinaryTables", binary_data)}
    bridge = {"schema.cue": s["SCHEMA"], "bridge.cue": s["BRIDGE"]}
    right = {"right.cue": s["RIGHT"]}
    operand = right | {"r.cue": s["R"]}
    group = operand | {"group.cue": s["GROUP"]}
    runtime = {"runtime.cue": s["RUNTIME"]}
    core = {"core.cue": s["CORE"]}
    for helper, inputs in (("RightField", right), ("RightOperand", operand), ("OperandCases", group),
                           ("BinaryTables", binary), ("BinaryRuntime", group | binary | runtime)):
        files = bridge | inputs
        r.run(case, helper, ["export", "-e", "#Instruction" + helper], list(files), overrides=files)
    files = {"core-shape.cue": s["CORE_SHAPE"]} | core
    r.run(case, "Core", ["export"], list(files), overrides=files)
    files = bridge | core | group | runtime | binary | {"unary.cue": s["UNARY"]} | owners | {"context.cue": s["POLICY"]}
    phase = "raw-full"
    if r.lane == "candidate":
        r.run(case, phase, ["export"], list(files), overrides=files, refuse=lib["ALIAS"])
        files = {(lib["STAGED"] if k == "bridge.cue" else k): (meet if k == "bridge.cue" else v) for k, v in files.items()}
        phase = "staged-full"
    heading = refusal(r, case, phase, ["export"], files, f'conflicting values "text" and "{UNKNOWN}"',
                      "#InstructionLowering.module.0.op", lib["sha"])
    assert heading == "#InstructionLowering.module.0: 2 errors in empty disjunction:"


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, backfill, probe, hybrid, reviewed, candidate, native, api, out = (Path(p).resolve() for p in sys.argv[1:])
    assert hashlib.sha256(hybrid.read_bytes()).hexdigest() == HYBRID
    lib = runpy.run_path(str(hybrid))
    digest = lib["sha"]
    tools = (reviewed, candidate, native, api)
    assert len(set(tools)) == len(tools) and all(p.is_file() for p in tools)
    assert tuple(digest(p.read_bytes()) for p in (core, tables, backfill)) == lib["CORE_LOCKS"]
    test = (root / "spec-export/tests/instruction_module.rs").read_bytes()
    assert digest(test) == lib["TEST"]
    src = {key: (root / path).read_bytes() for key, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 23 and digest(src["BRIDGE"]) == lib["BRIDGE"]
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert digest(meet) == lib["MEET"]
    driver = runpy.run_path(str(core))
    tab = runpy.run_path(str(tables))["expected"]()
    module = runpy.run_path(str(backfill))["expected"](test)
    raw = dict(zip(NAMES, (src[k] for k in ("TEXT", "FIRST", "STEP", "OWNER")), strict=True))
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        cli = driver["Replay"](native, home / "native", {}, "native")
        library = driver["Replay"](api, home / "api", {}, "native-api")
        native_module = lib["chain"](cli, library, "canonical", src, raw, module)[3]
        for lane, tool in (("reviewed", reviewed), ("candidate", candidate)):
            r = driver["Replay"](tool, home / lane, {}, lane)
            rows.extend(replay(r, cli, library, src, {"module": module}, native_module, tab, meet, lib, driver["encoded"]))
        assert (cli.count, library.count) == (9, 6)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": cli.rows + library.rows + rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Module shape: 661 reviewed, 662 candidate, nine native CLI and six API calls")


if __name__ == "__main__":
    main()
