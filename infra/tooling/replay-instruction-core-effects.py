"""Check the four lexical Core source effects in the original policy routes."""

import copy
import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

CORE_IMPORT = "d0b871cad33b1d9e97a5988c29e8b7b91fc25a69430ea137959dd1a84f3c21c8"
EFFECTS = "e334698ae733cad5f06593f34a8de1d8f3a4f0d50366aee2bf4b11f8a5120a31"
BACKFILL = "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161"
SOURCE = "49a4cbc4d9af15654969fa2288c9d847b35fa8856742b8156b4a98b4f3886a7b"


def variants(source, baseline):
    # Independent use sites in the 16-case contract, not extracted from a producer.
    calls = ("text", "list", "record", "recordExpression", "listExpression", "field", "conjunction")
    arg = lambda case, i: (case, "args", i)
    evaluate_args = ("evaluate", "args", 0, "value", "args")
    node = (*(arg(k, 0) + ("value",) for k in (*calls, "slice")), (*evaluate_args, 0, "value"))
    field = (*(arg(k, 1) + ("field",) for k in calls), (*evaluate_args, 1, "field"))
    context = (*(arg(k, 2) + ("value",) for k in ("recordExpression", "listExpression", "conjunction")),
               (*arg("evaluate", 1), "value"), (*arg("slice", 4), "value"))
    wrapped = (("listSlice", "parts", 1, "args", 0, "value", "value", "field"),)
    assert tuple(map(len, (node, field, context, wrapped))) == (9, 8, 5, 1)
    for label, member, old, new, paths, occurrences in (
        ("node", "value", "node", "changed_node", node, 1),
        ("field", "field", "field", "changed_field", field, 1),
        ("context", "value", "_context", "changed_context", context, 1),
        ("wrapped-value", "field", "value", "changed_value", wrapped, 2),
    ):
        before = f'{member}: "{old}"'.encode()
        after = f'{member}: "{new}"'.encode()
        assert source.count(before) == occurrences and after not in source
        mutation = source.replace(before, after, 1)
        assert mutation.replace(after, before, 1) == source
        if label == "wrapped-value":
            assert mutation.count(b'{op: "boolean", field: "value"}') == 1
        value = copy.deepcopy(baseline)
        for path in paths:
            parent = value["cases"]
            for segment in path[:-1]:
                parent = parent[segment]
            assert parent[path[-1]] == old, (label, path)
            parent[path[-1]] = new
        assert value != baseline
        yield label, mutation, value


def replay(driver, home, pins, api, src, meet, tables, effects, shared):
    invoke, digest, encoded = effects["invoke"], tables["digest"], driver["encoded"]
    base, tab = driver["baseline"](), tables["expected"]()
    assert len(base["cases"]) == 16
    lanes = [driver["Replay"](cue, home / lane, {}, lane) for lane, cue in pins]
    binaries = {}
    for r in lanes:
        raw = invoke(r, "setup", "Binary-produce", ["export"], {"package.cue": src["PACKAGE"], "binary.cue": src["BINARY"]})
        assert json.loads(raw) == tab
        binaries[r.lane] = invoke(r, "setup", "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                                  {"binary.json": raw})
    n = driver["Replay"](api, home / "api", {}, "native-api")
    for label, source, expected in variants(src["CORE"], base):
        native = invoke(n, label, "Core-produce", ["export"], {"package.cue": src["PACKAGE"], "ordinary.cue": source})
        assert json.loads(native) == expected
        prior = None
        for r in lanes:
            for route, reverse, body in (("native-forward", False, {"body.json": native}),
                                          ("live-reverse", True, {"body.cue": source})):
                tag = f"{label}-{route}"
                value = shared["policy"](r, invoke, tag, body, src["SELECTOR"], reverse, src,
                                         binaries[r.lane], expected, tab, tables, meet)
                assert all(value["cases"][k] == tree for k, tree in expected["cases"].items())
                restored = copy.deepcopy(value)
                restored["cases"].update(base["cases"])
                assert digest(encoded(restored)) == effects["CANONICAL"], (r.lane, tag)
                if prior is None:
                    prior = value
                assert prior == value, (r.lane, tag)
    assert n.count == 4 and [r.count for r in lanes] == [90, 98]
    return n.rows + [row for r in lanes for row in r.rows]


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, effects, comparison, probe, reviewed, candidate, api, out = (Path(p).resolve() for p in sys.argv[1:])
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    assert (digest(tables), digest(effects), digest(comparison)) == (BACKFILL, EFFECTS, CORE_IMPORT)
    lib = runpy.run_path(str(tables))
    shared = runpy.run_path(str(comparison))
    assert digest(core) == lib["CORE_REPLAY"]
    assert len({reviewed, candidate, api}) == 3 and all(p.is_file() for p in (reviewed, candidate, api))
    test = (root / "spec-export/tests/instruction_core_cases.rs").read_bytes()
    assert lib["digest"](test) == shared["TEST"]
    src = {k: (root / path).read_bytes() for k, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 19 and lib["digest"](src["BRIDGE"]) == lib["BRIDGE"] and lib["digest"](src["CORE"]) == SOURCE
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert lib["digest"](meet) == lib["MEET"]
    driver = runpy.run_path(str(core))
    pins = (("reviewed", reviewed), ("candidate", candidate))
    with tempfile.TemporaryDirectory() as tmp:
        rows = replay(driver, Path(tmp), pins, api, src, meet, lib, runpy.run_path(str(effects)), shared)
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Core effects: 90 reviewed, 98 candidate and four native API calls")


if __name__ == "__main__":
    main()
