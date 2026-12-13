"""Verify only the approved Binary and Core full exports in five contexts."""

import json
import runpy
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
from subprocess import SubprocessError

HELPERS = (
    "c526e58e59ba192dabb50e7e2161e5884ad0eac124046ca3cb593be9277b3aa4",
    "f78f26f4738707f82aa071e6de18e3fd8212e9e15f0e0db2d92823b1f4ff0a0c",
)
# These are source/producer receipts, never output used to answer the export.
GO_PLACED = "35922c2b5180947e90abab639599c6dd802746a8b1e24e2f1dc4d5063f30d5ea"
NATIVE_PLACED = "b9f386f49a1c1ad1070adc9d6f0f2f9de6d6713106ebecdd826236e1177f1993"
NATIVE_CORE = "dd0330a3e19d957bea329b2aa8f68582b2660a111511e201ad41b5ea80e6c713"
CONTEXTS = {
    "77bd4dad9b41edc7b5c85849f072fb9660e1485beb282e1886722192c90ecf42": ("right", "firstRule", "nextRule"),
    "82c4cb970148a503721d50ed8033b06b1d9828f32a78aa07133b6e1a74c463f4": ("left", "firstRule", "nextRule"),
    "a4979518477c2ae34c6946ec00543aa3c79441d69c24e4db883fd64baa4af742": ("right", "lastRule", "previousRule"),
    "07ed3be9d6a0c15eb8d37e7e493d35694845a4f3814c0c6b6c95cb0a80f825e4": ("right", "lastRule", "nextRule"),
    "1e20e37394206ca0ac91efd60fb5ba24161612253125d91ad06527de6bb944b4": ("right", "firstRule", "previousRule"),
}


def admit(role, argv, tools):
    require, locked = tools["require"], tools["locked"]
    locks = dict(tools["SOURCES"])
    order = list(locks)
    if role in ("binary-native", "binary-go"):
        locks["placed.cue"] = NATIVE_PLACED if role == "binary-native" else GO_PLACED
    else:
        require(role in ("core-native", "core-live"), "unapproved import role")
        body = "body.json" if role == "core-native" else "body.cue"
        order = [*order[:2], "binary-placed.cue", *order[4:], body]
        locks["binary-placed.cue"] = GO_PLACED
        locks[body] = NATIVE_CORE if role == "core-native" else locks["core.cue"]
    paths = list(map(Path, argv))
    names = [path.name for path in paths]
    require(names in (order, order[::-1]) and all(p.parent == Path.cwd() for p in paths),
            "unexpected import operand order or inventory")
    source = {p.name: locked(p, locks[p.name]) for p in paths if p.name != "context.cue"}
    context = paths[names.index("context.cue")]
    for digest, expected in CONTEXTS.items():
        try:
            locked(context, digest)
        except ValueError:
            continue
        return names.index("bridge.cue"), source["bridge.cue"], expected
    raise ValueError("unapproved context bytes")


def whole(data, expected, tools):
    require = tools["require"]
    value = json.loads(data, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                       parse_constant=tools["reject_float"])
    target = value["cases"]["sum"]["args"][1]["value"]["value"]
    first, step = value["module"][1], value["module"][2]["body"][4]
    require((target["field"], first["op"], step["op"]) == expected, "scoped Right/First/Step mismatch")
    target["field"], first["op"], step["op"] = "right", "firstRule", "nextRule"
    compact = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    require(tools["digest"](compact) == tools["CANONICAL"], "unaffected policy differs")


def run(args):
    oracle, projector, source_locks, process, claimed, role, action, *argv = args
    for path, expected in zip((source_locks, process), HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != expected:
                raise ValueError("changed adapter helper")
    tools, child = runpy.run_path(source_locks), runpy.run_path(process)["child"]
    require = tools["require"]
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    require(action == "export", "unapproved operation")
    index, bridge, expected = admit(role, argv, tools)
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected bridge projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-import-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        status, stdout, stderr = child([oracle, "export", *argv[:index], staged.name, *argv[index + 1:]], env)
    require(status == 0 and stdout and not stderr, "expected complete staged policy")
    whole(stdout, expected, tools)
    sys.stdout.buffer.write(stdout)


if __name__ == "__main__":
    try:
        run(sys.argv[1:])
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"import-contexts Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
