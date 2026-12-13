"""Verify the approved full exports following native R and Group production."""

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
    "28c7d33d1ec998f5dc7f6dc0b61e046ef46bb5e00f5c3b3a3bb63505545654c5",
    "c73a751dea946e679351189084b32345b96b49b6b5703b62193d209cc5be175e",
)
BINARY = "b9f386f49a1c1ad1070adc9d6f0f2f9de6d6713106ebecdd826236e1177f1993"
# Each row links the prerequisite owner to the two admitted forms of the
# changed owner. Equal decoded values do not make source/import roles fungible.
R = [
    (None, None, "29fb234ee3a6fadae39917f287c56a229f9552c62eb994dfa50b1f26fc2af435", "try", "right"),
    ("cf1264b73db4470faa296f47cf99e935e84e89537fa3ac27717712d0aa1ac275", None,
     "fc333afb6e0c859075d55f2230e2b336c450c2ad4218c454a13dbd937ab87e1e", "try", "left"),
    (None, "248dae70985eb581d7df7eaebafdb7ef46a7d31864789c352afab9423ad2a136",
     "7171309e8dd3a5bac4d760a17e078a6128d595bc64d4c3667053260f226c12bb", "group", "right"),
]
GROUP = [
    (None, None, "f0400711f9a1f0463f6295eaca86ce3312a3e28ca80935492c3634df3f849f27", "left", "right"),
    (None, "b7ef4891e44bab59033b4f7e2b6f261e0c7ac3b22cd0da07ce3525ee36af785f",
     "97b0fd10d3b0411295f2f6f61f48c6d255451809554081013dc134cef524b50a", "right", "right"),
    ("a7c63b0647b1139d981cb126cb765e4a6bec8ea42476d1b9c9f65356eea84b82", None,
     "32a6b89532b635e3fdcdb3a3303cbd7b681d2f4d1f7c8ca85ce43305e06207e3", "left", "left"),
]
R_ORDER = "schema.cue bridge.cue core.cue binary-placed.cue unary.cue text.cue first.cue step.cue right.cue operand.cue module.cue group.cue runtime.cue context.cue".split()
GROUP_ORDER = "schema.cue bridge.cue core.cue right.cue r.cue group.cue runtime.cue binary.cue unary.cue text.cue module.cue first.cue step.cue context.cue".split()


def admit(role, argv, tools):
    require, locked = tools["require"], tools["locked"]
    locks = dict(tools["SOURCES"])
    if role in ("r-live", "r-placed"):
        order, pair, rows = R_ORDER, ("right.cue", "operand.cue"), R
        locks["binary-placed.cue"] = BINARY
    else:
        require(role in ("group-baseline", "group-live", "group-placed"), "unapproved native owner role")
        order, pair, rows = GROUP_ORDER, ("r.cue", "group.cue"), GROUP
        locks["r.cue"], locks["binary.cue"] = locks["operand.cue"], BINARY
    orders = (order,) if role == "group-baseline" else (order, order[::-1])
    paths = list(map(Path, argv))
    names = [p.name for p in paths]
    require(names in orders and all(p.parent == Path.cwd() for p in paths), "unexpected full operand order or inventory")
    fixed = {p.name: locked(p, locks[p.name]) for p in paths if p.name not in pair}
    for left, live, placed, a, b in rows[:1] if role == "group-baseline" else rows:
        want = [left or locks[pair[0]], placed if role.endswith("-placed") else live or locks[pair[1]]]
        try:
            for name, expected in zip(pair, want, strict=True):
                locked(paths[names.index(name)], expected)
        except ValueError:
            continue
        return names.index("bridge.cue"), fixed["bridge.cue"], (a, b)
    raise ValueError("unapproved owner pair or placement")


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def verify(stdout, role, expected, tools, owners, sites):
    value = json.loads(stdout, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                       parse_constant=tools["reject_float"])
    require, wrap, cases = tools["require"], owners["wrapper"], value["cases"]
    if role.startswith("r-"):
        opcode, field = expected
        want = wrap(field)
        want["op"] = opcode
        for *path, last in sites:
            parent = cases
            for key in path:
                parent = parent[key]
            require(compact(parent[last]) == compact(want), "complete Right Operand wrapper differs")
            parent[last] = wrap("right")
    else:
        left, right = expected
        for name, tree in owners["group_value"]()["cases"].items():
            target = cases[name]["parts"][1] if name == "unify" else cases[name]
            require(compact(target["args"]) == compact([wrap(left), wrap(right)]), "Group wrapper differs")
            target["args"] = [wrap("left"), wrap("right")]
            require(compact(cases[name]) == compact(tree), "complete Group case differs")
        parts = cases["binaryRuntime"]["parts"]
        require(compact([parts[2], parts[4]]) == compact([wrap(left), wrap(right)]), "Runtime wrappers differ")
        parts[2], parts[4] = wrap("left"), wrap("right")
    require(tools["digest"](compact(value)) == tools["CANONICAL"], "unaffected policy differs")


def run(args):
    oracle, projector, *tail = args
    config = tail[:4]
    claimed, role, action, *argv = tail[4:]
    for path, expected in zip(config, HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != expected:
                raise ValueError("changed adapter helper")
    tools, process, owners, r = (runpy.run_path(p) for p in config)
    require = tools["require"]
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    require(action == "export", "unapproved operation")
    i, bridge, expected = admit(role, argv, tools)
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected bridge projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-owner-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        status, stdout, stderr = process["child"]([oracle, "export", *argv[:i], staged.name, *argv[i + 1:]], env)
    require(status == 0 and stdout and not stderr, "expected complete staged policy")
    verify(stdout, role, expected, tools, owners, r["SITES"])
    sys.stdout.buffer.write(stdout)


if __name__ == "__main__":
    try:
        run(sys.argv[1:])
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"native owner Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
