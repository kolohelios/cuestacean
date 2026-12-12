"""Keep the original selector and optional context as separate Pratt operands."""

import itertools
import json
import runpy
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

CONSUMER = "ac2671591f1954fbc70d2c6c88e4bdcbc64a785367643d38af1924b0ff27f499"


def sha(data):
    return sha256(data).hexdigest()


def compare(p, src, projection, probe, stager, jq, pins, name, table_data):
    schema = {"schema.cue": src["schema.cue"]}
    selector = {"selector.cue": src["selector.cue"]}
    owner_files = {"body.cue": src["body.cue"], "add.cue": src["add.cue"], name: table_data}
    original = schema | {"bridge.cue": src["bridge.cue"]} | selector | owner_files
    variant = {}
    if name.endswith(".json"):
        (p.home / name).write_bytes(table_data)
        variant = {"omit": probe["TABLES"], "context": stager["object_operand"](p.home / name)}
    basis = projection.render("canonical", **variant)
    root = basis.rsplit("\n", 2)[1] + "\n"
    assert root.startswith("#ProbeBridge & RawBody & RawAdd & ")
    # Use the same meet as the existing stage, but name it instead of splicing
    # the selector. The two original selectors now reference that definition.
    named = (basis.removesuffix(root) + "#PrattLowering: " + root).encode()
    assert len(named) <= probe["LIMIT"]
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
                value = json.loads(out)
                add = value["cases"]["add"]
                assert (add == {"op": "lower", "field": "left"}) if forced else add["op"] == "concat"
                normalized = subprocess.run([jq, "-S", "."], cwd=p.home, env=p.env, input=out,
                                            capture_output=True, timeout=10, check=True)
                assert not normalized.stderr and sha(normalized.stdout) == probe["POLICY_RECEIPTS"][kind][1]
    return sha(named)


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, derived, probe, stage, prior, slots, reviewed, candidate, cli, api, jq, output = (
        Path(a).resolve() for a in sys.argv[1:])
    tools = {reviewed, candidate, cli, api, jq}
    assert len(tools) == 5 and all(p.is_file() for p in tools)
    assert sha(derived.read_bytes()) == CONSUMER
    derived = runpy.run_path(str(derived))
    for path, role in zip((probe, stage, prior), derived["LOCKS"], strict=True):
        assert sha(path.read_bytes()) == derived["LOCKS"][role]
    probe, stage, prior = (runpy.run_path(str(p)) for p in (probe, stage, prior))
    locked = prior["locked"]
    locked(root / "spec-export/tests/pratt_policy.rs", prior["TEST"])
    locked(root / "spec-export/tests/pratt_tables.rs", "6de8dd80bb9ec8907172a18b0001f2e058fda8b9a5f512a29895b4e9ff85737f")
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
    with output.open("x", encoding="utf-8") as stream:
        json.dump({"observations": p.rows, "definitionSha256": staged}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Pratt context operand replay: 72 Go exports, two CLI and one API call")


if __name__ == "__main__":
    main()
