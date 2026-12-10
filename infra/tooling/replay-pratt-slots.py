"""Replay the Pratt Cargo materialized and live-owner omission matrices."""

import copy
import hashlib
import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

CONSUMERS = "ac2671591f1954fbc70d2c6c88e4bdcbc64a785367643d38af1924b0ff27f499"
TABLES = "6de8dd80bb9ec8907172a18b0001f2e058fda8b9a5f512a29895b4e9ff85737f"
PACKAGE = "a93d2b02de3194196c0dab5ae5d39382721fe78329dd2ffb6f5b7915fc7644c8"
COMPOSER = "4ef1cbfac884f91ec2bb21a6b4cf07336b17fb251d557888a79a3cb15e8013c7"


def refuse(p, lane, tool, case, files, reverse, path, *, closed=False, code=1):
    names = list(files)
    if reverse:
        names.reverse()
    for name in names:
        (p.home / name).write_bytes(files[name])
    flags = ["export"] if code == 1 else []
    r = subprocess.run([tool, *flags, *(p.home / name for name in names)], cwd=p.home, env=p.env,
                       capture_output=True, input=b"", timeout=12, check=False)
    lines = r.stderr.decode().splitlines()
    assert r.returncode == code and not r.stdout and lines, (lane, case, r.returncode, lines[:3])
    if closed:
        assert lines[0] == "aliases: field not allowed:" and not any("incomplete value" in line for line in lines), (case, lines[:3])
        witness = lines[0]
    elif code == 2:
        assert lines == [path], (case, lines[:3])
        witness = lines[0]
    else:
        witness = next((line for line in lines if line.startswith(path + ": incomplete value ")), None)
        assert witness, (lane, case, path, lines[:3])
    sha = lambda content: hashlib.sha256(content).hexdigest()
    p.rows.append({"lane": lane, "case": case, "argv": [*flags, *names], "reverse": reverse,
                   "status": code, "heading": lines[0], "witness": witness, "inputs": [sha(files[n]) for n in names],
                   "stdoutSha256": sha(r.stdout), "stderrSha256": sha(r.stderr)})


def expected_tables(test):
    def mapping(name):
        block, = re.findall(rb'const ' + name + rb': .*? = \[(.*?)\];', test, re.S)
        result = re.findall(rb'\("(\w+)", "(\w+)"\)', block)
        assert len(result) == 7
        return [(key.decode(), value.decode()) for key, value in result]

    def tree(field, rows, tail):
        text = lambda value: {"op": "text", "value": value}
        return {"op": "concat", "parts": [text("_frame.step()?;\n_frame."),
                 {"op": "select", "field": field, "cases": {key: text(method) for key, method in rows}}, *tail]}

    minimum, selectors = mapping(b"MINIMUM"), mapping(b"SELECTORS")
    value = {"aliases": {key: "parseMinimum" for key, _ in minimum}, "cases": {
        "selectorAction": tree("action", selectors, [{"op": "text", "value": "()?;\n"}]),
        "parseMinimum": tree("op", minimum, [{"op": "text", "value": "("}, {"op": "lower", "field": "minimum"},
                                             {"op": "text", "value": ")?;\n"}]),
    }}
    return value, tuple(("aliases", k) for k, _ in minimum) + (("cases", "selectorAction"), ("cases", "parseMinimum"))


