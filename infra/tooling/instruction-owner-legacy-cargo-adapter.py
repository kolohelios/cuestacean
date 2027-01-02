"""Qualify the bounded historical and selected R and Group comparisons."""

import re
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
    "8b197a75954a38071f47290fe66363aff663251712abdcbfef1d08810d17b427",
    "b04972b40e48515f231d4502ca76c7881c9e66332bb8bdd0c1ac5f7eadb2653e",
    "14987642a45312ce254bd098917f3077bb86f2aefd1cafc0bef580303d4cd5b1",
)
PREFIX = "schema.cue bridge.cue core.cue binary-placed.cue unary.cue text.cue first.cue step.cue right.cue".split()
R_FIXED = {
    ("legacy", "right"): "abb53de28100da643d00a3dad7bb828753364b619631ecb70df007f9af4f52b8",
    ("current", "right"): "eb8902b75c36e20c955521d214eef786927eff43eb01a00a4291e019ed35c9fd",
    ("legacy", "left"): "008e7c73c0bb6c563faacd48116f9caf62ff92070b426d18b565f32c862b44b4",
    ("current", "left"): "93def251412f24b8ff327a80df14c0dbcd03494da184355fab878ce729d5fbd3",
}
GROUP_FIXED = R_FIXED | {
    ("legacy", "right"): "265341fdc2a7c8c105f3cfb9fcfd113c0f26347a086762abc130be00c9373f09",
    ("legacy", "left"): "8b1ee0ff9593d37b963715d20d0c3010cbccd72e9ede2686b7414f1218ed982b",
}
R_SELECTED = {
    "selected-natural": "b1750349648402ee1f5a0fa95d8604866952f5960138c85e84c1a41ec22234a7",
    "selected-forced": "c07470111e6d95f4a47d0d5243443ee33ae57ad2b58caa2c537c89181921bf5f",
}
GROUP_SELECTED = {
    "selected-natural": "36234384bdea8630f483f7f3ecfe3a1b8be54a27ab2628e4c1ff31cdb3f9f1c0",
    "selected-forced": "a6a772a8092935118c5f8bfbfa79bd3a90a11d47222d997c762d7aa349620880",
}
GROUP_CONTEXTS = {
    "last-next": ("07ed3be9d6a0c15eb8d37e7e493d35694845a4f3814c0c6b6c95cb0a80f825e4", 0, "lastRule", "nextRule"),
    "first-previous": ("1e20e37394206ca0ac91efd60fb5ba24161612253125d91ad06527de6bb944b4", 0, "firstRule", "previousRule"),
}
HEADING = b"cases.sum: 2 errors in empty disjunction:"
LEAF = b'cases.sum.args.1.value.value.field: conflicting values "right" and "left":'


