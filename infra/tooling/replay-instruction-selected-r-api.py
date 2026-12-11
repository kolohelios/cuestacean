"""Use actual owner-first Rust API bytes in the selected Right Operand replay."""

import json
import re
import runpy
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

OWNERS = "28c7d33d1ec998f5dc7f6dc0b61e046ef46bb5e00f5c3b3a3bb63505545654c5"
PROJECTION = "f5fe2d07213e8288a0d634c42a87cfbda9b7e98f1bd3018f0086a0f856cea75a"


def sha(data):
    return sha256(data).hexdigest()


def materialize(driver, owners, native, api, home, src):
    cli = driver["Replay"](native, home / "cli", {}, "native")
    library = driver["Replay"](api, home / "api", {}, "native-api")
    right = {"right-native.cue": src["RIGHT"], "right-root.cue": src["RIGHT_ROOT"]}
    data = library.run("materialize", "Right", [], list(right), overrides=right)
    assert len(data) == 23 and json.loads(data) == {"field": "right"}
    assert cli.run("materialize", "Right", [], list(right), overrides=right) == data
    inputs = {"unprivileged-a.cue": src["OPERAND"],
              "unrelated-b.cue": src["ROOT"] + b"\n#InstructionRightField: " + data}
    whole = library.run("materialize", "RightOperand", [], list(inputs), overrides=inputs)
    assert len(whole) == 120 and json.loads(whole) == owners["wrapper"]("right")
    for reverse in (False, True):
        order = "reverse" if reverse else "forward"
        argv = list(inputs)[::(-1 if reverse else 1)]
        assert cli.run(f"materialize-{order}", "RightOperand", [], argv, overrides=inputs) == whole
    return cli.rows, library.rows, whole


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, owners, core, tables, probe, reviewed, candidate, native, api, output = (Path(v).resolve() for v in sys.argv[1:])
    tools = {reviewed, candidate, native, api}
    assert len(tools) == 4 and all(p.is_file() for p in tools)
    assert sha(owners.read_bytes()) == OWNERS and sha(probe.read_bytes()) == PROJECTION
    owners = runpy.run_path(str(owners))
    assert sha(core.read_bytes()) == owners["CORE"] and sha(tables.read_bytes()) == owners["TABLES"]
    name, count, locked = owners["TESTS"]["right-operand"]
    test = (root / "spec-export/tests" / name).read_bytes()
    assert sha(test) == locked
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == count and sha(src["BRIDGE"]) == owners["BRIDGE"]
    src["OPERAND"] = src.pop("OWNER")
    inventory = test.decode().split("const SITES:", 1)[1].split("fn wrap", 1)[0]
    sites = tuple(tuple(p.split("/")[1:]) for p in re.findall(r'"(/cases/[^"\n]+)"', inventory))
    assert len(sites) == len(set(sites)) == 9 and ("cases", "sum", "args", "1") in sites
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert sha(meet) == owners["MEET"]
    driver = runpy.run_path(str(core))
    expected = runpy.run_path(str(tables))["expected"]()
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        cli, library, data = materialize(driver, owners, native, api, home, src)
        rows = []
        placed = []
        for lane, pin in (("reviewed", reviewed), ("candidate", candidate)):
            # Pass the API result, not either CLI result or imported Go stdout.
            observed, by_order = owners["replay"](driver, lane, pin, home / lane, src, meet, expected, sites, data)
            imports = [r for r in observed if r["phase"] == "RightOperand-import"]
            assert [r["case"] for r in imports] == ["select-forward", "select-reverse"]
            assert all(r["inputSha256"] == [sha(data)] for r in imports)
            rows.extend(observed)
            placed.extend(by_order.values())
    assert len(placed) == 4 and len(set(placed)) == 1
    with output.open("x", encoding="utf-8") as stream:
        json.dump({"observations": cli + library + rows, "selectedOperandSha256": sha(placed[0])},
                  stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Selected R API replay: 92 reviewed, 100 candidate, three CLI and two API calls")


if __name__ == "__main__":
    main()
