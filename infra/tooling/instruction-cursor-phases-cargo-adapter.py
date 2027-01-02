"""Check exact incomplete inspection and malformed Module cursor phases."""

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
    "cef612a7b2d110a3ac7d4dfbb16ada5f109b6b4973509bd4844e28f7ade383bf",
)
ORDER = ("schema.cue bridge.cue module.cue core.cue text.cue unary.cue binary-placed.cue "
         "right.cue operand.cue group.cue runtime.cue").split()
# Exact operand-byte receipts, not sources or evaluated answers.
RECEIPTS = {
    "neither": "cc1fb57a30dc7c0139e552200d6c3e6612f7a9375e90ebd30f788ab31445709a",
    "missing-first": "ad2bc2a8ca622e5ed392470e7e5181c4b0131ab71d531dc099ed565d8c2d8f45",
    "missing-step": "33e55c0923d145a23ca89e0403f1e34401231ba257e542fb60f36ff3c8bb3208",
    "empty-first": "a81c1b2770e979bbfd2c988b571da64923ec8fcbeb39041d85dcb1b98a45dd21",
    "empty-step": "88a94b5ebdc2e34fc8131ec6a90c226475bf580d71cc0d5f521bdfc1a00af503",
    "integer-first": "5464bda1d245b9ba0f844a150aa9a54281e45f8bef18cc3ed30efb72aad29f06",
    "boolean-step": "92faf52c0a7a011e68c32cffb53df50b42733fdf9e5fec37cc13346b56f6bcee",
    "extra-first": "46b5796954fb70f8d845e58a13abd6963cdfd2c24411a2a3fc6c7739138e4a2a",
    "extra-step": "6f1c06793788664a1300c20f4830084c3ff62e6be58167400f79097bf2ca544d",
    "unknown-first": "f7511e19cc304bb3f744e6f471f93cca60a124e63ee38c6625468d000fb17433",
    "unknown-step": "0d46459ffc461b0f068c4e0f45bba864811480a75a797bd0a379a2219e676f48",
}
ABSTRACT = b'"firstRule" | "lastRule" | "nextRule" | "previousRule" | "kind" | "expression"'
INSPECTIONS = {
    "neither": (ABSTRACT, ABSTRACT),
    "missing-first": (ABSTRACT, b'"nextRule"'),
    "missing-step": (b'"firstRule"', ABSTRACT),
    "empty-first": (ABSTRACT, b'"nextRule"'),
    "empty-step": (b'"firstRule"', ABSTRACT),
}
ERRORS = {
    "integer-first": b"#InstructionModuleFirst.op: conflicting values 1 and string (mismatched types int and string):",
    "boolean-step": b"#InstructionModuleStep.op: conflicting values string and false (mismatched types string and bool):",
    "extra-first": b"#InstructionModuleFirst.extra: field not allowed:",
    "extra-step": b"#InstructionModuleStep.extra: field not allowed:",
    "unknown-first": b"#InstructionLowering.module.1: 2 errors in empty disjunction:",
    "unknown-step": b'#InstructionLowering.module.2.op: conflicting values "text" and "whileRules":',
}
FIRST_WITNESS = b'#InstructionLowering.module.1.op: conflicting values "text" and "unknownEndpoint":'


def admit(role, action, argv, tools):
    require, digest = tools["require"], tools["digest"]
    require(role in RECEIPTS, "unapproved cursor phase role")
    require(action == "eval" or (action == "export" and role in ("unknown-first", "unknown-step")),
            "unapproved cursor phase operation")
    order = ORDER.copy()
    if role not in ("neither", "missing-first"):
        order.append("first.cue")
    if role not in ("neither", "missing-step"):
        order.append("step.cue")
    order.append("context.cue")
    paths = list(map(Path, argv))
    names = [p.name for p in paths]
    require(names in (order, order[::-1]) and argv == [str(Path.cwd() / n) for n in names], "unexpected cursor phase operands")
    receipt, bridge = {}, None
    for path in paths:
        require(stat.S_ISREG(path.lstat().st_mode), f"not a regular file: {path.name}")
        with path.open("rb") as stream:
            blob = stream.read(tools["LIMIT"] + 1)
        require(len(blob) <= tools["LIMIT"], f"source bytes exceed cap: {path.name}")
        receipt[path.name] = digest(blob)
        if path.name == "bridge.cue":
            bridge = blob
    require(digest(json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode()) == RECEIPTS[role],
            "unapproved cursor phase fixture bytes")
    return names.index("bridge.cue"), bridge


def verify(role, status, stdout, stderr, require):
    if role in INSPECTIONS:
        require(status == 0 and stdout and not stderr, "expected successful incomplete cursor inspection")
        public = stdout.rsplit(b"\nmodule: [", 1)
        require(len(public) == 2, "missing public Module inspection")
        first, step = INSPECTIONS[role]
        require(re.findall(rb"^    op: +(.+)$", public[1], re.M) == [b'"text"', first, b'"whileRules"', b'"text"']
                and re.findall(rb"^        op: +(.+)$", public[1], re.M) == [b'"kind"', b'"text"', b'"expression"', b'"text"', step],
                "public cursor inspection differs")
    else:
        lines = stderr.splitlines()
        require(status == 1 and not stdout and lines and lines[0] == ERRORS[role]
                and b"#InstructionLowering.aliases." not in stderr,
                "expected exact cursor refusal phase")
        if role == "unknown-first":
            require(lines.count(FIRST_WITNESS) == 1, "expected exact First opcode witness")


def run(args):
    oracle, projector, locks, process, inspection, claimed, role, action, *argv = args
    for path, digest in zip((locks, process, inspection), HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != digest:
                raise ValueError("changed cursor phase adapter helper")
    tools, child, inspect = (runpy.run_path(p) for p in (locks, process, inspection))
    require = tools["require"]
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    i, bridge = admit(role, action, argv, tools)
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected bridge projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-cursor-phase-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        command = [oracle, action, *argv[:i], staged.name, *argv[i + 1:]]
        if role in INSPECTIONS:
            status, stdout, stderr = inspect["inspect_child"](command, env, require, tools["LIMIT"])
        else:
            status, stdout, stderr = child["child"](command, env)
    verify(role, status, stdout, stderr, require)
    sys.stdout.buffer.write(stdout)
    sys.stderr.buffer.write(stderr)
    return status


if __name__ == "__main__":
    try:
        sys.exit(run(sys.argv[1:]))
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"Cursor phase Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
