"""Keep the original selector and optional context as separate Pratt operands."""

import copy
import itertools
import json
import runpy
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

CONSUMER = "ac2671591f1954fbc70d2c6c88e4bdcbc64a785367643d38af1924b0ff27f499"
SLOTS = "75f3d4a11ceb88bbf32372f3de629e5859bab5cc7666f328ceff8afb9d719b6a"


def sha(data):
    return sha256(data).hexdigest()


def named_definition(basis, probe):
    root = basis.rsplit("\n", 2)[1] + "\n"
    assert root.startswith("#ProbeBridge & ")
    # Name exactly the meet the existing stage embedded at the root.
    named = (basis.removesuffix(root) + "#PrattLowering: " + root).encode()
    assert len(named) <= probe["LIMIT"]
    return named


def whole(p, jq, probe, data, kind):
    value = json.loads(data)
    add = value["cases"]["add"]
    assert (add == {"op": "lower", "field": "left"}) if kind == "no-increment" else add["op"] == "concat"
    normalized = subprocess.run([jq, "-S", "."], cwd=p.home, env=p.env, input=data,
                                capture_output=True, timeout=10, check=True)
    assert not normalized.stderr and sha(normalized.stdout) == probe["POLICY_RECEIPTS"][kind][1]


def compare(p, src, projection, probe, stager, jq, pins, name, table_data):
    schema = {"schema.cue": src["schema.cue"]}
    selector = {"selector.cue": src["selector.cue"]}
    owner_files = {"body.cue": src["body.cue"], "add.cue": src["add.cue"], name: table_data}
    original = schema | {"bridge.cue": src["bridge.cue"]} | selector | owner_files
    variant = {}
    if name.endswith(".json"):
        (p.home / name).write_bytes(table_data)
        variant = {"omit": probe["TABLES"], "context": stager["object_operand"](p.home / name)}
    named = named_definition(projection.render("canonical", **variant), probe)
    for forced, reverse in itertools.product((False, True), repeat=2):
        kind = "no-increment" if forced else "canonical"
        context = {"context.cue": src["context.cue"]} if forced else {}
        folded = projection.render(kind, **variant).encode()
        stages = (
            ("raw", original | context),
            ("folded-selector", schema | {"pratt-verifier-meet.cue": folded}),
            ("separate-selector", schema | {"pratt-verifier-definition.cue": named} | selector | context),
        )
        for role, tool in pins:
            for form, operands in stages:
                refusal = "aliases: field not allowed:" if (role, form) == ("candidate", "raw") else None
                out = p.run(role, tool, f"{name}/{kind}/{form}", ["export"], operands, reverse=reverse, refusal=refusal)
                if refusal:
                    continue
                whole(p, jq, probe, out, kind)
    return sha(named)


def renamed(p, src, projection, probe, derived, slotlib, pins, package, api, cli, jq):
    body = src["body.cue"]
    renamed_body = body
    for before, after in ((b"#PrattLoweringBody", b"#OtherBody"), (b"let L", b"let LeftLeaf"),
                          (b"let R", b"let RightLeaf"), (b"[L,", b"[LeftLeaf,"), (b", R]", b", RightLeaf]")):
        assert before in renamed_body
        renamed_body = renamed_body.replace(before, after)
    native = {"package.cue": package, "owner.cue": renamed_body}
    actual = p.run("native-api", api, "renamed-Body", [], native)
    assert sha(derived["canonical"](json.loads(actual))) == slotlib["BODY"]
    for reverse in (False, True):
        assert p.run("native-cli", cli, "renamed-Body", [], native, reverse=reverse) == actual
    named = named_definition(derived["renamed_projection"](probe, projection, body.decode(), renamed_body.decode()), probe)
    schema = {"schema.cue": src["schema.cue"]}
    selector = {"selector.cue": src["selector.cue"]}
    raw = schema | {"bridge.cue": src["bridge.cue"]} | selector | {"renamed-body.cue": renamed_body,
                                                             "add.cue": src["add.cue"], "tables.cue": src["tables.cue"]}
    staged = schema | {"pratt-verifier-definition.cue": named} | selector
    for (role, tool), reverse in itertools.product(pins, (False, True)):
        refusal = "aliases: field not allowed:" if role == "candidate" else None
        out = p.run(role, tool, "renamed/raw", ["export"], raw, reverse=reverse, refusal=refusal)
        if not refusal:
            whole(p, jq, probe, out, "canonical")
        out = p.run(role, tool, "renamed/separate-selector", ["export"], staged, reverse=reverse)
        whole(p, jq, probe, out, "canonical")
    return sha(named)


