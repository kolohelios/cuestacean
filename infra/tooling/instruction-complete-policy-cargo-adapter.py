"""Qualify the exact positive Complete Policy exports after their original gates."""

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
REGISTRY = "01a18787537aeeeb631389758ac49db340f1d249299bb311c4b641031a599fb6"
ORDER = ("schema.cue bridge.cue right.cue r.cue group.cue binary.cue runtime.cue "
         "core.cue unary.cue module.cue text.cue first.cue step.cue context.cue").split()


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def load_registry(raw):
    pairs = {}
    for line in raw.decode("ascii").splitlines():
        role, sources, output = line.split("\t")
        if role in pairs or any(len(h) != 64 or any(c not in "0123456789abcdef" for c in h) for h in (sources, output)):
            raise ValueError("invalid Complete Policy receipt")
        pairs[role] = (sources, output)
    if len(pairs) != 18:
        raise ValueError("unexpected Complete Policy role inventory")
    return pairs


def admit(role, argv, fixtures, tools):
    require, digest = tools["require"], tools["digest"]
    require(role in fixtures, "unapproved Complete Policy role")
    paths = list(map(Path, argv))
    names = [p.name for p in paths]
    require(names in (ORDER, ORDER[::-1]) and all(p.parent == Path.cwd() for p in paths),
            "unexpected full operand order or inventory")
    source = {}
    for p in paths:
        require(stat.S_ISREG(p.lstat().st_mode), f"not a regular file: {p.name}")
        with p.open("rb") as stream:
            source[p.name] = stream.read(tools["LIMIT"] + 1)
        require(len(source[p.name]) <= tools["LIMIT"], f"source exceeds cap: {p.name}")
    locks = {key: digest(data) for key, data in source.items()}
    receipt, want = fixtures[role]
    require(digest(encoded(locks)) == receipt, "unapproved Complete Policy source or context bytes")
    return names.index("bridge.cue"), source["bridge.cue"], want


def verify(stdout, expected, tools):
    value = json.loads(stdout, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                       parse_constant=tools["reject_float"])
    tools["require"](tools["digest"](encoded(value)) == expected, "complete independent policy differs")


def run(args):
    oracle, projector, registry, locks, child_helper, claimed, role, action, *argv = args
    for path, expected in zip((locks, child_helper), HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != expected:
                raise ValueError("changed adapter helper")
    tools, process = (runpy.run_path(p) for p in (locks, child_helper))
    require = tools["require"]
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    require(action == "export", "unapproved operation")
    fixtures = load_registry(tools["locked"](Path(registry), REGISTRY))
    i, bridge, want = admit(role, argv, fixtures, tools)
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected bridge projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-complete-policy-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        status, stdout, stderr = process["child"]([oracle, "export", *argv[:i], staged.name, *argv[i + 1:]], env)
    require(status == 0 and stdout and not stderr, "expected successful staged Complete Policy export")
    verify(stdout, want, tools)
    sys.stdout.buffer.write(stdout)


if __name__ == "__main__":
    try:
        run(sys.argv[1:])
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"Complete Policy Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
