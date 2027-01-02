"""Verify only the two reviewed forward full-export counterfactuals."""

import json
import runpy
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
from subprocess import SubprocessError

HELPERS = (
    "c526e58e59ba192dabb50e7e2161e5884ad0eac124046ca3cb593be9277b3aa4",
    "f78f26f4738707f82aa071e6de18e3fd8212e9e15f0e0db2d92823b1f4ff0a0c",
)
BINARY_PARTIAL = "001c73dc1d3a6e9a66929ef8f021a77eb641f22448455f391b0e966892dff13a"
CORE_BINARY = "35922c2b5180947e90abab639599c6dd802746a8b1e24e2f1dc4d5063f30d5ea"
CORE_PARTIAL = "0ea738f68454eb163f2461eb287565543652323589cd087fdd20428c2351bd90"


def admit(role, argv, tools):
    require, locked = tools["require"], tools["locked"]
    source = dict(tools["SOURCES"])
    if role == "binary":
        source["placed.cue"] = BINARY_PARTIAL
    else:
        require(role == "core", "unapproved forward backfill role")
        bridge = {key: source.pop(key) for key in ("schema.cue", "bridge.cue")}
        del source["core.cue"], source["placed.cue"]
        source = bridge | {"binary-placed.cue": CORE_BINARY} | source | {"missing.json": CORE_PARTIAL}
    paths = list(map(Path, argv))
    require([p.name for p in paths] == list(source) and all(p.parent == Path.cwd() for p in paths),
            "unexpected forward operand order or inventory")
    data = {p.name: locked(p, source[p.name]) for p in paths}
    return data["bridge.cue"]


def verify(stdout, role, tools):
    value = json.loads(stdout, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                       parse_constant=tools["reject_float"])
    require = tools["require"]
    if role == "binary":
        require(value["cases"]["binaryRuntime"]["parts"][0].get("op") == "select", "Binary slot was not backfilled")
    else:
        require(value["cases"]["text"].get("op") == "call", "Core slot was not backfilled")
    compact = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    require(tools["digest"](compact) == tools["CANONICAL"], "complete independent policy differs")


def run(args):
    oracle, projector, locks, child, claimed, role, action, *argv = args
    for path, digest in zip((locks, child), HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != digest:
                raise ValueError("changed adapter helper")
    tools, process = (runpy.run_path(p) for p in (locks, child))
    require = tools["require"]
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    require(action == "export", "unapproved operation")
    bridge = admit(role, argv, tools)
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected bridge projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-backfill-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        status, stdout, stderr = process["child"]([oracle, "export", argv[0], staged.name, *argv[2:]], env)
    require(status == 0 and stdout and not stderr, "expected successful forward backfill export")
    verify(stdout, role, tools)
    sys.stdout.buffer.write(stdout)


if __name__ == "__main__":
    try:
        run(sys.argv[1:])
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"forward backfill Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
