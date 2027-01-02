"""Verify the exact Module shape/hybrid full exports and prepare repaired shell input."""

import copy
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
    "b2700560cf3a398ed51bbcb49fd025f16c611fd3dfdc911cfe6a31ed2c9e9936",
)
TEST = "dbde9c3763f0ce1c4dc3e72088ae9334e5fad8856e8f22cbfa9a76a280429177"
ORDER = ("schema.cue bridge.cue core.cue right.cue r.cue group.cue runtime.cue "
         "binary.cue unary.cue text.cue first.cue step.cue module.cue context.cue").split()
# Compact sorted role-specific maps of filenames to hashes of the actual bytes.
INPUTS = {
    "shape-opcode": "c0b83afeaaefa88af2fe09db0adf3d4f33c37da3ed49a8922cc0b5c9e605d72b",
    "shape-bypass": "3597eef4bcc0c5e56709dffe071f33c4636363880ba2ae15b07670ecbe8a9779",
    "shape-live": "d29588722e3e0aae758aab3a94628857ab61f53c3b88a9da1698a5da2de23d84",
    "shape-placed": "c4b115d55cdd2ccbbe928ded32e70c497927b49965191730e358df2300fecfc2",
    "shape-shell-recovery": "5410e315e731e30440d6cdaea0c9197ad969ec94394c1496686c671e46f148bb",
}
HEADING = b"#InstructionLowering.module.0: 2 errors in empty disjunction:"
WITNESS = b'#InstructionLowering.module.0.op: conflicting values "text" and "unknownModuleOpcode":'


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def admit(role, action, argv, tools):
    require, digest = tools["require"], tools["digest"]
    require(role in INPUTS, "unapproved Module shape role")
    require(action == "export" or (action == "prepare-shell" and role == "shape-shell-recovery"),
            "unapproved Module shape phase")
    paths = list(map(Path, argv))
    names = [p.name for p in paths]
    require(names == (ORDER[::-1] if role == "shape-placed" else ORDER)
            and argv == [str(Path.cwd() / name) for name in names],
            "unexpected full operand order or inventory")
    files = {}
    for path in paths:
        require(stat.S_ISREG(path.lstat().st_mode), f"not a regular file: {path.name}")
        with path.open("rb") as stream:
            files[path.name] = stream.read(tools["LIMIT"] + 1)
        require(len(files[path.name]) <= tools["LIMIT"], f"source bytes exceed cap: {path.name}")
    receipt = {name: digest(data) for name, data in files.items()}
    require(digest(compact(receipt)) == INPUTS[role], "unapproved Module fixture bytes")
    return names.index("bridge.cue"), files["bridge.cue"]


def verify(role, status, stdout, stderr, baseline, tools):
    require = tools["require"]
    if role == "shape-opcode":
        lines = stderr.splitlines()
        require(status == 1 and not stdout and lines and lines[0] == HEADING
                and lines.count(WITNESS) == 1 and b"field not allowed" not in stderr,
                "expected Module opcode heading and leaf witness")
        return
    require(status == 0 and stdout and not stderr, "expected complete Module shape policy")
    value = json.loads(stdout, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                       parse_constant=tools["reject_float"])
    expect = copy.deepcopy(baseline)
    if role in ("shape-live", "shape-placed"):
        expect[0]["value"], expect[3]["value"] = "different\n", "different"
        expect[1]["op"], expect[2]["body"][4]["op"] = "lastRule", "previousRule"
    require(compact(value["module"]) == compact(expect), "independent Module differs")
    value["module"] = baseline
    require(tools["digest"](compact(value)) == tools["CANONICAL"], "unaffected policy differs")


def run(args):
    oracle, projector, original, locks, process, expectations, claimed, role, action, *argv = args
    for path, digest in zip((locks, process, expectations), HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != digest:
                raise ValueError("changed adapter helper")
    tools, child, fixture = (runpy.run_path(p) for p in (locks, process, expectations))
    require = tools["require"]
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    i, bridge = admit(role, action, argv, tools)
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected bridge projection")
    if action == "prepare-shell":
        # Return only the checked operand. Rust runs the distinct real shell
        # control and checks its own gate/marker sequence and whole output.
        sys.stdout.buffer.write(stage)
        return 0
    baseline = fixture["expected"](tools["locked"](Path(original), TEST))
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-shape-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        status, stdout, stderr = child["child"]([oracle, "export", *argv[:i], staged.name, *argv[i + 1:]], env)
    verify(role, status, stdout, stderr, baseline, tools)
    sys.stdout.buffer.write(stdout)
    sys.stderr.buffer.write(stderr)
    return status


if __name__ == "__main__":
    try:
        sys.exit(run(sys.argv[1:]))
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"Module shape Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
