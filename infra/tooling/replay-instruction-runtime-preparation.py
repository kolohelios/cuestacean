"""Replay the native Runtime preparation ledger and its two Go consumers."""

import hashlib
import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

RUNTIME_NATIVE = "8212cf696ed3eeb189e429408e626fe5da76b5b11dcaf3384e996bb2f053bf3b"
OWNER = "2a48e9963ecbeeaf9475f2357533c9414fc6fc0f5543ff43a9e96b464e866f82"
ROOT = "1e628baf18c662bc621b33815d567254ba0d32c2a5064aca1ef901f5b926172c"


def inventory(value):
    if isinstance(value, dict):
        own, children = (1, len(value), 0), value.values()
    elif isinstance(value, list):
        own, children = (1, 0, len(value)), value
    else:
        assert isinstance(value, str)
        return (1, 0, 0)
    return tuple(map(sum, zip(own, *(inventory(child) for child in children), strict=True)))


def native_checks(api, cli, src, expected, digest):
    table, operand, group, runtime = expected
    right = {"field": "right"}

    def pair(r, phase, a, b, *, reverse=False, mode=None):
        files = {"unrelated-owner.cue": a, "other-input.cue": b}
        names = list(files)
        if reverse:
            names.reverse()
        if mode != "combined-source":
            assert sum(map(len, files.values())) <= 65536
        out = r.run("preparation", phase, [mode] if mode else [], names, overrides=files)
        assert len(out) <= 65536
        return out

    def stage(label, owner, adapter, value, *, package_first=False):
        data = pair(api, label, owner, adapter, reverse=package_first, mode="export")
        assert json.loads(data) == value
        assert pair(cli, label, owner, adapter) == data
        return data

    right_data = stage("Right", src["RIGHT"], src["RIGHT_ROOT"], right)
    r_data = stage("R", src["OPERAND"], src["OPERAND_ROOT"] + b"\n#InstructionRightField: " + right_data, operand)
    g_data = stage("Group", src["GROUP"], src["GROUP_ROOT"] + b"\n#InstructionRightOperand: " + r_data, group)
    b_data = stage("Binary", src["BINARY"], src["PACKAGE"], table, package_first=True)
    adapter = (src["ROOT"] + b"\n#InstructionBinaryTables: " + b_data
               + b"\n#InstructionOperandCases: " + g_data + b"\n#InstructionRightOperand: " + r_data)
    owner = src["OWNER"]
    sources = ("OWNER", "ROOT", "RIGHT", "RIGHT_ROOT", "OPERAND", "OPERAND_ROOT",
               "GROUP", "GROUP_ROOT", "BINARY", "PACKAGE")
    assert all(len(x) <= 65536 for x in (*(src[k] for k in sources), b_data, g_data, r_data, adapter))
    assert len(owner) + len(adapter) <= 65536

    inventories = tuple(inventory(json.loads(blob)) for blob in (b_data, g_data, r_data))
    assert inventories == ((50, 49, 0), (162, 142, 19), (7, 6, 0))
    # Fixed owner: struct, L projection, R ref, concat tag, parts list, table
    # projection, three text records (three nodes each), and two lexical uses.
    owner_nodes = 6 + 3 * 3 + 2
    arena = sum(x[0] for x in inventories) + owner_nodes + 1  # companion root ref
    fields = inventories[0][1] + inventories[1][1]
    items = inventories[0][2] + inventories[1][2]
    preparation = 1 + arena + 2 * 4 + 2 * fields + items
    assert (owner_nodes, arena, preparation) == (17, 237, 647)
    data = {}
    for reverse in (False, True):
        order = "reverse" if reverse else "forward"
        checked = pair(api, "work-" + order, owner, adapter, reverse=reverse, mode="work")
        assert json.loads(checked) == runtime
        assert pair(cli, "work-" + order, owner, adapter, reverse=reverse) == checked
        data[order] = checked
    assert data["forward"] == data["reverse"]
    padded = adapter + b" " * (65537 - len(owner) - len(adapter))
    assert len(padded) <= 65536 and len(owner) + len(padded) == 65537
    assert pair(api, "combined-source", owner, padded, mode="combined-source") == b"source bytes\n"

    files = {"unrelated-owner.cue": owner, "other-input.cue": padded}
    for name, blob in files.items():
        (cli.home / name).write_bytes(blob)
    out = subprocess.run([cli.cue, *(cli.home / n for n in files)], cwd=cli.home,
                         env={"HOME": str(cli.home), "PATH": "/unusable"}, input=b"",
                         capture_output=True, timeout=15, check=False)
    assert out.returncode == 2 and not out.stdout and out.stderr.strip() == b"resource limit: source bytes"
    cli.rows.append({"lane": "native", "case": "preparation", "phase": "combined-source", "argv": list(files),
                     "inputSha256": list(map(digest, files.values())), "status": 2,
                     "stdoutSha256": digest(out.stdout), "stderrSha256": digest(out.stderr),
                     "heading": out.stderr.decode().strip()})
    assert pair(api, "post-bound-recovery", owner, adapter, mode="export") == data["forward"]
    fresh = pair(api, "Runtime-for-import", owner, adapter, mode="export")
    fresh_right = pair(api, "Right-for-import", src["RIGHT"], src["RIGHT_ROOT"], mode="export")
    assert (fresh, fresh_right) == (data["forward"], right_data)
    assert api.count == 10 and cli.count == 6 and len(cli.rows) == 7
    ledger = {"inventories": dict(zip(("Binary", "Group", "R"), inventories, strict=True)),
              "ownerNodes": owner_nodes, "arenaNodes": arena, "preparation": preparation,
              "apiRefusalAllowance": preparation - 1, "recoveryAllowance": 4096,
              "ownerBytes": len(owner), "adapterBytes": len(adapter), "oversizedAdapterBytes": len(padded),
              "combinedNegativeBytes": len(owner) + len(padded)}
    return (b_data, r_data, g_data, fresh, fresh_right), ledger


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, owners, group, runtime, probe, reviewed, candidate, cli, api, out = (
        Path(p).resolve() for p in sys.argv[1:]
    )
    assert hashlib.sha256(runtime.read_bytes()).hexdigest() == RUNTIME_NATIVE
    lib = runpy.run_path(str(runtime))
    assert hashlib.sha256(group.read_bytes()).hexdigest() == lib["GROUP_NATIVE"]
    shared = runpy.run_path(str(group))
    digest = shared["sha"]
    assert len({reviewed, candidate, api, cli}) == 4 and all(p.is_file() for p in (reviewed, candidate, api, cli))
    assert tuple(digest(p.read_bytes()) for p in (core, tables, owners)) == shared["LOCKS"]
    test = (root / "spec-export/tests/instruction_binary_runtime_native.rs").read_bytes()
    assert digest(test) == lib["TEST"]
    src = {key: (root / path).read_bytes() for key, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 21 and digest(src["BRIDGE"]) == shared["BRIDGE"]
    assert digest(src["OWNER"]) == OWNER and digest(src["ROOT"]) == ROOT
    meet = runpy.run_path(str(probe))["closed_cases"](src["BRIDGE"])
    assert digest(meet) == shared["MEET"]
    driver = runpy.run_path(str(core))
    table = runpy.run_path(str(tables))["expected"]()
    checks = runpy.run_path(str(owners))
    wrap = checks["wrapper"]
    expected = (table, wrap("right"), shared["expected"](checks, "left", "right"),
                lib["runtime_tree"](table, "left", "right", "(", wrap))
    rows = []
    values = []
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        native = driver["Replay"](cli, home / "cli", {}, "native")
        library = driver["Replay"](api, home / "api", {}, "native-api")
        data, ledger = native_checks(library, native, src, expected, digest)
        rows.extend(library.rows + native.rows)
        for lane, tool in (("reviewed", reviewed), ("candidate", candidate)):
            r = driver["Replay"](tool, home / lane, {}, lane)
            placed = lib["placed"](r, "preparation", data)
            live = dict(zip(lib["NAMES"], (placed["binary.cue"], src["OPERAND"], src["GROUP"], src["OWNER"], src["RIGHT"]), strict=True))
            a = lib["policy"](r, src, meet, shared, "live-forward", live, False, expected)
            b = lib["policy"](r, src, meet, shared, "placed-reverse", placed, True, expected)
            assert a == b and digest(driver["encoded"](a)) == shared["CANONICAL"]
            assert b["cases"]["binaryRuntime"] == expected[3] and b["cases"]["sum"] == expected[2]["cases"]["sum"]
            assert r.count == (29 if lane == "candidate" else 27)
            rows.extend(r.rows)
            values.append(a)
    assert values[0] == values[1]
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": rows, "ledger": ledger}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Runtime preparation: 27 reviewed, 29 candidate, seven native CLI and ten native API processes")


if __name__ == "__main__":
    main()
