"""Keep the three approved Unary full-composition phases distinct."""

import json
import re
import resource
import runpy
import stat
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

HELPERS = (
    "c526e58e59ba192dabb50e7e2161e5884ad0eac124046ca3cb593be9277b3aa4",
    "f78f26f4738707f82aa071e6de18e3fd8212e9e15f0e0db2d92823b1f4ff0a0c",
    "a23accdf852e615fd064cfaec628f334f58d7dfa8baed026d91c5d315982b24c",
)
REGISTRY = "bf56fdebed2d90475ae5d6757f09b2e2a448fe559f4315afcc3b7820d1c5410b"
FORWARD = ("schema.cue bridge.cue core.cue selector.cue module-text.cue module.cue first.cue step.cue "
           "right.cue operand.cue group.cue runtime.cue binary-placed.cue").split()
INSPECT_LIMIT = 131072


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def admit(role, op, argv, fixtures, tools):
    require, digest = tools["require"], tools["digest"]
    require(role in fixtures, "unapproved Unary replacement role")
    absent = role == "missing-all"
    omission = role.startswith("missing-")
    require(op in (("eval", "export") if omission else ("export",)), "wrong Unary replacement phase")
    names = FORWARD.copy()
    if omission:
        if not absent:
            names.append("partial.json")
    else:
        names.append("raw.cue" if role.endswith("-live") else "data.json")
        if not role.startswith("natural-"):
            names.append("context.cue")
    paths = list(map(Path, argv))
    order = [p.name for p in paths]
    require(order in (names, names[::-1]) and all(p.parent == Path.cwd() for p in paths),
            "unexpected full operand order or inventory")
    source = {}
    for path in paths:
        require(stat.S_ISREG(path.lstat().st_mode), f"not a regular file: {path.name}")
        with path.open("rb") as stream:
            source[path.name] = stream.read(tools["LIMIT"] + 1)
        require(len(source[path.name]) <= tools["LIMIT"], f"source exceeds cap: {path.name}")
    receipt = {name: digest(data) for name, data in source.items()}
    require(digest(encoded(receipt)) == fixtures[role], "unapproved Unary provider or context bytes")
    return order.index("bridge.cue"), source["bridge.cue"]


def missing_slots(role, unary):
    return tuple(".".join(path) for path in unary["SLOTS"] if role in ("missing-all", "missing-" + path[-1]))


def inspect_public(stdout, slots, tools, unary):
    require = tools["require"]
    _, marker, public = stdout.rpartition(b"\nformatVersion: 1\naliases: {\n")
    require(marker and b"\n}\ncases: {\n" in public, "missing public Unary projection")
    aliases, cases = public.split(b"\n}\ncases: {\n", 1)
    fields = re.findall(rb"^    (\w+): +([^\n]+)$", aliases, re.M)
    labels = dict(fields)
    require(len(labels) == len(fields) == 21, "unexpected public alias inventory")
    for alias, _ in unary["ROWS"]:
        expected = b'!=""' if f"aliases.{alias}" in slots else b'"unaryRuntime"'
        require(labels.get(alias.encode()) == expected, f"wrong public alias state: {alias}")
    _, marker, body = cases.partition(b"\n    unaryRuntime: {\n")
    require(marker, "missing public Unary Runtime case")
    body = re.split(rb"\n    \w+: ", body, maxsplit=1)[0]
    methods = [f'"runtime::{method}"'.encode() for _, method in unary["ROWS"]]
    if "cases.unaryRuntime" in slots:
        require(re.match(rb'^        op: +"path"\n', body) and b"\n    } | {\n" in body
                and not any(m in body for m in methods), "Unary Runtime is not abstract")
    else:
        require(re.match(rb'^        op: +"concat"\n', body) and b"\n    } | {\n" not in body
                and all(body.count(m) == 1 for m in methods), "Unary Runtime lost its concrete selection")


def inspect_child(command, env, tools):
    # The exact staged evals render up to 116,532 bytes; do not raise the
    # export bound or accept truncated eval stdout as a successful inspection.
    def cap_file():
        resource.setrlimit(resource.RLIMIT_FSIZE, (INSPECT_LIMIT, INSPECT_LIMIT))

    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        result = subprocess.run(command, env=env, input=b"", stdout=out, stderr=err,
                                timeout=12, preexec_fn=cap_file, check=False)
        out.seek(0)
        err.seek(0)
        stdout, stderr = out.read(), err.read(tools["LIMIT"])
    tools["require"](len(stdout) < INSPECT_LIMIT and len(stderr) < tools["LIMIT"], "Unary inspection output exceeded cap")
    return result.returncode, stdout, stderr


def verify(role, action, status, stdout, stderr, tools, unary):
    require = tools["require"]
    slots = missing_slots(role, unary)
    if action == "eval":
        require(slots and status == 0 and stdout and not stderr, "expected inspectable incomplete Unary policy")
        inspect_public(stdout, slots, tools, unary)
        return
    if slots:
        require(status == 1 and not stdout and stderr, "expected full Unary incompleteness refusal")
        diagnostics = [line for line in stderr.decode().splitlines() if line and not line[0].isspace()]
        found = []
        for line in diagnostics:
            path, separator, body = line.partition(": incomplete value ")
            require(separator and body.endswith(":"), "unexpected diagnostic in Unary refusal")
            found.append(path.removeprefix("#InstructionLowering."))
        require(sorted(found) == sorted(slots), "wrong incomplete Unary paths")
        return
    require(status == 0 and stdout and not stderr, "expected complete Unary policy")
    value = json.loads(stdout, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                       parse_constant=tools["reject_float"])
    want = unary["unary"]()
    require(encoded(value["cases"]["unaryRuntime"]) == encoded(want["cases"]["unaryRuntime"]), "complete Unary Runtime differs")
    require(all(value["aliases"].get(k) == v for k, v in want["aliases"].items()), "Unary aliases differ")
    rhs = value["cases"]["sum"]["args"][1]["value"]["value"]
    first, step = value["module"][1], value["module"][2]["body"][4]
    cursor = ("lastRule", "previousRule") if role.startswith("REVERSE-") else ("firstRule", "nextRule")
    field = "left" if role.startswith("TWICE-") else "right"
    require((rhs["field"], first["op"], step["op"]) == (field, *cursor), "sum or cursor context differs")
    rhs["field"], first["op"], step["op"] = "right", "firstRule", "nextRule"
    require(tools["digest"](encoded(value)) == tools["CANONICAL"], "unaffected policy differs")


def run(args):
    oracle, projector, registry, locks, child_helper, unary_helper, claimed, role, action, *argv = args
    for path, digest in zip((locks, child_helper, unary_helper), HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != digest:
                raise ValueError("changed adapter helper")
    tools, child, unary = (runpy.run_path(p) for p in (locks, child_helper, unary_helper))
    require = tools["require"]
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    fixtures = dict(line.split() for line in tools["locked"](Path(registry), REGISTRY).decode().splitlines())
    i, bridge = admit(role, action, argv, fixtures, tools)
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected bridge projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-unary-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        command = [oracle, action, *argv[:i], staged.name, *argv[i + 1:]]
        status, stdout, stderr = inspect_child(command, env, tools) if action == "eval" else child["child"](command, env)
    verify(role, action, status, stdout, stderr, tools, unary)
    sys.stdout.buffer.write(stdout)
    sys.stderr.buffer.write(stderr)
    return status


if __name__ == "__main__":
    try:
        sys.exit(run(sys.argv[1:]))
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, subprocess.SubprocessError) as error:
        print(f"Unary replacement Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