def omissions(p, src, projection, probe, stager, derived, slotlib, table_test, pins, actual):
    schema = {"schema.cue": src["schema.cue"]}
    selector = {"selector.cue": src["selector.cue"]}
    raw = schema | {"bridge.cue": src["bridge.cue"]} | selector
    want, fields = slotlib["expected_tables"](table_test)
    assert json.loads(actual) == want and len(fields) == len(set(fields)) == 9
    owners = {n: src[n] for n in ("body.cue", "add.cue", "tables.cue")}

    def check(label, files, expected, **variant):
        named = named_definition(projection.render("canonical", **variant), probe)
        staged = schema | {"pratt-verifier-definition.cue": named} | selector
        for (role, tool), reverse in itertools.product(pins, (False, True)):
            closed = role == "candidate" and label != "whole-body.cue"
            slotlib["refuse"](p, role, tool, f"{label}/raw", files, reverse, expected, closed=closed)
            slotlib["refuse"](p, role, tool, f"{label}/separate-selector", staged, reverse, expected)
            assert p.rows[-1]["heading"].startswith(expected + ": incomplete value ")

    for name, owner, expected in zip(owners, probe["OWNERS"],
                                     ("cases.action", "cases.add", "aliases.parseGroup"), strict=True):
        check("whole-" + name, raw | {k: v for k, v in owners.items() if k != name}, expected, omit=owner)
    table_base = raw | {n: owners[n] for n in ("body.cue", "add.cue")}
    for field in (None, *fields):
        if field is None:
            check("tables-absent", table_base, "aliases.parseGroup", omit=probe["TABLES"])
            continue
        section, name = field
        partial = copy.deepcopy(want)
        del partial[section][name]
        data = derived["canonical"](partial)
        (p.home / "missing.json").write_bytes(data)
        context = stager["object_operand"](p.home / "missing.json")
        path = f"{section}.{name}"
        check("tables-" + path, table_base | {"missing.json": data}, path, omit=probe["TABLES"], context=context)


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, derived, probe, stage, prior, slotlib, slots, reviewed, candidate, cli, api, jq, output = (
        Path(a).resolve() for a in sys.argv[1:])
    tools = {reviewed, candidate, cli, api, jq}
    assert len(tools) == 5 and all(p.is_file() for p in tools)
    assert sha(derived.read_bytes()) == CONSUMER and sha(slotlib.read_bytes()) == SLOTS
    derived, slotlib = (runpy.run_path(str(p)) for p in (derived, slotlib))
    for path, role in zip((probe, stage, prior), derived["LOCKS"], strict=True):
        assert sha(path.read_bytes()) == derived["LOCKS"][role]
    probe, stage, prior = (runpy.run_path(str(p)) for p in (probe, stage, prior))
    locked = prior["locked"]
    locked(root / "spec-export/tests/pratt_policy.rs", prior["TEST"])
    table_test = locked(root / "spec-export/tests/pratt_tables.rs", slotlib["TABLES"])
    src = {n: locked(root / path, digest) for n, (path, digest) in prior["SOURCES"].items()}
    force = derived["FORCED"]
    src["context.cue"] = locked(root / force, stage["LOCKED_SOURCE"][Path(force).name])
    owners = {path: src[n].decode() for n, (path, _) in prior["SOURCES"].items() if n != "schema.cue"}
    owners[force] = src["context.cue"].decode()
    projection = probe["Projection"](owners, locked(slots, prior["SLOTS"]).decode())
    with tempfile.TemporaryDirectory() as temp:
        p = derived["Processes"](Path(temp) / "context-operands")
        package = locked(root / derived["PACKAGE"], "a93d2b02de3194196c0dab5ae5d39382721fe78329dd2ffb6f5b7915fc7644c8")
        tables = {"package.cue": package, "owner.cue": src["tables.cue"]}
        actual = p.run("native-api", api, "Tables", [], tables)
        assert len(actual) == 2779 and sha(actual) == "025e97e6342c61d8a20f69a35d9bb15869b2690b243fee74cc49de3252f4001c"
        for reverse in (False, True):
            assert p.run("native-cli", cli, "Tables", [], tables, reverse=reverse) == actual
        pins = (("reviewed", reviewed), ("candidate", candidate))
        staged = {name: compare(p, src, projection, probe, stage, jq, pins, name, data)
                  for name, data in (("tables.cue", src["tables.cue"]), ("raw-tables.cue", src["tables.cue"]),
                                     ("native-tables.json", actual))}
        assert len(p.rows) == 75 and staged["tables.cue"] == staged["raw-tables.cue"]
        staged["renamed-body.cue"] = renamed(p, src, projection, probe, derived, slotlib, pins, package, api, cli, jq)
        omissions(p, src, projection, probe, stage, derived, slotlib, table_test, pins, actual)
    assert len(p.rows) == 190
    with output.open("x", encoding="utf-8") as stream:
        json.dump({"observations": p.rows, "definitionSha256": staged}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Pratt context operand replay: 184 Go exports, four CLI and two API calls")


if __name__ == "__main__":
    main()
