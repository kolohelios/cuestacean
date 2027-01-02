"""Qualify only the original positive inline/live Right Field matrix."""

import json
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
    "fb99783c7c8af22021ecba5b2c41aaf64f809bc92524fef2e02737bb4b1f76ec",
)
PREFIX = "schema.cue bridge.cue core.cue binary-placed.cue unary.cue text.cue first.cue step.cue".split()
FIXED = {
    ("legacy", "right"): "a8392ba9ff5fe033a9159ce392c308453aa38dd04d005e0ecd5025c6148d6010",
    ("current", "right"): "6f0d218f8ab53b6c1705da848b8b3845115c56036aa66c6d8d19c3e0b0b33386",
    ("legacy", "left"): "f60305401d99b18ebebbe9227d063d5fa93cf400b8490a6ec5b9b39f61b19abc",
    ("current", "left"): "269b47ea7ab79dc0245fa7c12802a5127e136ee86fc16a7bdfd93d34ac17fe57",
}
NAMED = {
    "baseline": ("77bd4dad9b41edc7b5c85849f072fb9660e1485beb282e1886722192c90ecf42", 0, "firstRule", "nextRule"),
    "natural": ("77bd4dad9b41edc7b5c85849f072fb9660e1485beb282e1886722192c90ecf42", 0, "firstRule", "nextRule"),
    "left-twice": ("82c4cb970148a503721d50ed8033b06b1d9828f32a78aa07133b6e1a74c463f4", 2, "firstRule", "nextRule"),
    "reverse-cursors": ("a4979518477c2ae34c6946ec00543aa3c79441d69c24e4db883fd64baa4af742", 0, "lastRule", "previousRule"),
    "firstRule-previousRule": ("7c767a52abe15f6e73e46b1120ea25b3d75bd682a9c567ce1bfdb172a0d27e8f", 0, "firstRule", "previousRule"),
    "lastRule-nextRule": ("2ab369eb65e277d309be16306d16e54ae6cbde4c6ed35203f250bb54ccdae2ee", 0, "lastRule", "nextRule"),
}
FLIPPED_MEET = "5307eb570dac73591823a9264f1e553fa0dbf28ea4ad2f4169feab10bba56fb2"


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def admit(role, action, argv, tools, recipe, sites):
    require, digest = tools["require"], tools["digest"]
    route, default, key = role.split(":")
    require((route, default) in FIXED and action == "export", "unapproved Right Field matrix route or operation")
    forced = "left" if default == "right" else "right"
    masks = {f"mask-{m}": m for m in recipe["MASKS"]}
    if key in masks:
        mask, first, step = masks[key], "firstRule", "nextRule"
        context = digest(recipe["context"](mask, forced, sites))
    else:
        require(key in NAMED and ((key == "baseline" and route == "legacy") or (key != "baseline" and default == "right")),
                "unapproved Right Field matrix context")
        context, mask, first, step = NAMED[key]
    order = PREFIX + ("right.cue module.cue operand.cue group.cue runtime.cue".split() if route == "current" else []) + ["context.cue"]
    paths = list(map(Path, argv))
    names = [p.name for p in paths]
    require(names in (order, order[::-1]) and argv == [str(Path.cwd() / n) for n in names],
            "unexpected Right Field matrix operands")
    receipt, bridge = {}, None
    for path in paths:
        require(stat.S_ISREG(path.lstat().st_mode), f"not a regular file: {path.name}")
        with path.open("rb") as stream:
            blob = stream.read(tools["LIMIT"] + 1)
        require(len(blob) <= tools["LIMIT"], f"source bytes exceed cap: {path.name}")
        receipt[path.name] = digest(blob)
        if path.name == "bridge.cue":
            bridge = blob
    require(receipt.pop("context.cue") == context, "unexpected Right Field matrix context bytes")
    require(digest(compact(receipt)) == FIXED[route, default], "unapproved Right Field matrix fixture bytes")
    return names.index("bridge.cue"), bridge, route, (mask, default, forced, first, step)


def verify(stdout, expected, sites, tools):
    require = tools["require"]
    policy = json.loads(stdout, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                        parse_constant=tools["reject_float"])
    mask, default, forced, first, step = expected
    for i, path in enumerate(sites):
        node = policy
        for part in path:
            node = node[int(part) if isinstance(node, list) else part]
        field = forced if mask & (1 << i) else default
        require(node == {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": field}}},
                f"independent Right wrapper differs at {'/'.join(path)}")
        node["value"]["value"]["field"] = "right"
    f, s = policy["module"][1], policy["module"][2]["body"][4]
    require((f, s) == ({"op": first}, {"op": step}), "independent Module cursors differ")
    f["op"], s["op"] = "firstRule", "nextRule"
    require(tools["digest"](compact(policy)) == tools["CANONICAL"], "unaffected policy differs")


def run(args):
    oracle, projector, original, locks, process, backfill, replay, claimed, role, action, *argv = args
    for path, digest in zip((locks, process, backfill, replay), HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != digest:
                raise ValueError("changed Right Field matrix adapter helper")
    tools, child, historical, recipe = (runpy.run_path(p) for p in (locks, process, backfill, replay))
    require = tools["require"]
    require(__debug__, "historical bridge checks require assertions")
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    test = tools["locked"](Path(original), historical["TEST"]).decode()
    inventory = test.split("const SITES:", 1)[1].split("fn executable", 1)[0]
    leaves = re.findall(r'"(/cases/[^"\n]+)"', inventory)
    require(len(leaves) == len(set(leaves)) == 9 and all(p.endswith("/value/value/field") for p in leaves),
            "unexpected Right Field site inventory")
    sites = tuple(tuple(p.split("/")[1:-3]) for p in leaves)
    i, bridge, route, prediction = admit(role, action, argv, tools, recipe, sites)
    if route == "legacy":
        stage = historical["historical_meet"](bridge)
        wanted = recipe["LEGACY_MEET"] if prediction[1] == "right" else FLIPPED_MEET
    else:
        tools["locked"](Path(projector), tools["PROJECTOR"])
        stage = runpy.run_path(projector)["closed_cases"](bridge)
        wanted = tools["MEET"]
    require(tools["digest"](stage) == wanted, "unexpected Right Field matrix bridge projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-right-matrix-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        status, stdout, stderr = child["child"]([oracle, action, *argv[:i], staged.name, *argv[i + 1:]], env)
    require(status == 0 and stdout and not stderr, "expected complete Right Field matrix policy")
    verify(stdout, prediction, sites, tools)
    sys.stdout.buffer.write(stdout)
    return status


if __name__ == "__main__":
    try:
        sys.exit(run(sys.argv[1:]))
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"Right Field matrix Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
