"""Verify the exact current and historical Right Field all-left exports."""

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
    "5881449534f376f9b2448a95429489410c465856aa568612136560d71221c027",
)
PREFIX = "schema.cue bridge.cue core.cue binary-placed.cue unary.cue text.cue first.cue step.cue".split()
ORDERS = {"current": PREFIX + "module.cue operand.cue group.cue runtime.cue context.cue".split(),
          "historical": PREFIX + ["context.cue"]}
RECEIPTS = {
    "current": "cf7a88b945d961e7dc72ca55cc5b515eeadaf3ab2a1f30cfa5a3b25e968e7be7",
    "historical": "6958d50dc776b1a98228c32858c270ade86b9b3fb64e328e94bf4c5325c3cd86",
}
COMPLETE = "af396f28396c425793e3feac9a9e0ab574ce0cf317cfc579da9c1c93ae8648ff"
HISTORICAL = "9bfdeb395b3e5f09c956c544422567220180fa4d16b7710baffc3a3b14f98b58"


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def admit(role, action, argv, tools):
    require, digest = tools["require"], tools["digest"]
    require(role in ORDERS and action == "export", "unapproved Right Field backfill role or operation")
    paths = list(map(Path, argv))
    names = [p.name for p in paths]
    order = ORDERS[role]
    require(names in (order, order[::-1]) and argv == [str(Path.cwd() / n) for n in names],
            "unexpected Right Field backfill operands")
    receipt, bridge = {}, None
    for path in paths:
        require(stat.S_ISREG(path.lstat().st_mode), f"not a regular file: {path.name}")
        with path.open("rb") as stream:
            blob = stream.read(tools["LIMIT"] + 1)
        require(len(blob) <= tools["LIMIT"], f"source bytes exceed cap: {path.name}")
        receipt[path.name] = digest(blob)
        if path.name == "bridge.cue":
            bridge = blob
    require(digest(compact(receipt)) == RECEIPTS[role], "unapproved Right Field backfill fixture bytes")
    return names.index("bridge.cue"), bridge


def verify(status, stdout, stderr, tools):
    require = tools["require"]
    require(status == 0 and stdout and not stderr, "expected complete Right Field backfill")
    value = json.loads(stdout, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                       parse_constant=tools["reject_float"])
    require(tools["digest"](compact(value)) == COMPLETE, "independent all-left Right Field policy differs")


def run(args):
    oracle, projector, locks, process, legacy, claimed, role, action, *argv = args
    for path, digest in zip((locks, process, legacy), HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != digest:
                raise ValueError("changed Right Field backfill adapter helper")
    tools, child, history = (runpy.run_path(p) for p in (locks, process, legacy))
    require = tools["require"]
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    i, bridge = admit(role, action, argv, tools)
    if role == "historical":
        stage = history["historical_meet"](bridge)
        wanted = HISTORICAL
    else:
        tools["locked"](Path(projector), tools["PROJECTOR"])
        stage = runpy.run_path(projector)["closed_cases"](bridge)
        wanted = tools["MEET"]
    require(tools["digest"](stage) == wanted, "unexpected Right Field bridge projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-right-field-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        status, stdout, stderr = child["child"]([oracle, action, *argv[:i], staged.name, *argv[i + 1:]], env)
    verify(status, stdout, stderr, tools)
    sys.stdout.buffer.write(stdout)
    return status


if __name__ == "__main__":
    try:
        sys.exit(run(sys.argv[1:]))
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"Right Field backfill Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
