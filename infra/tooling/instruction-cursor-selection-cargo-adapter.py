"""Check the exact Module Controls selection tuples under the fixed candidate."""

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
ORDER = ("schema.cue bridge.cue module.cue core.cue text.cue unary.cue binary-placed.cue "
         "right.cue operand.cue group.cue runtime.cue first.cue step.cue context.cue").split()
# Compact sorted maps of filenames to hashes of the actual candidate operands.
# Each role permits both opposite file orders, never a different context or owner.
INPUTS = {
    "cursor-0-live": "58b1914add862355d9ab45fa067cf0e815378c404ec33bacf10a718e10e2f202",
    "cursor-0-selected": "9b77cb388c04a8f1fdaceae7bfda7a5b32a2d8d7cc93c72497c70259d6315c54",
    "cursor-1-live": "dcfd3ef0708453f1ad112b5378cac8b2d1edaf3dc86677cc68b1cdefbc71183b",
    "cursor-1-selected": "d9a1768246b709c66f8da7edfbdd5f546a0d62ddba94d3e6912f951ce02d2878",
    "cursor-2-live": "c34c1ac8049ff166f5e8479f8514e8cf9434b787dbae17f04b600a71775abc03",
    "cursor-2-selected": "14d4ebc8d0416761bcdc3ea50928c2b9836361c046bd95bbb95954b13125a68a",
    "cursor-3-live": "90b36e2a0702ddfd321b3212b14b55bdc8a3748feb0275aaf2659743774934a1",
    "cursor-3-selected": "3d21936ea887fc01606f9e3afc04b425edbd0db138caffb83650b75d59b60918",
    "natural-live": "64f915f154686c54479182817e82b54560e23e00d673764b1259309b2853ef06",
    "natural-selected": "9b77cb388c04a8f1fdaceae7bfda7a5b32a2d8d7cc93c72497c70259d6315c54",
    "left-twice-live": "950d51731c022f87845d6a67964c558f66bf6be933649df4aea6a4e740f48c28",
    "left-twice-selected": "0a3b5ad5a1d27227ce031858cf3dd40a87737da29231ff5ed38cd2c8706bc63d",
    "reverse-live": "628650a53654dc0af1fc1799be5dace613c43a7202cc8445ef330b8aeae5f9d1",
    "reverse-selected-export": "5be699ff350c00adde104ad0c7c2f710681147e051ac04eba38277b335da4af1",
    "reverse-selected-eval": "5be699ff350c00adde104ad0c7c2f710681147e051ac04eba38277b335da4af1",
}
CURSORS = (("firstRule", "nextRule"), ("lastRule", "previousRule"),
           ("lastRule", "nextRule"), ("firstRule", "previousRule"))
CONFLICTS = (b'module.1.op: conflicting values "firstRule" and "lastRule":',
             b'module.2.body.4.op: conflicting values "nextRule" and "previousRule":')
REFUSALS = {"reverse-selected-export", "reverse-selected-eval"}


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def admit(role, action, argv, tools):
    require, digest = tools["require"], tools["digest"]
    require(role in INPUTS, "unapproved cursor selection role")
    require(action == ("eval" if role == "reverse-selected-eval" else "export"), "unapproved cursor selection phase")
    paths = list(map(Path, argv))
    names = [p.name for p in paths]
    require(names in (ORDER, ORDER[::-1]) and argv == [str(Path.cwd() / n) for n in names],
            "unexpected cursor selection operand order or inventory")
    files = {}
    for path in paths:
        require(stat.S_ISREG(path.lstat().st_mode), f"not a regular file: {path.name}")
        with path.open("rb") as stream:
            files[path.name] = stream.read(tools["LIMIT"] + 1)
        require(len(files[path.name]) <= tools["LIMIT"], f"source bytes exceed cap: {path.name}")
    receipt = {name: digest(blob) for name, blob in files.items()}
    require(digest(compact(receipt)) == INPUTS[role], "unapproved cursor selection fixture bytes")
    return names.index("bridge.cue"), files["bridge.cue"]


def verify(role, status, stdout, stderr, tools):
    require = tools["require"]
    if role in REFUSALS:
        lines = stderr.splitlines()
        require(status == 1 and not stdout and lines and lines[0] == CONFLICTS[0]
                and all(lines.count(witness) == 1 for witness in CONFLICTS)
                and b"#InstructionLowering.aliases." not in stderr,
                "expected both exact cursor conflicts after the original gates")
        return
    require(status == 0 and stdout and not stderr, "expected complete cursor selection policy")
    policy = json.loads(stdout, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                        parse_constant=tools["reject_float"])
    wanted = CURSORS[int(role.split("-")[1])] if role.startswith("cursor-") else CURSORS[int(role == "reverse-live")]
    first, step = policy["module"][1], policy["module"][2]["body"][4]
    require((first, step) == tuple({"op": op} for op in wanted), "independent cursor objects differ")
    wrapper = policy["cases"]["sum"]["args"][1]
    field = "left" if role.startswith("left-twice-") else "right"
    require(wrapper == {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": field}}},
            "independent sum RHS differs")
    first["op"], step["op"] = CURSORS[0]
    wrapper["value"]["value"]["field"] = "right"
    require(tools["digest"](compact(policy)) == tools["CANONICAL"], "unaffected policy differs")


def run(args):
    oracle, projector, locks, process, claimed, role, action, *argv = args
    for path, digest in zip((locks, process), HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != digest:
                raise ValueError("changed cursor selection adapter helper")
    tools, child = (runpy.run_path(p) for p in (locks, process))
    require = tools["require"]
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    i, bridge = admit(role, action, argv, tools)
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected bridge projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-cursor-", suffix=".cue", dir=Path.cwd()) as staged:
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
        print(f"Cursor selection Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
