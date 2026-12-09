"""Replay the original Binary Tables source mutations and native refusals."""

import copy
import hashlib
import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

BACKFILL = "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"


def once(source, before, after):
    assert source.count(before) == 1, before
    return source.replace(before, after)


def tree(rows, prefix="runtime::", suffix=""):
    return {"aliases": {key: "binaryRuntime" for key, _ in rows},
            "select": {"op": "select", "field": "op", "cases": {
                key: {"op": "text", "value": prefix + method + suffix} for key, method in rows}}}


def mutations(table, rows, test):
    arbitrary, = re.findall(rb'let arbitrary = r#"(.*?)"#;', test, re.S)
    swapped = once(once(once(table, b"index:", b"temporaryKey:"), b"difference:", b"index:"),
                   b"temporaryKey:", b"difference:")
    assert once(once(once(swapped, b"difference:", b"temporaryKey:"), b"index:", b"difference:"),
                b"temporaryKey:", b"index:") == table
    return (
        ("arbitrary", arbitrary, tree((("snow 雪", "alpha"), ("punct-key", "βeta"), ('quoted"key', "")), "prefix\n", "\t_tail")),
        ("key-swap", swapped, tree((("difference", "index"), ("index", "difference"), *rows[2:]))),
        ("method", once(table, b'"index"', b'"changed_index"'), tree((("index", "changed_index"), *rows[1:]))),
        ("affix", once(table, b"runtime::\\(method)", b"changed::\\(method)_suffix"), tree(rows, "changed::", "_suffix")),
    )


def table_args(src, source):
    return {"package.cue": src["PACKAGE"], "table.cue": source}


def invoke(r, case, phase, flags, files, reverse=False, **checks):
    argv = list(files)
    if reverse:
        argv.reverse()
    return r.run(case, phase, flags, argv, overrides=files, **checks)


