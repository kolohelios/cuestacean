"""Separate the exact Core full-composition refusals from positive controls."""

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
    "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e",
)
ORDER = ("schema.cue bridge.cue binary-placed.cue unary.cue text.cue module.cue first.cue step.cue "
         "right.cue operand.cue group.cue runtime.cue context.cue body.json").split()
FIXED = "c164ae162596ab9c116f0b3b6b29dab93bbbcf7ca7624b29da864d614a98425a"
BODY = {
    "root-opcode": "577aa66b1995a917f5eee48d0f09f3b44ab3243eb9ccd2380f682fb8012cef14",
    "nested-opcode": "a0ae30c8b947646aa37ceb4ac78ee454479ed12ee9d90706f12368f1420e92a3",
    "long-selector": "4d37e007cea3df112e18536991ebaa53837400346d41248fee9f7d4bf02837e1",
    "repaired-path": "013691cfecb2e2ec0b33682d3f38abdd5d19eb1c148918860eb0159d18f153d6",
    "valid-text-opcode": "5a99edfb25c0a232745673db49eb016ae6c371f1685b8ccc16326cbeae11ab26",
}
ROOT = b"cases.text: 2 errors in empty disjunction:"
NESTED = b"cases.text.args: field not allowed:"


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def admit(role, action, argv, tools):
    require, digest = tools["require"], tools["digest"]
    require(role in BODY and action == "export", "unapproved Core opcode role or operation")
    require(argv == [str(Path.cwd() / n) for n in ORDER], "unexpected Core opcode operands")
    receipt, bridge = {}, None
    for path in map(Path, argv):
        require(stat.S_ISREG(path.lstat().st_mode), f"not a regular file: {path.name}")
        with path.open("rb") as stream:
            blob = stream.read(tools["LIMIT"] + 1)
        require(len(blob) <= tools["LIMIT"], f"source bytes exceed cap: {path.name}")
        receipt[path.name] = digest(blob)
        if path.name == "bridge.cue":
            bridge = blob
    require(receipt.pop("body.json") == BODY[role], "unapproved Core opcode body")
    require(digest(compact(receipt)) == FIXED, "unapproved Core opcode fixture bytes")
    return ORDER.index("bridge.cue"), bridge


def verify(role, status, stdout, stderr, tools, recipe):
    require = tools["require"]
    if role in ("root-opcode", "nested-opcode"):
        lines = stderr.splitlines()
        require(status == 1 and not stdout and lines, "expected Core opcode full refusal")
        if role == "root-opcode":
            require(lines[0] == ROOT and recipe["ROOT_CONFLICT"].encode() in lines, "expected Core root opcode witness")
        else:
            # This is the known full-policy closedness result, not the selector
            # probe. Rust requires that independent leaf witness separately.
            require(lines[0] == NESTED and not any(line.startswith(b"cases.text.args.0.op:") for line in lines),
                    "expected the separate Core nested full refusal")
        return
    require(status == 0 and stdout and not stderr, "expected complete Core opcode control")
    policy = json.loads(stdout, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                        parse_constant=tools["reject_float"])
    want = recipe["baseline"]()["cases"]["text"]
    if role == "long-selector":
        want["args"][1]["field"] = "x" * 129
    if role == "valid-text-opcode":
        want["args"][0]["op"] = "text"
    require(compact(policy["cases"]["text"]) == compact(want), "independent Core text control differs")
    policy["cases"]["text"] = recipe["baseline"]()["cases"]["text"]
    require(tools["digest"](compact(policy)) == tools["CANONICAL"], "unaffected Core policy differs")


def run(args):
    oracle, projector, locks, process, replay, claimed, role, action, *argv = args
    for path, digest in zip((locks, process, replay), HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != digest:
                raise ValueError("changed Core opcode adapter helper")
    tools, child, recipe = (runpy.run_path(p) for p in (locks, process, replay))
    require = tools["require"]
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    i, bridge = admit(role, action, argv, tools)
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected Core opcode projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-core-opcode-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        status, stdout, stderr = child["child"]([oracle, action, *argv[:i], staged.name, *argv[i + 1:]], env)
    verify(role, status, stdout, stderr, tools, recipe)
    sys.stdout.buffer.write(stdout)
    sys.stderr.buffer.write(stderr)
    return status


if __name__ == "__main__":
    try:
        sys.exit(run(sys.argv[1:]))
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"Core opcode Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