def replay(p, pins, native, jq, source, want, slots, projection, stage, lib, owner):
    encode = lib["canonical"]
    package = {"package.cue": source[lib["PACKAGE"]]}
    blobs = [p.run("native", native, f"prepare-{name}", [], package | {"owner.cue": source[name]})
             for name in ("body.cue", "add.cue", "tables.cue")]
    body, add, tables = map(json.loads, blobs)
    assert tables == want
    composer = p.home / "compose.jq"
    composer.write_bytes(source[lib["COMPOSE"]])
    flags = ["-s", "-S", "-f", "compose.jq"]
    mixed = p.run("jq", jq, "body-add", flags, {"left.json": encode(body), "right.json": encode(add)})
    complete = p.run("jq", jq, "full-materialized", flags, {"left.json": encode(json.loads(mixed)), "right.json": encode(tables)})
    assert lib["sha"](complete) == owner["CANONICAL"]
    full = json.loads(complete)
    base = {n: source[n] for n in ("schema.cue", "bridge.cue", "selector.cue")}
    table_base = base | {n: source[n] for n in ("body.cue", "add.cue")}
    for lane, tool in pins:
        for reverse in (False, True):
            control = p.run(lane, tool, "whole-materialized", ["export"], base | {"full.json": encode(full)}, reverse=reverse)
            assert json.loads(control) == full
        materialized = [(section, name) for section in ("cases", "aliases") for name in sorted(full[section])]
        assert len(materialized) == 47
        for section, name in materialized:
            value = copy.deepcopy(full)
            del value[section][name]
            path = section + "." + name
            files = base | {"missing.json": encode(value)}
            for reverse in (False, True):
                p.run(lane, tool, "materialized-eval-" + path, ["eval"], files, reverse=reverse)
                refuse(p, lane, tool, "materialized-export-" + path, files, reverse, path)
        for omit in (None, *slots):
            files = dict(table_base)
            expected = "aliases.parseGroup"
            if omit is not None:
                section, name = omit
                expected = section + "." + name
                value = copy.deepcopy(want)
                del value[section][name]
                files["missing.json"] = encode(value)
            for reverse in (False, True):
                case = "tables-" + (expected if omit else "all")
                refuse(p, lane, tool, case + "-raw", files, reverse, expected, closed=lane == "candidate")
                if lane == "candidate":
                    partial = None
                    if omit is not None:
                        partial = stage["object_operand"](p.home / "missing.json")
                    projected = projection.render("canonical", omit="pratt-lowering-tables.cue", context=partial).encode()
                    assert len(projected) <= 65536
                    refuse(p, lane, tool, case + "-staged", {"schema.cue": files["schema.cue"], "pratt-verifier-meet.cue": projected}, reverse, expected)
    unknown = source["body.cue"].replace(b"#PrattLoweringBody:", b"#DifferentBody:", 1)
    assert unknown != source["body.cue"]
    refuse(p, "native", native, "unbound-body", package | {"owner.cue": unknown}, False,
           "unknown reference: #PrattLoweringBody", code=2)
    recovered = p.run("native", native, "body-recovery", [], package | {"owner.cue": source["body.cue"]})
    assert recovered == blobs[0]
    recovered = p.run("native", native, "tables-recovery", [],
                      {"renamed-package.cue": package["package.cue"], "renamed-tables.cue": source["tables.cue"]})
    assert recovered == blobs[2]
    assert len(p.rows) == 448


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, consumer, probe, stage, prior, slots, reviewed, candidate, native, jq, out = (Path(p).resolve() for p in sys.argv[1:])
    assert hashlib.sha256(consumer.read_bytes()).hexdigest() == CONSUMERS
    lib = runpy.run_path(str(consumer))
    assert len({reviewed, candidate, native, jq}) == 4 and all(p.is_file() for p in (reviewed, candidate, native, jq))
    for path, name in zip((probe, stage, prior), lib["LOCKS"], strict=True):
        assert lib["sha"](path.read_bytes()) == lib["LOCKS"][name]
    owner, proj, adapter = (runpy.run_path(str(p)) for p in (prior, probe, stage))
    locked = owner["locked"]
    locked(root / "spec-export/tests/pratt_policy.rs", owner["TEST"])
    test = locked(root / "spec-export/tests/pratt_tables.rs", TABLES)
    source = {k: locked(root / name, sha) for k, (name, sha) in owner["SOURCES"].items()}
    source |= {lib["PACKAGE"]: locked(root / lib["PACKAGE"], PACKAGE), lib["COMPOSE"]: locked(root / lib["COMPOSE"], COMPOSER)}
    sources = {name: source[k].decode() for k, (name, _) in owner["SOURCES"].items() if k != "schema.cue"}
    projection = proj["Projection"](sources, locked(slots, owner["SLOTS"]).decode())
    want, fields = expected_tables(test)
    with tempfile.TemporaryDirectory() as tmp:
        p = lib["Processes"](Path(tmp) / "phases")
        replay(p, (("reviewed", reviewed), ("candidate", candidate)), native, jq, source, want, fields, projection, adapter, lib, owner)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": p.rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Pratt missing slots: 210 reviewed, 230 candidate, six native and two jq calls")


if __name__ == "__main__":
    main()
