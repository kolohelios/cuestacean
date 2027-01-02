"""Verify the bounded Runtime live/inline matrix and actual selected conflicts."""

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
    "2e662ac16affa385d8b76d4a71f83d7bc5d313ce60b466727d7b5e5ed361e1f6",
)
FIXED = {
    ("current", "right"): "e51d4177566f4b174f5813332e5ea137a44ef4e90d5a66af59b4d10321514176",
    ("legacy", "right"): "950bcff1fcd79065772d45575c0a4f451585e4accb54595781fc28fa81212cb4",
    ("current", "left"): "2380fbd00796695d6fe1e6040ee97ae5f74fb456f3e1ce15d969e9ff57e94369",
    ("legacy", "left"): "ebdb3d96f3c726b59aced988e80f9ba3cfc6156433951313eae9ce50b3ba6bf8",
}
TAIL = {
    "live-forced": ("927b1c5d5bd970ae9e23f1adc15e3436a749ce19f13aa70c66f0ea8a4faae0eb", 1),
    "selected-forced": ("cbf4af06ec15a6a3354a928ddf09abcfdc5ed55c3b37e25f212e57c2080f5c8c", 1),
    "live-natural": ("137e305796183d919a22eaa8e3ecabc04c36ce6c7ef2ab6c9d0c744656e28cfd", 0),
}
PREFIX = "schema.cue bridge.cue unary.cue text.cue first.cue step.cue right.cue r.cue group.cue binary.cue".split()
HEAD = b"cases.binaryRuntime: 2 errors in empty disjunction:"
LEAF = b'cases.binaryRuntime.parts.4.value.value.field: conflicting values "right" and "left":'


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def admit(role, action, argv, tools, recipe, sites):
    require, digest = tools["require"], tools["digest"]
    require(action == "export", "unapproved Runtime matrix operation")
    if role in TAIL:
        route, default = "current", "right"
    else:
        route, default, label = role.split(":")
    require((route, default) in FIXED, "unapproved Runtime matrix route")
    order = PREFIX + ("runtime.cue core.cue module.cue context.cue".split() if route == "current" else ["core.cue", "context.cue"])
    paths = list(map(Path, argv))
    names = [p.name for p in paths]
    require(names in (order, order[::-1]) and argv == [str(Path.cwd() / n) for n in names], "unexpected Runtime matrix operands")
    receipt, bridge = {}, None
    for path in paths:
        require(stat.S_ISREG(path.lstat().st_mode), f"not a regular file: {path.name}")
        with path.open("rb") as stream:
            blob = stream.read(tools["LIMIT"] + 1)
        require(len(blob) <= tools["LIMIT"], f"source bytes exceed cap: {path.name}")
        receipt[path.name] = digest(blob)
        if path.name == "bridge.cue":
            bridge = blob
    if role in TAIL:
        wanted, mask = TAIL[role]
        require(digest(compact(receipt)) == wanted, "unapproved Runtime selection fixture bytes")
        prediction = (mask, "left", default, "firstRule", "nextRule")
    else:
        cases = {label: (context, mask, answer, first, step) for label, context, mask, answer, first, step in recipe["controls"](sites)}
        require(label in cases, "unapproved Runtime matrix context")
        context, mask, answer, first, step = cases[label]
        require(receipt.pop("context.cue") == digest(context), "unexpected Runtime matrix context bytes")
        require(digest(compact(receipt)) == FIXED[route, default], "unapproved Runtime matrix fixture bytes")
        prediction = (mask, answer, default, first, step)
    return names.index("bridge.cue"), bridge, route, prediction


def verify(role, status, stdout, stderr, prediction, sites, tools, recipe):
    require = tools["require"]
    if role == "selected-forced":
        lines = stderr.splitlines()
        require(status == 1 and not stdout and lines and lines[0] == HEAD and lines.count(LEAF) == 1,
                "expected enclosing Runtime conflict and exact leaf")
    else:
        require(status == 0 and stdout and not stderr, "expected complete Runtime matrix policy")
        policy = json.loads(stdout, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                            parse_constant=tools["reject_float"])
        recipe["check_value"](policy, sites, *prediction, compact, role)


def run(args):
    oracle, projector, original, locks, process, replay, claimed, role, action, *argv = args
    for path, digest in zip((locks, process, replay), HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != digest:
                raise ValueError("changed Runtime matrix adapter helper")
    tools, child, recipe = (runpy.run_path(p) for p in (locks, process, replay))
    require = tools["require"]
    require(__debug__ and oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity or setup")
    test = tools["locked"](Path(original), recipe["TEST"]).decode()
    inventory = test.split("const SITES:", 1)[1].split("fn wrapped", 1)[0]
    sites = tuple(tuple(p.split("/")[1:]) for p in re.findall(r'"(/cases/[^"\n]+)"', inventory))
    require(len(sites) == len(set(sites)) == 9 and all(p[-3:] == ("value", "value", "field") for p in sites),
            "unexpected Runtime site inventory")
    i, bridge, route, prediction = admit(role, action, argv, tools, recipe, sites)
    if route == "legacy":
        stage = recipe["historical_meet"](bridge)
        expected = recipe["PROJECTED"]
    else:
        tools["locked"](Path(projector), tools["PROJECTOR"])
        stage = runpy.run_path(projector)["closed_cases"](bridge)
        expected = tools["MEET"]
    require(tools["digest"](stage) == expected, "unexpected Runtime matrix projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-runtime-matrix-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        status, stdout, stderr = child["child"]([oracle, action, *argv[:i], staged.name, *argv[i + 1:]], env)
    verify(role, status, stdout, stderr, prediction, sites, tools, recipe)
    sys.stdout.buffer.write(stdout)
    sys.stderr.buffer.write(stderr)
    return status


if __name__ == "__main__":
    try:
        sys.exit(run(sys.argv[1:]))
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"Runtime matrix Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
