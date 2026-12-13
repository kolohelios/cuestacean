"""Verify just the reviewed native Runtime full-export tuples."""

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
    "8212cf696ed3eeb189e429408e626fe5da76b5b11dcaf3384e996bb2f053bf3b",
    "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161",
    "1b13e82776479e011dfc839135146a7f9db34c39cbfc56a8b7a6f2ee81e35906",
)
ORDER = ("schema.cue bridge.cue core.cue binary.cue r.cue group.cue runtime.cue right.cue "
         "unary.cue text.cue module.cue first.cue step.cue context.cue").split()
BINARY = "b9f386f49a1c1ad1070adc9d6f0f2f9de6d6713106ebecdd826236e1177f1993"
PLACED = {
    "r.cue": "29fb234ee3a6fadae39917f287c56a229f9552c62eb994dfa50b1f26fc2af435",
    "group.cue": "f0400711f9a1f0463f6295eaca86ce3312a3e28ca80935492c3634df3f849f27",
    "runtime.cue": "54fe681d5ae3594101bb21bc61d87454ad5afccc7529c3f0e6a40b2d9b930b41",
    "right.cue": "9b6717c7988a8c095ca3de2dee2dd7f9a843f1ce6060a46ab351e9d230698f77",
}
# Deltas from original bytes; indexes follow the checked Rust mutation loop.
# The Binary bytes are imported from native DATA in both routes.
BINARY_EFFECTS = {
    3: "f4484dd841a5eb0bc2e3d8db13ef5e51cc71dbe0b0451986d986c8fc93aa0f3d",
    4: "6beaf311e0e7679cb3839a44891f61e510f98990052b48edfe7c38afc35e4697",
}
LIVE_EFFECTS = {
    1: {"runtime.cue": "26bb84892679de7924a8e957c4abbc18dda34845932ff5f3111dabae2f6d15ba"},
    2: {"runtime.cue": "4cedf2b6e1853181b16afa5a76114bd0abe2729537e3040c13e4b8de31103304"},
    5: {"group.cue": "b7ef4891e44bab59033b4f7e2b6f261e0c7ac3b22cd0da07ce3525ee36af785f"},
    6: {"r.cue": "a7c63b0647b1139d981cb126cb765e4a6bec8ea42476d1b9c9f65356eea84b82"},
}
PLACED_EFFECTS = {
    1: {"runtime.cue": "41b8e1ad88a780b70622c5ba2bbb6908ffb291a405b516f9e44a256c02fbfef9"},
    2: {"runtime.cue": "ad45d09454c94bcd7a20bab328678b26b7d38367833f807c445fa2c657776caa"},
    3: {"runtime.cue": "93510391669844f16b7a4b84ab1a2a3214feb39d43f9988b70ca427bc88f7913"},
    4: {"runtime.cue": "5b42a169f052c0f6072e9160341b5b1a7629c48bba78cfc07dc9544e018b2c44"},
    5: {
        "group.cue": "97b0fd10d3b0411295f2f6f61f48c6d255451809554081013dc134cef524b50a",
        "runtime.cue": "ad45d09454c94bcd7a20bab328678b26b7d38367833f807c445fa2c657776caa",
    },
    6: {
        "r.cue": "fc333afb6e0c859075d55f2230e2b336c450c2ad4218c454a13dbd937ab87e1e",
        "group.cue": "32a6b89532b635e3fdcdb3a3303cbd7b681d2f4d1f7c8ca85ce43305e06207e3",
        "runtime.cue": "802a3ccde43c722ea3ceb2002ef585dbbe853d6f01a041064657892c01a20aec",
    },
}


def admit(role, effect, argv, tools):
    require, locked = tools["require"], tools["locked"]
    orders = {
        "baseline": (ORDER,), "live": (ORDER, ORDER[::-1]), "placed": (ORDER, ORDER[::-1]),
        "preparation-live": (ORDER,), "preparation-placed": (ORDER[::-1],),
    }
    require(role in orders, "unapproved native Runtime role")
    allowed = tuple(map(str, range(7))) if role in ("live", "placed") else ("0",)
    require(effect in allowed, "unapproved source effect")
    effect = int(effect)
    paths = list(map(Path, argv))
    names = [p.name for p in paths]
    require(names in orders[role] and all(p.parent == Path.cwd() for p in paths),
            "unexpected full operand order or inventory")
    locks = tools["SOURCES"] | {"binary.cue": BINARY_EFFECTS.get(effect, BINARY), "r.cue": tools["SOURCES"]["operand.cue"]}
    if role in ("placed", "preparation-placed"):
        locks.update(PLACED | PLACED_EFFECTS.get(effect, {}))
    else:
        locks.update(LIVE_EFFECTS.get(effect, {}))
    source = {p.name: locked(p, locks[p.name]) for p in paths}
    return names.index("bridge.cue"), source["bridge.cue"], effect


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def verify(stdout, effect, tools, owners, runtime, tables, group):
    value = json.loads(stdout, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                       parse_constant=tools["reject_float"])
    binary = tables["expected"]()
    methods = binary["select"]["cases"]
    if effect == 3:
        methods["difference"]["value"] = "runtime::sum"
    elif effect == 4:
        methods["index"], methods["difference"] = methods["difference"], methods["index"]
    left, right = ("right" if effect == 5 else "left"), ("left" if effect == 6 else "right")
    wrapper = owners["wrapper"]
    expected = runtime["runtime_tree"](binary, "right" if effect == 2 else left, right, "( " if effect == 1 else "(", wrapper)
    cases = value["cases"]
    require = tools["require"]
    require(compact(cases["binaryRuntime"]) == compact(expected), "complete Runtime differs")
    group_cases = group["expected"](owners, left, right)["cases"]
    require(all(compact(cases[name]) == compact(want) for name, want in group_cases.items()), "complete Group differs")
    cases["binaryRuntime"] = runtime["runtime_tree"](tables["expected"](), "left", "right", "(", wrapper)
    cases.update(group["expected"](owners, "left", "right")["cases"])
    require(tools["digest"](compact(value)) == tools["CANONICAL"], "unaffected policy differs")


def run(args):
    oracle, projector, *tail = args
    config = tail[:6]
    claimed, role, effect, action, *argv = tail[6:]
    for path, expected in zip(config, HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != expected:
                raise ValueError("changed adapter helper")
    tools, process, owners, runtime, tables, group = (runpy.run_path(p) for p in config)
    require = tools["require"]
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    require(action == "export", "unapproved operation")
    i, bridge, effect = admit(role, effect, argv, tools)
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected bridge projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-runtime-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        status, stdout, stderr = process["child"]([oracle, "export", *argv[:i], staged.name, *argv[i + 1:]], env)
    require(status == 0 and stdout and not stderr, "expected complete staged policy")
    verify(stdout, effect, tools, owners, runtime, tables, group)
    sys.stdout.buffer.write(stdout)


if __name__ == "__main__":
    try:
        run(sys.argv[1:])
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"native Runtime Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
