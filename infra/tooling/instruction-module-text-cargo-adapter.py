"""Stage the exact full-export and incomplete-inspection Module Text calls."""

import json
import resource
import runpy
import stat
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
from subprocess import SubprocessError

HELPERS = (
    "c526e58e59ba192dabb50e7e2161e5884ad0eac124046ca3cb593be9277b3aa4",
    "f78f26f4738707f82aa071e6de18e3fd8212e9e15f0e0db2d92823b1f4ff0a0c",
    "22afb9bf9aa6da8aa31197eb1d38fd5fe79f047f1b7e50ae4824c5e9ae31ef2f",
)
FORWARD = ("schema.cue bridge.cue module.cue core.cue unary.cue policy.cue first.cue step.cue "
           "right.cue operand.cue group.cue runtime.cue binary-placed.cue").split()
# SHA-256 over the compact sorted map from each operand name to its byte hash.
RECEIPTS = {
    "natural-live": "c04f894d75d0a1899eee6f41190c9f871363e22a4c2cc092e1c2321683948f82",
    "natural-placed": "1e9eec8795f51c03a0a05aaf820931738a30b32c2706b708469d6d1c1317a537",
    "left-twice-live": "8c3953bf82e6580bb5a5c2b49579ad6c1967d41584dc8d5bc00ce1e4737ab50c",
    "left-twice-placed": "1a61300171bb7b311ce9540791213495b344f5017f3efcc0551880a972c67107",
    "reverse-cursors-live": "79e6d98d96871fc2140b28bfeea8182395df0d8bf9bdf1de0e9e5186c95bcab7",
    "reverse-cursors-placed": "ea67c6c3b29ef4d13454223d68ae33ed17a5775c629a76137885a2c7a370e919",
    "absent-eval": "e7495f2d6bed6dc2e68801d88f0bcfcb6ded3568eb91267a2b75ee518b294fa5",
    "empty-eval": "14f04bbc2f28e28790310c75953bfd68fc72cb8799cbd5ccec73d7306410266b",
    "header-only-eval": "489127a973c9a8e32f08918cfa8cafd60d884010d91a738601c37bf763da11f6",
    "footer-only-eval": "361d76109274c40075952b52a72052f3a18dade3acde9780c2125607382309a8",
}


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def admit(role, action, argv, tools):
    require, digest = tools["require"], tools["digest"]
    require(role in RECEIPTS, "unapproved Module Text role")
    require(action == ("eval" if role.endswith("-eval") else "export"), "wrong Module Text phase")
    order = FORWARD.copy()
    if role != "absent-eval":
        order.append("provider.cue")
    if role.startswith(("left-twice-", "reverse-cursors-")):
        order.append("context.cue")
    paths = list(map(Path, argv))
    names = [p.name for p in paths]
    require(names in (order, order[::-1]) and all(p.parent == Path.cwd() for p in paths),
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
    require(digest(compact(receipt)) == RECEIPTS[role], "unapproved Module Text provider or context bytes")
    return names.index("bridge.cue"), bridge


def verify(stdout, role, contract, tools, inspection):
    if role.endswith("-eval"):
        inspection["inspect_module"](stdout, role.removesuffix("-eval"), contract)
        return
    value = json.loads(stdout, object_pairs_hook=tools["unique"], parse_float=tools["reject_float"],
                       parse_constant=tools["reject_float"])
    require = tools["require"]
    mod = value["module"]
    field = "left" if role.startswith("left-twice-") else "right"
    op, step = ("lastRule", "previousRule") if role.startswith("reverse-cursors-") else ("firstRule", "nextRule")
    target = value["cases"]["sum"]["args"][1]
    require(mod[0] == {"op": "text", "value": contract["header"] + "\n"}, "Module header differs")
    require(mod[3] == {"op": "text", "value": contract["footer"]}, "Module footer differs")
    require((mod[1], mod[2]["body"][4]) == ({"op": op}, {"op": step}), "Module cursors differ")
    require(target == {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": field}}}, "scoped sum wrapper differs")
    mod[1]["op"], mod[2]["body"][4]["op"], target["value"]["value"]["field"] = "firstRule", "nextRule", "right"
    require(tools["digest"](compact(value)) == tools["CANONICAL"], "unaffected policy differs")


def inspect_child(argv, env, require, stderr_cap):
    # Staged public eval plus helper definitions measured 112,683–116,143
    # bytes, unlike JSON export. This allowance is only for the eight evals.
    stdout_cap = 131072

    def cap_file():
        resource.setrlimit(resource.RLIMIT_FSIZE, (stdout_cap, stdout_cap))

    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        result = subprocess.run(argv, env=env, input=b"", stdout=out, stderr=err,
                                timeout=12, preexec_fn=cap_file, check=False)
        out.seek(0)
        err.seek(0)
        stdout, stderr = out.read(), err.read(stderr_cap)
    require(len(stdout) < stdout_cap and len(stderr) < stderr_cap, "Module Text inspection output exceeded cap")
    return result.returncode, stdout, stderr


def run(args):
    oracle, projector, original, locks, process, inspection, claimed, role, action, *argv = args
    for path, digest in zip((locks, process, inspection), HELPERS, strict=True):
        with Path(path).open("rb") as stream:
            if sha256(stream.read(65537)).hexdigest() != digest:
                raise ValueError("changed adapter helper")
    tools, child, inspect = (runpy.run_path(p) for p in (locks, process, inspection))
    require = tools["require"]
    require(__debug__, "inspection requires assertions")
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    i, bridge = admit(role, action, argv, tools)
    contract = inspect["text_contract"](tools["locked"](Path(original), inspect["TEST"]))
    tools["locked"](Path(projector), tools["PROJECTOR"])
    stage = runpy.run_path(projector)["closed_cases"](bridge)
    require(tools["digest"](stage) == tools["MEET"], "unexpected bridge projection")
    env = {"HOME": str(Path.cwd()), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-text-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        command = [oracle, action, *argv[:i], staged.name, *argv[i + 1:]]
        if action == "eval":
            status, stdout, stderr = inspect_child(command, env, require, tools["LIMIT"])
        else:
            status, stdout, stderr = child["child"](command, env)
    require(status == 0 and stdout and not stderr, "expected successful staged Module Text phase")
    verify(stdout, role, contract, tools, inspect)
    sys.stdout.buffer.write(stdout)


if __name__ == "__main__":
    try:
        run(sys.argv[1:])
    except (ValueError, OSError, AssertionError, KeyError, IndexError, AttributeError, TypeError, SubprocessError) as error:
        print(f"Module Text Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
