"""Stage the approved positive Runtime and Group Cargo full exports only."""

import copy
import json
import runpy
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
from subprocess import SubprocessError

HELPERS = (
    "c526e58e59ba192dabb50e7e2161e5884ad0eac124046ca3cb593be9277b3aa4",  # Binary typed locks
    "f78f26f4738707f82aa071e6de18e3fd8212e9e15f0e0db2d92823b1f4ff0a0c",  # bounded child runner
    "f9d294129ff539339e7887677b497161744012abfebe319965fff89b6e3562fd",  # Runtime expectations
    "28c7d33d1ec998f5dc7f6dc0b61e046ef46bb5e00f5c3b3a3bb63505545654c5",  # Group expectations
    "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161",  # Binary expectations
)
ORDERS = {
    "runtime": "schema.cue bridge.cue unary.cue text.cue first.cue step.cue right.cue r.cue group.cue binary.cue runtime.cue core.cue module.cue context.cue".split(),
    "group": "schema.cue bridge.cue core.cue binary-placed.cue unary.cue text.cue first.cue step.cue right.cue operand.cue group.cue module.cue runtime.cue context.cue".split(),
}
BINARY = "b9f386f49a1c1ad1070adc9d6f0f2f9de6d6713106ebecdd826236e1177f1993"
CHANGED_BINARY = "6372b45c3091e11ef8811ca79bd782f6f6924d456ec7bffe23c41d816aa67b0f"
RUNTIME = {
    "d75f70f394fbd32e5ca9c0872b61042eda68d69541f79fd1b06c3081e48f14ab": "left",
    "daf28447d384e1da1f7ea389581a1da70b0316ad9607a2d83c15d62fb750a8f6": "right",
    "4d8acadda2c40101a34eec3e78531505116d9fcf215dd50efc5a15b75176ee4d": "open",
}
GROUP = {
    "b7ef4891e44bab59033b4f7e2b6f261e0c7ac3b22cd0da07ce3525ee36af785f": "left",
    "ca60dd501fb9b01a138682a4fdfe458bac21177a95564ddf29eedfe47247e90c": "method",
}


def decoded(output, tools):
    return json.loads(output, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                      parse_constant=tools["reject_float"])


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def predict(value, route, effect, tools, runtime, group, binary):
    require, digest = tools["require"], tools["digest"]
    tables = binary["expected"]()
    baseline = runtime["runtime_value"](tables, "right")
    cases = value["cases"]
    if route == "runtime":
        want = copy.deepcopy(baseline)
        if effect == "methods":
            for method in want["parts"][0]["cases"].values():
                old = method["value"]
                require(old.startswith("runtime::"), "unexpected independent method")
                method["value"] = "runtime::changed_" + old.removeprefix("runtime::")
        elif effect == "left":
            want["parts"][2] = runtime["wrapper"]("right")
        elif effect == "right":
            want["parts"][4] = runtime["wrapper"]("left")
        elif effect == "open":
            want["parts"][1] = {"op": "text", "value": "["}
        require(compact(cases["binaryRuntime"]) == compact(want), "Runtime tree differs")
        cases["binaryRuntime"] = baseline
    else:
        original = group["group_value"]()
        want = copy.deepcopy(original)
        if effect == "left":
            want["leftOperand"] = group["wrapper"]("right")
            for name, node in want["cases"].items():
                call = node["parts"][1] if name == "unify" else node
                call["args"][0] = want["leftOperand"]
        elif effect == "method":
            want["cases"]["sum"]["path"] = "runtime::changed_sum"
        require(all(compact(cases[k]) == compact(v) for k, v in want["cases"].items()), "Group tree differs")
        require(compact(cases["binaryRuntime"]["parts"][2]) == compact(want["leftOperand"]), "Runtime L differs")
        cases.update(original["cases"])
        cases["binaryRuntime"]["parts"][2] = original["leftOperand"]
    require(digest(compact(value)) == tools["CANONICAL"], "unaffected policy differs")


def admit(route, argv, tools):
    require, digest, locked = tools["require"], tools["digest"], tools["locked"]
    require(route in ORDERS, "unapproved call site")
    paths = list(map(Path, argv))
    names = [p.name for p in paths]
    order = ORDERS[route]
    require(names in (order, order[::-1]) and all(p.parent == Path.cwd() for p in paths),
            "unexpected full operand order or inventory")
    base = tools["SOURCES"]
    locks = dict(base)
    locks.update({"r.cue": base["operand.cue"], "binary.cue": BINARY, "binary-placed.cue": BINARY})
    if route == "runtime":
        variant = "runtime.cue"
        variants = RUNTIME
    else:
        variant = "group.cue"
        variants = GROUP
    effect = "natural"
    source = {}
    for p in paths:
        if p.name == variant:
            for h, label in ((locks[variant], "natural"), *variants.items()):
                try:
                    source[p.name] = locked(p, h)
                except ValueError:
                    continue
                effect = label
                break
            require(p.name in source, f"unapproved live source: {p.name}")
        elif p.name == "binary.cue" and route == "runtime":
            try:
                source[p.name] = locked(p, BINARY)
            except ValueError:
                source[p.name] = locked(p, CHANGED_BINARY)
        else:
            source[p.name] = locked(p, locks[p.name])
    if route == "runtime" and digest(source["binary.cue"]) == CHANGED_BINARY:
        require(effect == "natural", "unapproved mixed Runtime and Binary mutations")
        effect = "methods"
    return names.index("bridge.cue"), source["bridge.cue"], effect


def run(args):
    oracle, projector, *tail = args
    config = tuple(map(Path, tail[:5]))
    claimed, route, action, *argv = tail[5:]
    # First helper establishes the shared input reader and digest contract.
    for path, digest in zip(config, HELPERS, strict=True):
        with path.open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != digest:
                raise ValueError(f"helper bytes changed: {path.name}")
    tools, process, runtime, group, binary = (runpy.run_path(str(p)) for p in config)
    require = tools["require"]
    require(claimed == oracle and Path(oracle).is_absolute(), "wrong candidate tool identity")
    require(action == "export", "unapproved operation")
    index, bridge, effect = admit(route, argv, tools)
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected bridge projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-live-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        status, stdout, stderr = process["child"]([oracle, "export", *argv[:index], staged.name, *argv[index + 1:]], env)
    require(status == 0 and stdout and not stderr, "expected complete live policy")
    predict(decoded(stdout, tools), route, effect, tools, runtime, group, binary)
    sys.stdout.buffer.write(stdout)


if __name__ == "__main__":
    try:
        run(sys.argv[1:])
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"live instruction Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
