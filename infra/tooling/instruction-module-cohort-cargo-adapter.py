"""Verify only the reviewed Module cohort and source-effect full exports."""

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
REGISTRY = "6aaf8ddea39da44b879cedb83b5e99799fc4a76502ecfd65654602885bcc728c"
ORDER = ("schema.cue bridge.cue core.cue right.cue r.cue group.cue runtime.cue "
         "binary.cue unary.cue text.cue first.cue step.cue module.cue context.cue").split()
CURSORS = (
    ("firstRule", "nextRule"), ("lastRule", "previousRule"),
    ("lastRule", "nextRule"), ("firstRule", "previousRule"),
)


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def admit(role, argv, fixtures, tools):
    require, digest = tools["require"], tools["digest"]
    require(role in fixtures, "unapproved Module cohort role")
    paths = list(map(Path, argv))
    order = [p.name for p in paths]
    allowed = (ORDER,) if role == "effects-baseline" else (ORDER, ORDER[::-1])
    require(order in allowed and all(p.parent == Path.cwd() for p in paths),
            "unexpected full operand order or inventory")
    receipt, bridge = {}, None
    for path in paths:
        require(stat.S_ISREG(path.lstat().st_mode), f"not a regular file: {path.name}")
        with path.open("rb") as stream:
            data = stream.read(tools["LIMIT"] + 1)
        require(len(data) <= tools["LIMIT"], f"source bytes exceed cap: {path.name}")
        receipt[path.name] = digest(data)
        if path.name == "bridge.cue":
            bridge = data
    require(digest(compact(receipt)) == fixtures[role], "unapproved Module cohort bytes or context")
    return order.index("bridge.cue"), bridge


def expected(role, baseline):
    want = copy.deepcopy(baseline)
    if not role.startswith("effects-"):
        return want
    tag = role.removeprefix("effects-").removesuffix("-live").removesuffix("-placed")
    body = want[2]["body"]
    if tag == "header":
        want[0]["value"] = want[0]["value"].replace("use serde_json::Value;", "use serde_json::Value; // module header")
    elif tag == "footer":
        want[3]["value"] = want[3]["value"].replace("kind => Err", "_kind => Err")
    elif tag == "arrow":
        body[1]["value"] = "  => "
    elif tag == "comma":
        body[3]["value"] = ", \n"
    elif tag == "body-order":
        body[0], body[2] = {"op": "expression"}, {"op": "kind"}
    else:
        cursor = {"reverse-cursors": 1, "first-priority": 2, "step-priority": 3, "both-preferred-literals": 1}
        if tag.startswith("cursor-"):
            idx = int(tag.removeprefix("cursor-"))
        elif tag in cursor:
            idx = cursor[tag]
        elif tag in {"left-twice", "baseline", "unchanged", "canonical-recovery"}:
            idx = 0
        else:
            raise ValueError("unapproved Module expectation")
        want[1]["op"], body[4]["op"] = CURSORS[idx]
    return want


def verify(stdout, role, baseline, tools):
    value = json.loads(stdout, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                       parse_constant=tools["reject_float"])
    require = tools["require"]
    require(compact(value["module"]) == compact(expected(role, baseline)), "complete Module differs")
    node = value["cases"]["sum"]["args"][1]["value"]["value"]
    require(node["field"] == ("left" if role == "effects-left-twice" else "right"), "scoped sum Right differs")
    node["field"] = "right"
    value["module"] = baseline
    require(tools["digest"](compact(value)) == tools["CANONICAL"], "unaffected policy differs")


def run(args):
    oracle, projector, original, registry, source_locks, child_helper, module_fixture, claimed, role, action, *argv = args
    config = (source_locks, child_helper, module_fixture)
    for path, digest in zip(config, HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != digest:
                raise ValueError("changed adapter helper")
    tools, process, fixture = (runpy.run_path(p) for p in config)
    require = tools["require"]
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    require(action == "export", "unapproved operation")
    fixtures = dict(line.split() for line in tools["locked"](Path(registry), REGISTRY).decode().splitlines())
    i, bridge = admit(role, argv, fixtures, tools)
    baseline = fixture["expected"](tools["locked"](Path(original), TEST))
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected bridge projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-module-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        status, stdout, stderr = process["child"]([oracle, "export", *argv[:i], staged.name, *argv[i + 1:]], env)
    require(status == 0 and stdout and not stderr, "expected complete staged policy")
    verify(stdout, role, baseline, tools)
    sys.stdout.buffer.write(stdout)


if __name__ == "__main__":
    try:
        run(sys.argv[1:])
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"Module cohort Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
