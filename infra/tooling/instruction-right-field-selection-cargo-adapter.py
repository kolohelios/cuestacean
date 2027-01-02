"""Check the current live/selected Right Field cases and their typed inputs."""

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
    "df7e04c28806c410dbfe676c5762800d88c0c6333d7dc30ae7cfca8d309c53d9",
)
ORDER = ("schema.cue bridge.cue core.cue binary-placed.cue unary.cue text.cue first.cue step.cue "
         "right.cue module.cue operand.cue group.cue runtime.cue context.cue").split()
INPUTS = {
    "selected-natural": "d4de7077783065d74e7f70c40ec8cc7768fcc542a48e829ce4a768ffa778682c",
    "live-natural": "64f915f154686c54479182817e82b54560e23e00d673764b1259309b2853ef06",
    "live-forced": "950d51731c022f87845d6a67964c558f66bf6be933649df4aea6a4e740f48c28",
    "selected-forced": "60543b995c5ad7840bbb0ded71bed25a6bb5cc4bdb41f41e193791d868274dc7",
    "left-selected": "f7b751f524acf2e3eb54874caf4f73108d6ac2e894323be1487079b79ffa7c46",
    "left-live": "520d796d6b3e84f5f1208deb1327edabbcf43c428d1159960478bc1a6a195f61",
    "value-selected": "77063abdc658fccd356a0f264464bfa1e9963afe3a674d62095210843e2c9fc6",
    "value-live": "d81396c352b816bb6efbd46d6b02d48dcd18b498a59e5561b9be43dbf981ebfd",
    "empty": "481cd6bc0ed7d3057c56f240469c215ab6ad92bf2b5432b080ffe778821165f9",
    "long": "d1186407cf10dbe19b1439a048407fd23c8aa880affbe8906dbf7af07fb5eabd",
}


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def admit(role, action, argv, tools):
    require, digest = tools["require"], tools["digest"]
    require(role in INPUTS and action == "export", "unapproved Right Field selection role or operation")
    paths = list(map(Path, argv))
    names = [p.name for p in paths]
    require(names in (ORDER, ORDER[::-1]) and argv == [str(Path.cwd() / n) for n in names],
            "unexpected Right Field selection operands")
    receipt, bridge = {}, None
    for path in paths:
        require(stat.S_ISREG(path.lstat().st_mode), f"not a regular file: {path.name}")
        with path.open("rb") as stream:
            blob = stream.read(tools["LIMIT"] + 1)
        require(len(blob) <= tools["LIMIT"], f"source bytes exceed cap: {path.name}")
        receipt[path.name] = digest(blob)
        if path.name == "bridge.cue":
            bridge = blob
    require(digest(compact(receipt)) == INPUTS[role], "unapproved Right Field selection fixture bytes")
    return names.index("bridge.cue"), bridge


def verify(role, status, stdout, stderr, tools, recipe, sites):
    require = tools["require"]
    if role in ("selected-forced", "empty"):
        heading = recipe["LEAF" if role == "selected-forced" else "EMPTY"].encode()
        require(status == 1 and not stdout and stderr.startswith(heading + b"\n"), "expected exact Right Field selection refusal")
        return
    require(status == 0 and stdout and not stderr, "expected complete Right Field selection policy")
    field = "x" * 129 if role == "long" else role.split("-")[0] if role.startswith(("left-", "value-")) else "right"
    value = json.loads(stdout, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                       parse_constant=tools["reject_float"])
    recipe["verify"](value, sites, field, role == "live-forced", compact, role)


def run(args):
    oracle, projector, original, locks, process, replay, claimed, role, action, *argv = args
    for path, digest in zip((locks, process, replay), HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != digest:
                raise ValueError("changed Right Field selection adapter helper")
    tools, child, recipe = (runpy.run_path(p) for p in (locks, process, replay))
    require = tools["require"]
    require(__debug__, "Right Field diagnostic and tree checks require assertions")
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    i, bridge = admit(role, action, argv, tools)
    original_test = tools["locked"](Path(original), recipe["TEST"]).decode()
    inventory = original_test.split("const SITES:", 1)[1].split("fn executable", 1)[0]
    leaves = re.findall(r'"(/cases/[^"\n]+)"', inventory)
    require(len(leaves) == len(set(leaves)) == 9 and all(p.endswith("/value/value/field") for p in leaves),
            "unexpected Right Field site inventory")
    sites = tuple(tuple(p.split("/")[1:-3]) for p in leaves)
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected Right Field bridge projection")
    if role == "selected-forced":
        # Select the local-list diagnostic directly; never retry after a refusal.
        stage = recipe["local_sum"](stage)
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-right-selection-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        status, stdout, stderr = child["child"]([oracle, action, *argv[:i], staged.name, *argv[i + 1:]], env)
    verify(role, status, stdout, stderr, tools, recipe, sites)
    sys.stdout.buffer.write(stdout)
    sys.stderr.buffer.write(stderr)
    return status


if __name__ == "__main__":
    try:
        sys.exit(run(sys.argv[1:]))
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"Right Field selection Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
