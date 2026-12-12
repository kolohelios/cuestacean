"""Bounded candidate adapter for the five Binary Tables typed-control exports."""

import json
import resource
import runpy
import stat
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

LIMIT = 65536
# Forward full-policy operands only. Digests are from the fixed reviewed
# sources and the candidate import receipts of the independent mutations.
SOURCES = {
    "schema.cue": "3dd6b4f094e11f59a5a9e50ab9f44b78218722e4877eb555357d4a9821728ade",
    "bridge.cue": "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228",
    "core.cue": "49a4cbc4d9af15654969fa2288c9d847b35fa8856742b8156b4a98b4f3886a7b",
    "placed.cue": None,
    "unary.cue": "9d955d202d4a6d87e788ba96ca1e6d325975c2e21ee4ef6b14f8866a6aa645bd",
    "text.cue": "a289520765eb6b8bba1cbf494deb011a26d119a70500c49840b799f9d34abe4a",
    "module.cue": "4efe9c003157240c59baf55f4eb9ff5fdff619ddae7ddea26b7e6ffc0f80bb48",
    "first.cue": "0b9256fb069d867d65d6d7a7c1825110c22e0d80be15465ad97dc1790a64038f",
    "step.cue": "d837cfdad35cddf130233f51844c3014f7a2ceff1d240a35ab1334be658a5f2d",
    "right.cue": "a47ea153b1921368e900235365210df4fdee0564f2ee1bee2beb8a7a01bd4a6b",
    "operand.cue": "9e974e43fb310e89de1f17db11f2cc7ae0078e0390e8a3aa7d7b2478d26d2154",
    "group.cue": "913a26c4ab930e0465af6dfde34415f3da811778a3d2ed26009d8a3b5c0d21b7",
    "runtime.cue": "2a48e9963ecbeeaf9475f2357533c9414fc6fc0f5543ff43a9e96b464e866f82",
    "context.cue": "77bd4dad9b41edc7b5c85849f072fb9660e1485beb282e1886722192c90ecf42",
}
PLACED = {
    "opcode": "880d3355d08f1db2aacfe491c0143da3b259cd543663ad00c2115a7de0864a43",
    "empty-field": "f268ddee33e8ba5f93ed8b74d4346a07af1e1cf8f3ff54e0bc0f2bed214df3cb",
    "child-opcode": "198a11520cd7237b054bd46bd44dbdf5aebd8465f0bba60e9b2ab4846c458a26",
    "alias": "ecaeb2e7c943e30978912227a72cf53f64807c0e1489ab751ebda14926869ebc",
    "selector-limit": "3cc00e06f0fe8dba2d80bf50683967e8084d0b7750604a8f8194e73100028206",
}
NEGATIVES = {"opcode", "empty-field", "child-opcode"}
HEADING = b"#InstructionLowering.cases.binaryRuntime: 9 errors in empty disjunction:\n"
PROJECTOR = "f5fe2d07213e8288a0d634c42a87cfbda9b7e98f1bd3018f0086a0f856cea75a"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "0cf7bba1011741ef0126c76f9df31fbb9035e40a027126b771123e9f61e4d0cc"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def locked(path, wanted):
    require(stat.S_ISREG(path.lstat().st_mode), f"not a regular file: {path.name}")
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    require(len(data) <= LIMIT and digest(data) == wanted, f"source bytes changed: {path.name}")
    return data


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate output key")
    return result


def reject_float(value):
    raise ValueError(f"not an exact integer: {value}")


def outcome(role, status, stdout, stderr):
    if role in NEGATIVES:
        require(status == 1 and not stdout and stderr.startswith(HEADING), "unexpected full-schema refusal phase")
        return
    require(status == 0 and stdout and not stderr, "expected complete staged policy")
    value = json.loads(stdout, object_pairs_hook=unique, parse_float=reject_float, parse_constant=reject_float)
    if role == "alias":
        aliases = value["aliases"]
        require(aliases["index"] == "noSuchCase", "changed alias not preserved")
        aliases["index"] = "binaryRuntime"
    else:
        selector = value["cases"]["binaryRuntime"]["parts"][0]
        require(selector["field"] == "x" * 129, "changed selector not preserved")
        selector["field"] = "op"
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    require(digest(data) == CANONICAL, "complete policy differs beyond the tested leaf")


def run(args):
    oracle, projector, claimed, role, action, *argv = args
    require(claimed == oracle and Path(oracle).is_absolute(), "wrong candidate tool identity")
    require(role in PLACED and action == "export", "unapproved operation or fixture")
    operands = list(map(Path, argv))
    root = Path.cwd()
    require(tuple(path.name for path in operands) == tuple(SOURCES)
            and all(path.parent == root for path in operands), "unexpected forward full tuple")
    source = {path.name: locked(path, PLACED[role] if path.name == "placed.cue" else SOURCES[path.name]) for path in operands}
    config = Path(projector)
    locked(config, PROJECTOR)
    stage = runpy.run_path(str(config))["closed_cases"](source["bridge.cue"])
    require(len(stage) <= LIMIT and digest(stage) == MEET, "unexpected bridge projection")

    def cap():
        resource.setrlimit(resource.RLIMIT_FSIZE, (LIMIT, LIMIT))
    env = {"HOME": str(root), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-binary-", suffix=".cue", dir=root) as staged, \
         tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        staged.write(stage)
        staged.flush()
        p = subprocess.run([oracle, "export", argv[0], staged.name, *argv[2:]],
                           env=env, input=b"", stdout=out, stderr=err, timeout=12, preexec_fn=cap, check=False)
        out.seek(0)
        err.seek(0)
        stdout, stderr = out.read(), err.read()
    require(len(stdout) < LIMIT and len(stderr) < LIMIT, "child output exceeded cap")
    outcome(role, p.returncode, stdout, stderr)
    sys.stdout.buffer.write(stdout)
    sys.stderr.buffer.write(stderr)
    return p.returncode


if __name__ == "__main__":
    try:
        sys.exit(run(sys.argv[1:]))
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, subprocess.SubprocessError) as error:
        print(f"Binary Tables Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