def admit(family, role, action, argv, tools, recipe, common, sites):
    require, digest = tools["require"], tools["digest"]
    require(action == "export", "unapproved owner matrix operation")
    group = family == "group"
    selected, fixed = (GROUP_SELECTED, GROUP_FIXED) if group else (R_SELECTED, R_FIXED)
    if role in selected:
        route, default, key = "current", "right", "natural"
    else:
        route, default, key = role.split(":")
    require((route, default) in fixed, "unapproved owner matrix route")
    current_order = "operand.cue group.cue module.cue runtime.cue" if group else "operand.cue module.cue group.cue runtime.cue"
    order = PREFIX + (current_order.split() if route == "current" else ["operand.cue"] if group else []) + ["context.cue"]
    paths = list(map(Path, argv))
    names = [p.name for p in paths]
    require(names in (order, order[::-1]) and argv == [str(Path.cwd() / n) for n in names],
            "unexpected Right Operand matrix operands")
    receipt, bridge = {}, None
    for path in paths:
        require(stat.S_ISREG(path.lstat().st_mode), f"not a regular file: {path.name}")
        with path.open("rb") as stream:
            blob = stream.read(tools["LIMIT"] + 1)
        require(len(blob) <= tools["LIMIT"], f"source bytes exceed cap: {path.name}")
        receipt[path.name] = digest(blob)
        if path.name == "bridge.cue":
            bridge = blob
    forced = "left" if default == "right" else "right"
    masks = {f"mask-{m}": m for m in recipe["MASKS"]}
    if key in masks:
        mask, first, step = masks[key], "firstRule", "nextRule"
        context = digest(recipe["make_context"](common["compact"], sites, mask, forced))
    else:
        named = ("natural", "left-twice", "reverse-cursors")
        require((key == "baseline" and route == "legacy") or (key in named and default == "right")
                or (group and key in (*named, *GROUP_CONTEXTS)), "unapproved Right Operand matrix context")
        context, mask, first, step = (common["NAMED"] | GROUP_CONTEXTS)[key]
        if key == "left-twice" and default == "left":
            mask = 0  # forced left is the live default for this priority
    if role in selected:
        require(digest(common["compact"](receipt)) == selected[role], "unapproved selected Right Operand fixture bytes")
    else:
        require(receipt.pop("context.cue") == context, "unexpected Right Operand matrix context bytes")
        require(digest(common["compact"](receipt)) == fixed[route, default], "unapproved Right Operand matrix fixture bytes")
    return names.index("bridge.cue"), bridge, route, (mask, default, forced, first, step)


def verify(role, status, stdout, stderr, prediction, sites, tools, common):
    require = tools["require"]
    if role == "selected-forced":
        lines = stderr.splitlines()
        require(status == 1 and not stdout and lines and lines[0] == HEADING and lines.count(LEAF) == 1,
                "expected enclosing Right Operand conflict and exact leaf")
    else:
        require(status == 0 and stdout and not stderr, "expected complete Right Operand matrix policy")
        common["verify"](stdout, prediction, sites, tools)


def run(args):
    family, oracle, projector, original, locks, process, inverse, replay, common_path, group_replay, claimed, role, action, *argv = args
    for path, digest in zip((locks, process, inverse, replay, common_path, group_replay), HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != digest:
                raise ValueError("changed Right Operand matrix adapter helper")
    tools, child, historical, recipe, common = (runpy.run_path(p) for p in (locks, process, inverse, replay, common_path))
    require = tools["require"]
    require(__debug__ and family in ("operand", "group") and oracle == claimed and Path(oracle).is_absolute(),
            "wrong candidate tool identity or setup")
    contract = runpy.run_path(group_replay) if family == "group" else recipe
    test = tools["locked"](Path(original), contract["TEST"]).decode()
    inventory = test.split("const SITES:", 1)[1].split("fn wrap" if family == "group" else "fn source", 1)[0]
    sites = tuple(tuple(p.split("/")[1:]) for p in re.findall(r'"(/cases/[^"\n]+)"', inventory))
    require(len(sites) == len(set(sites)) == 9, "unexpected Right Operand site inventory")
    i, bridge, route, prediction = admit(family, role, action, argv, tools, recipe, common, sites)
    if route == "legacy":
        stage = historical["historical_meet"](bridge)
        wanted = contract["PROJECTED"]
    else:
        tools["locked"](Path(projector), tools["PROJECTOR"])
        stage = runpy.run_path(projector)["closed_cases"](bridge)
        wanted = tools["MEET"]
    require(tools["digest"](stage) == wanted, "unexpected Right Operand matrix bridge projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-operand-matrix-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        status, stdout, stderr = child["child"]([oracle, action, *argv[:i], staged.name, *argv[i + 1:]], env)
    verify(role, status, stdout, stderr, prediction, sites, tools, common)
    sys.stdout.buffer.write(stdout)
    sys.stderr.buffer.write(stderr)
    return status


if __name__ == "__main__":
    try:
        sys.exit(run(sys.argv[1:]))
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"Right Operand matrix Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
