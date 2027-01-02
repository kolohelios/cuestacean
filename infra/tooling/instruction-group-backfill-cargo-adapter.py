"""Check the exact Group backfills and prepare the distinct repaired shell."""

import json
import runpy
import stat
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
from subprocess import SubprocessError

HELPERS = (
    "c526e58e59ba192dabb50e7e2161e5884ad0eac124046ca3cb593be9277b3aa4",
    "f78f26f4738707f82aa071e6de18e3fd8212e9e15f0e0db2d92823b1f4ff0a0c",
)
INPUTS = {
    "baseline": "d8e9f07ccdf9cb9760899208f46f94fcc21dfadc57186a9e78993bf2574585ce",
    "bypass-op": "553a63ed91c1d9a10d15e3d611b6e56b649122c32ba3d2cae2c470df12ea91fb",
    "bypass-group": "e833ecd599b32f57940b89a4bb324196d1be743cb33011f924e36724bdd46b81",
    "bypass-right": "148db4b292e6ac4d4c87239cc77f786ad9fbfc8e312bff89c48dcd1acafaa2da",
    "bypass-operand": "937c6df695423b134a2212a3aaaf47c4379d8f42b6457c35bb7764efea576e2a",
    "wrong-op": "f959ff37b0e7f8db7a48333acc394c9b14fe653650f3493f64c22b93eab8d8ff",
    "recovery": "d8e9f07ccdf9cb9760899208f46f94fcc21dfadc57186a9e78993bf2574585ce",
    "shell-preparation": "2073a9e2d8fbe1cec5b812ae49b83fdb7060f3014f34d650d26df7413473446b",
    "shell-tuple": "2073a9e2d8fbe1cec5b812ae49b83fdb7060f3014f34d650d26df7413473446b",
}
PREFIX = "schema.cue bridge.cue core.cue binary-placed.cue unary.cue".split()
OWNERS = ["right.cue", "operand.cue", "group.cue"]
SKIP = {"bypass-group": "group.cue", "bypass-right": "right.cue", "bypass-operand": "operand.cue"}
HEADING = b"#InstructionLowering.cases.sum: 2 errors in empty disjunction:"
LEAF = b'cases.sum.op: conflicting values "call" and "unknownGroupOpcode":'
ALL_LEFT = "af396f28396c425793e3feac9a9e0ab574ce0cf317cfc579da9c1c93ae8648ff"


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def admit(role, action, argv, tools):
    require, digest = tools["require"], tools["digest"]
    require(role in INPUTS and action == ("prepare-shell" if role == "shell-tuple" else "export"),
            "unapproved Group backfill role or operation")
    cursors = "text.cue first.cue step.cue".split()
    providers = [n for n in OWNERS if n != SKIP.get(role)]
    middle = ["module.cue", *cursors, *providers] if role == "shell-tuple" else [*cursors, *providers, "module.cue"]
    order = PREFIX + middle + ["runtime.cue", "context.cue"]
    paths = list(map(Path, argv))
    names = [p.name for p in paths]
    require((names == order or (role not in ("baseline", "shell-preparation", "shell-tuple") and names == order[::-1]))
            and argv == [str(Path.cwd() / n) for n in names], "unexpected Group backfill operands")
    receipt, bridge = {}, None
    for path in paths:
        require(stat.S_ISREG(path.lstat().st_mode), f"not a regular file: {path.name}")
        with path.open("rb") as stream:
            blob = stream.read(tools["LIMIT"] + 1)
        require(len(blob) <= tools["LIMIT"], f"source bytes exceed cap: {path.name}")
        receipt[path.name] = digest(blob)
        if path.name == "bridge.cue":
            bridge = blob
    require(digest(compact(receipt)) == INPUTS[role], "unapproved Group backfill fixture bytes")
    return names.index("bridge.cue"), bridge


def verify(role, status, stdout, stderr, tools):
    require = tools["require"]
    if role == "wrong-op":
        lines = stderr.splitlines()
        require(status == 1 and not stdout and lines and lines[0] == HEADING and lines.count(LEAF) == 1,
                "expected Group full opcode heading and leaf")
    else:
        require(status == 0 and stdout and not stderr, "expected complete Group backfill policy")
        value = json.loads(stdout, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                           parse_constant=tools["reject_float"])
        wanted = ALL_LEFT if role in ("bypass-right", "bypass-operand") else tools["CANONICAL"]
        require(tools["digest"](compact(value)) == wanted, "complete Group backfill policy differs")


def run(args):
    oracle, projector, locks, process, claimed, role, action, *argv = args
    for path, digest in zip((locks, process), HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != digest:
                raise ValueError("changed Group backfill adapter helper")
    tools, child = (runpy.run_path(p) for p in (locks, process))
    require = tools["require"]
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    i, bridge = admit(role, action, argv, tools)
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected Group backfill bridge projection")
    if action == "prepare-shell":
        sys.stdout.buffer.write(stage)
        return 0
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-group-backfill-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        status, stdout, stderr = child["child"]([oracle, action, *argv[:i], staged.name, *argv[i + 1:]], env)
    verify(role, status, stdout, stderr, tools)
    sys.stdout.buffer.write(stdout)
    sys.stderr.buffer.write(stderr)
    return status


if __name__ == "__main__":
    try:
        sys.exit(run(sys.argv[1:]))
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"Group backfill Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
