"""Check the bounded Right Operand bypasses and full-policy input phases."""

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
)
INPUTS = {
    "bypass-missing-R": "937c6df695423b134a2212a3aaaf47c4379d8f42b6457c35bb7764efea576e2a",
    "bypass-missing-Right": "148db4b292e6ac4d4c87239cc77f786ad9fbfc8e312bff89c48dcd1acafaa2da",
    "unknown-op": "328a31472b36917df773530c3132f8e2e1adbc79a53eae13639358fd0a054ed6",
    "unknown-value.op": "9f68abae93318c127877894073291a2a71ce26cb586066287435eca880d500e6",
    "unknown-value.value.op": "ef475bc0dc681d7e7d0978c7b19cba0615124269bd6f11c71b8ae8f4d5e2b631",
    "long-field": "82b765970cf42b904eebe1ee9b61733883a597d38778e540ee74493ab4b20173",
    "empty-field": "e17ea61cac2aca510875f075d7795572389b51dd50c6590dcfaedd307b5776a6",
    "shell-prepare": "c4100777f8f53109c69b8ce961ab838e70b74ee3f1d7a97d0e70ac5179cc28cc",
}
PREFIX = "schema.cue bridge.cue core.cue binary-placed.cue unary.cue text.cue first.cue step.cue".split()
SUFFIX = "module.cue group.cue runtime.cue context.cue".split()
ENCLOSING = b"#InstructionLowering.cases.binaryRuntime: 9 errors in empty disjunction:\n"
ALL_LEFT = "af396f28396c425793e3feac9a9e0ab574ce0cf317cfc579da9c1c93ae8648ff"
SITES = (("binaryRuntime", "parts", 4), ("unify", "parts", 1, "args", 1),
         *((n, "args", 1) for n in ("sum", "less", "lessEqual", "greater", "greaterEqual", "notEqual", "remainder")))


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def admit(role, action, argv, tools):
    require, digest = tools["require"], tools["digest"]
    require(role in INPUTS and action == "export", "unapproved Right Operand phase role or operation")
    owners = ["right.cue"] if role == "bypass-missing-R" else ["operand.cue"] if role == "bypass-missing-Right" else ["right.cue", "operand.cue"]
    order = PREFIX + owners + SUFFIX
    paths = list(map(Path, argv))
    names = [p.name for p in paths]
    require((names == order or (role != "shell-prepare" and names == order[::-1]))
            and argv == [str(Path.cwd() / n) for n in names], "unexpected Right Operand phase operands")
    receipt, bridge = {}, None
    for path in paths:
        require(stat.S_ISREG(path.lstat().st_mode), f"not a regular file: {path.name}")
        with path.open("rb") as stream:
            blob = stream.read(tools["LIMIT"] + 1)
        require(len(blob) <= tools["LIMIT"], f"source bytes exceed cap: {path.name}")
        receipt[path.name] = digest(blob)
        if path.name == "bridge.cue":
            bridge = blob
    require(digest(compact(receipt)) == INPUTS[role], "unapproved Right Operand phase fixture bytes")
    return names.index("bridge.cue"), bridge


def verify(role, status, stdout, stderr, tools):
    require = tools["require"]
    if role.startswith("unknown-") or role == "empty-field":
        require(status == 1 and not stdout and stderr.startswith(ENCLOSING), "expected enclosing Right Operand refusal")
        return
    require(status == 0 and stdout and not stderr, "expected complete Right Operand policy")
    value = json.loads(stdout, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                       parse_constant=tools["reject_float"])
    if role == "long-field":
        for path in SITES:
            node = value["cases"]
            for key in path:
                node = node[key]
            require(node == {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": "x" * 129}}},
                    "long-input Right Operand wrapper differs")
            node["value"]["value"]["field"] = "right"
    require(tools["digest"](compact(value)) == (tools["CANONICAL"] if role == "long-field" else ALL_LEFT),
            "complete Right Operand policy differs")


def run(args):
    oracle, projector, locks, process, claimed, role, action, *argv = args
    for path, digest in zip((locks, process), HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != digest:
                raise ValueError("changed Right Operand phase adapter helper")
    tools, child = (runpy.run_path(p) for p in (locks, process))
    require = tools["require"]
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    i, bridge = admit(role, action, argv, tools)
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected Right Operand bridge projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-operand-phase-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        status, stdout, stderr = child["child"]([oracle, action, *argv[:i], staged.name, *argv[i + 1:]], env)
    verify(role, status, stdout, stderr, tools)
    sys.stdout.buffer.write(stdout)
    sys.stderr.buffer.write(stderr)
    return status


if __name__ == "__main__":
    try:
        sys.exit(run(sys.argv[1:]))
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"Right Operand phase Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
