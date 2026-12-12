"""Candidate-only full exports for the approved Binary and Core source effects."""

import json
import runpy
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
from subprocess import SubprocessError

HELPERS = (
    "c526e58e59ba192dabb50e7e2161e5884ad0eac124046ca3cb593be9277b3aa4",  # source locks
    "f78f26f4738707f82aa071e6de18e3fd8212e9e15f0e0db2d92823b1f4ff0a0c",  # bounded child
    "17b20a56aa8c50a78a719b1abd70981697e4a549b37bd891e3366c14232b1fc1",  # exact JSON
    "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161",  # Binary expectations
    "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e",  # Core baseline
    "006ac92667c33f10a85840c5da9b731535cd7f28f5a976caf1c1c9a7ae7c9736",  # Core source effects
)
CORE_ORDER = "schema.cue bridge.cue binary-placed.cue unary.cue text.cue module.cue first.cue step.cue right.cue operand.cue group.cue runtime.cue context.cue".split()
CORE_BINARY = "35922c2b5180947e90abab639599c6dd802746a8b1e24e2f1dc4d5063f30d5ea"
BINARY = {
    "6beaf311e0e7679cb3839a44891f61e510f98990052b48edfe7c38afc35e4697": "key-swap",
    "c0c061a0cdb2e6197e51bda367e93b56009ccdba60372db0ab97e4eac61c9a65": "method",
    "8f7ec34563810624090e20e810b191fcdcab4faa486f669543517e02afe240be": "affix",
}
CORE_DATA = {
    "ff29a62da48af10fe11c9d30b19f818994ee85d36d2b6b5bc43c4d81d9b146ae": "node",
    "f616e3ec6386f1bb61c3ffc9787e85345c384cadc84c0fc24cbc9eaa35bcbae8": "field",
    "54ca96ea9de998121c130b571d3fa8080ef4e42016d04ae00b2ca550a86e8e7d": "context",
    "848edcdab7523e88ba3973a77803f85efe29316b5ed08b1b535b760d696fac9a": "wrapped-value",
}


def admitted(path, variants, tools):
    for digest, label in variants.items():
        try:
            return tools["locked"](path, digest), label
        except ValueError:
            continue
    raise ValueError(f"unapproved provider bytes: {path.name}")


def setup(route, argv, tools, core_source, core, effects):
    require, locked, digest = tools["require"], tools["locked"], tools["digest"]
    paths = list(map(Path, argv))
    names = [path.name for path in paths]
    locks = dict(tools["SOURCES"])
    require(all(path.parent == Path.cwd() for path in paths), "operand outside probe directory")
    if route == "binary":
        order = list(locks)
        require(names in (order, order[::-1]), "unexpected Binary operand order or inventory")
        effect_path = "placed.cue"
        variants = BINARY
    else:
        require(route == "core", "unapproved source-effect route")
        native = names == CORE_ORDER + ["body.json"]
        require(native or names == ["body.cue", *CORE_ORDER[::-1]], "unexpected Core producer or operand order")
        locks["binary-placed.cue"] = CORE_BINARY
        effect_path = "body.json" if native else "body.cue"
        base = core["baseline"]()
        source = locked(core_source, effects["SOURCE"])
        choices = list(effects["variants"](source, base))
        variants = CORE_DATA if native else {digest(data): label for label, data, _ in choices}
    source = {}
    for path in paths:
        if path.name == effect_path:
            source[path.name], label = admitted(path, variants, tools)
        else:
            source[path.name] = locked(path, locks[path.name])
    if route == "core":
        expected = next(want for name, _, want in choices if name == label)
        if native:
            require(core["encoded"](json_load_exact(source[effect_path], tools)) == core["encoded"](expected),
                    "native Core value differs")
    else:
        expected = label
    return names.index("bridge.cue"), source["bridge.cue"], expected


def json_load_exact(data, tools):
    return json.loads(data, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                      parse_constant=tools["reject_float"])


def whole(value, route, effect, tools, exact, binary, core):
    require, compact = tools["require"], exact["compact"]
    cases = value["cases"]
    if route == "binary":
        base = binary["expected"]()
        want = binary["expected"]()["select"]
        methods = want["cases"]
        if effect == "key-swap":
            methods["index"], methods["difference"] = methods["difference"], methods["index"]
        elif effect == "method":
            methods["index"]["value"] = "runtime::changed_index"
        elif effect == "affix":
            for method in methods.values():
                method["value"] = "changed::" + method["value"].removeprefix("runtime::") + "_suffix"
        else:
            raise ValueError("unknown Binary source effect")
        require(compact(cases["binaryRuntime"]["parts"][0]) == compact(want), "Binary whole selector differs")
        require(all(value["aliases"][name] == label for name, label in base["aliases"].items()), "Binary aliases differ")
        cases["binaryRuntime"]["parts"][0] = base["select"]
    else:
        require(all(compact(cases[name]) == compact(data) for name, data in effect["cases"].items()), "Core whole tree differs")
        cases.update(core["baseline"]()["cases"])
    require(tools["digest"](compact(value)) == tools["CANONICAL"], "unaffected policy differs")


def run(args):
    oracle, projector, core_source, *tail = args
    config = list(map(Path, tail[:6]))
    claimed, route, action, *argv = tail[6:]
    for path, expected in zip(config, HELPERS, strict=True):
        with path.open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != expected:
                raise ValueError(f"helper bytes changed: {path.name}")
    tools, process, exact, binary, core, effects = (runpy.run_path(str(path)) for path in config)
    require = tools["require"]
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    require(action == "export", "unapproved operation")
    i, bridge, expected = setup(route, argv, tools, Path(core_source), core, effects)
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected bridge projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-native-effects-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        status, stdout, stderr = process["child"]([oracle, "export", *argv[:i], staged.name, *argv[i + 1:]], env)
    require(status == 0 and stdout and not stderr, "expected complete staged policy")
    whole(json_load_exact(stdout, tools), route, expected, tools, exact, binary, core)
    sys.stdout.buffer.write(stdout)


if __name__ == "__main__":
    try:
        run(sys.argv[1:])
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"native-effects Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
