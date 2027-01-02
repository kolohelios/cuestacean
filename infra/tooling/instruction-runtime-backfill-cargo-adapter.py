"""Bound the distinct Runtime backfill modes and restored shell projection."""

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
    "natural": "137e305796183d919a22eaa8e3ecabc04c36ce6c7ef2ab6c9d0c744656e28cfd",
    "runtime-op-bypass": "5d7ce51c4236baab7bba4a331adff3fcf5b59ce469d71fae78e14c3018fe4009",
    "absent-runtime-bypass": "eb9583162bd16343e435497c85f2b84f15c44ea66ec86ce665c71f7a86644bb6",
    "MissingRight-bypass": "ed7da2d9db4e7ba19c25f3fc4b9a7a52948ee5c6bc5f031e5a595844dbfa76e9",
    "missing-r-field-only": "bab240eea9219542b84929b5744ae38abadd98699c3130b6257ea744b75b2495",
    "MissingR-bypass": "910b53d7850d57f1d00c0ef3ef32efe919253c3bb185c2906c93dc9da1166a7a",
    "MissingGroup-bypass": "0b10c0e3f4b22777465b325aa1b3245bfa69b7e3dbbbca360b028f212594f463",
    "MissingBinary-bypass": "b6f7a972c1da972829d32c2a0ee2a5dff263de7dccb752401203af38de7f2de7",
    "missing-core-bypass": "2b50046a34c5dd5aec359446e1c7adac72c7e5104adcfeffe586721e3a44ac6e",
    "restored-core-bypass": "137e305796183d919a22eaa8e3ecabc04c36ce6c7ef2ab6c9d0c744656e28cfd",
    "unknown-runtime": "e206dfc969f6c194b6a3f7f2364be1fe2e8bed46e85e2d85e54bd6745ff1eef4",
    "long-runtime": "4b3344db45e164f1d5865822105fb3e535d2c3b35aa46547dcd52d9db054276c",
    "shell-prepare": "0a882b39dce4e9e80160ae3b8914f2b6199413d8b31e6f6476b7e451cb8fad6c",
    "shell-restored": "0a882b39dce4e9e80160ae3b8914f2b6199413d8b31e6f6476b7e451cb8fad6c",
}
OWNERS = "right.cue r.cue group.cue binary.cue runtime.cue".split()
SKIP = {"absent-runtime-bypass": "runtime.cue", "MissingRight-bypass": "right.cue", "missing-r-field-only": "r.cue",
        "MissingR-bypass": "r.cue", "MissingGroup-bypass": "group.cue", "MissingBinary-bypass": "binary.cue"}
FORWARD_ONLY = {"natural", "shell-prepare", "shell-restored"}
MISSING = b'cases.binaryRuntime.parts.4.op: incomplete value "ok" | "group" | "try":'
WRONG = b"#InstructionLowering.cases.binaryRuntime: 10 errors in empty disjunction:"
LEAF = b'cases.binaryRuntime.op: conflicting values "concat" and "unknownRuntimeOpcode":'
ALL_LEFT = "af396f28396c425793e3feac9a9e0ab574ce0cf317cfc579da9c1c93ae8648ff"


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def admit(role, action, argv, tools):
    require, digest = tools["require"], tools["digest"]
    require(role in INPUTS and action == ("prepare-shell" if role == "shell-restored" else "export"),
            "unapproved Runtime backfill role or operation")
    cursors = "text.cue first.cue step.cue".split()
    order = ["schema.cue", "bridge.cue"] + (
        [*OWNERS, "core.cue", "unary.cue", "module.cue", *cursors] if role == "shell-restored" else
        ["unary.cue", *cursors, *(n for n in OWNERS if n != SKIP.get(role)), "core.cue", "module.cue"]
    ) + ["context.cue"]
    paths = list(map(Path, argv))
    names = [p.name for p in paths]
    require((names == order or (role not in FORWARD_ONLY and names == order[::-1]))
            and argv == [str(Path.cwd() / n) for n in names], "unexpected Runtime backfill operands")
    receipt, bridge = {}, None
    for path in paths:
        require(stat.S_ISREG(path.lstat().st_mode), f"not a regular file: {path.name}")
        with path.open("rb") as stream:
            blob = stream.read(tools["LIMIT"] + 1)
        require(len(blob) <= tools["LIMIT"], f"source bytes exceed cap: {path.name}")
        receipt[path.name] = digest(blob)
        if path.name == "bridge.cue":
            bridge = blob
    require(digest(compact(receipt)) == INPUTS[role], "unapproved Runtime backfill fixture bytes")
    return names.index("bridge.cue"), bridge


def verify(role, status, stdout, stderr, tools):
    require = tools["require"]
    if role in ("missing-r-field-only", "unknown-runtime"):
        lines = stderr.splitlines()
        heading = MISSING if role == "missing-r-field-only" else WRONG
        require(status == 1 and not stdout and lines and lines[0] == heading
                and (role != "unknown-runtime" or LEAF in lines), "wrong Runtime backfill refusal phase")
    else:
        require(status == 0 and stdout and not stderr, "expected complete Runtime backfill policy")
        policy = json.loads(stdout, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                            parse_constant=tools["reject_float"])
        if role == "long-runtime":
            wrapper = policy["cases"]["binaryRuntime"]["parts"][4]
            require(wrapper == {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": "x" * 129}}},
                    "Runtime long selector changed")
            wrapper["value"]["value"]["field"] = "right"
        wanted = ALL_LEFT if role in ("MissingRight-bypass", "MissingR-bypass") else tools["CANONICAL"]
        require(tools["digest"](compact(policy)) == wanted, "complete Runtime backfill policy differs")


def run(args):
    oracle, projector, locks, process, claimed, role, action, *argv = args
    for path, digest in zip((locks, process), HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != digest:
                raise ValueError("changed Runtime backfill adapter helper")
    tools, child = (runpy.run_path(p) for p in (locks, process))
    require = tools["require"]
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    i, bridge = admit(role, action, argv, tools)
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected Runtime bridge projection")
    if action == "prepare-shell":
        sys.stdout.buffer.write(stage)
        return 0
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-runtime-backfill-", suffix=".cue", dir=Path.cwd()) as staged:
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
        print(f"Runtime backfill Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