def policy(r, case, src, provider, wanted, baseline, encode, lib, meet, reverse):
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    core = {"core.cue": src["CORE"]}
    right = {"right.cue": src["RIGHT"]}
    operand = right | {"operand.cue": src["OPERAND"]}
    group = operand | {"group.cue": src["GROUP"]}
    runtime = {"runtime.cue": src["RUNTIME"]}
    placed = {"placed.cue": provider}
    module = {k.lower() + ".cue": src[k] for k in ("MODULE", "TEXT", "FIRST", "STEP")}

    def run(phase, flags, files, **checks):
        return invoke(r, case, phase, flags, files, reverse, **checks)

    def gate(phase, files):
        return run(phase, ["export", "-e", "#Instruction" + phase], files)

    assert json.loads(gate("BinaryTables", bridge | placed)) == wanted
    run("Core", ["export"], {"core-shape.cue": src["CORE_SHAPE"]} | core)
    for phase, inputs in (("RightField", right), ("RightOperand", operand), ("OperandCases", group),
                          ("BinaryRuntime", group | placed | runtime)):
        gate(phase, bridge | inputs)
    for phase in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
        gate(phase, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
    files = bridge | core | placed | {"unary.cue": src["UNARY"]}
    files |= {k: module[k] for k in ("text.cue", "module.cue", "first.cue", "step.cue")}
    files |= group | runtime | {"context.cue": src["POLICY"]}
    phase = "raw-full"
    if r.lane == "candidate":
        run(phase, ["export"], files, refuse=lib["ALIAS"])
        files = {(lib["STAGED"] if k == "bridge.cue" else k): (meet if k == "bridge.cue" else v) for k, v in files.items()}
        phase = "staged-full"
    value = json.loads(run(phase, ["export"], files))
    parts = value["cases"]["binaryRuntime"]["parts"]
    assert parts[0] == wanted["select"]
    assert all(value["aliases"][key] == alias for key, alias in wanted["aliases"].items())
    restored = copy.deepcopy(value)
    restored["cases"]["binaryRuntime"]["parts"][0] = baseline["select"]
    assert lib["digest"](encode(restored)) == CANONICAL, (r.lane, case)
    return value


def check_unsupported(n, api, src, digest):
    source = src["TABLE"]
    for label, mutation, reason in (
        ("outer-reference", once(source, b"\\(method)", b"\\(outer)"), "template interpolation slot"),
        ("non-string-method", once(source, b'"record_index"', b"true"), "literal table string required"),
    ):
        files = table_args(src, mutation)
        heading = f"unsupported: {reason}"
        assert invoke(api, label, "typed-refusal", [label], files) == (heading + "\n").encode()
        for name, body in files.items():
            (n.home / name).write_bytes(body)
        p = subprocess.run([n.cue, *(n.home / name for name in files)], cwd=n.home,
                           env={"HOME": str(n.home), "PATH": "/unusable"}, input=b"",
                           capture_output=True, timeout=15, check=False)
        assert p.returncode == 2 and not p.stdout and p.stderr.decode().strip() == heading, (label, p.returncode)
        n.rows.append({"lane": "native", "case": label, "phase": "cli-refusal", "argv": list(files),
                       "inputSha256": list(map(digest, files.values())), "status": 2, "heading": heading,
                       "stdoutSha256": digest(p.stdout), "stderrSha256": digest(p.stderr)})


def replay(driver, home, pins, native, api, src, meet, lib, test):
    n = driver["Replay"](native, home / "native", {}, "native")
    checker = driver["Replay"](api, home / "api", {}, "native-api")
    lanes = [driver["Replay"](cue, home / k, {}, k) for k, cue in pins]
    encode, digest = driver["encoded"], lib["digest"]
    base = lib["expected"]()
    for tag, source, expected in mutations(src["TABLE"], lib["ROWS"], test):
        first_value = None
        for reverse in (False, True):
            case = tag + ("-reverse" if reverse else "-forward")
            files = table_args(src, source)
            a = invoke(n, case, "standalone", [], files, reverse)
            assert json.loads(a) == expected
            for r in lanes:
                b = invoke(r, case, "oracle", ["export"], files, reverse)
                assert json.loads(b) == expected
            if tag == "arbitrary":
                continue
            # The Rust test makes a fresh native call, then imports decoded
            # compact DATA, deliberately not the native pretty stdout bytes.
            b = invoke(n, case, "for-import", [], files, reverse)
            assert a == b
            wire = {"data.json": encode(json.loads(b))}
            for r in lanes:
                placed = invoke(r, case, "import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"], wire)
                got = policy(r, case, src, placed, expected, base, encode, lib, meet, reverse)
                if first_value is None:
                    first_value = got
                assert got == first_value
    check_unsupported(n, checker, src, digest)
    recovered = invoke(n, "recovery", "standalone", [], table_args(src, src["TABLE"]))
    assert json.loads(recovered) == base
    assert [r.count for r in lanes] == [80, 86] and checker.count == 2 and len(n.rows) == 17
    return n.rows + checker.rows + [row for r in lanes for row in r.rows]


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, backfill, probe, reviewed, candidate, native, api, out = (Path(p).resolve() for p in sys.argv[1:])
    assert hashlib.sha256(backfill.read_bytes()).hexdigest() == BACKFILL
    lib = runpy.run_path(str(backfill))
    digest = lib["digest"]
    assert digest(core.read_bytes()) == lib["CORE_REPLAY"]
    assert len({reviewed, candidate, api, native}) == 4 and all(p.is_file() for p in (reviewed, candidate, api, native))
    test = (root / "spec-export/tests/instruction_binary_tables.rs").read_bytes()
    assert digest(test) == lib["TEST"]
    src = {key: (root / path).read_bytes() for key, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 19 and digest(src["BRIDGE"]) == lib["BRIDGE"]
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert digest(meet) == lib["MEET"]
    driver = runpy.run_path(str(core))
    pins = (("reviewed", reviewed), ("candidate", candidate))
    with tempfile.TemporaryDirectory() as tmp:
        rows = replay(driver, Path(tmp), pins, native, api, src, meet, lib, test)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Binary effects: 80 reviewed, 86 candidate, 17 native CLI and two native API calls")


if __name__ == "__main__":
    main()
