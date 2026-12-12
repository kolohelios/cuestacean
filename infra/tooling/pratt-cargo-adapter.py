"""Stage the approved candidate-only Pratt Cargo export calls; setup exits 125."""

import copy
import json
import os
import resource
import runpy
import stat
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

LIMIT = 65536
ANCHORS = {
    "probe": "233a6a44eb339a9547278207f6fd80b6cde84479d394499d8e466784b8fff517",
    "stager": "439f28530647b637bae3403f143b626c4d23c71040a26018b8b39a0995110620",
    "owners": "487cf935e81c154fbc1d2f6ff7c2c70f6647de1479c196bceccc0bdcc4f6fd1b",
    "consumers": "ac2671591f1954fbc70d2c6c88e4bdcbc64a785367643d38af1924b0ff27f499",
    "slots": "75f3d4a11ceb88bbf32372f3de629e5859bab5cc7666f328ceff8afb9d719b6a",
    "named": "06c81eea1bcf93cbaf2635c5bd594903b890e69063a276d9276c3b4fa03eda16",
}
RENAMED = "86c24f080bba5f03613f747890adeb7c96a8f1990e99c9903b38da35d451d627"
TABLES = "025e97e6342c61d8a20f69a35d9bb15869b2690b243fee74cc49de3252f4001c"
BASE = ("schema.cue", "bridge.cue", "selector.cue")
OWNERS = ("body.cue", "add.cue", "tables.cue")
RENAME = (("#PrattLoweringBody", "#OtherBody"), ("let L", "let LeftLeaf"),
          ("let R", "let RightLeaf"), ("[L,", "[LeftLeaf,"), (", R]", ", RightLeaf]"))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def read(path):
    require(stat.S_ISREG(path.lstat().st_mode), f"not a regular operand: {path.name}")
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    require(len(data) <= LIMIT, f"oversized operand: {path.name}")
    return data


def locked(path, wanted):
    data = read(path)
    require(digest(data) == wanted, f"source bytes changed: {path.name}")
    return data


def tuple_role(route, paths):
    require(len(paths) <= 7 and len(set(paths)) == len(paths), "invalid operand inventory")
    require(all(path.parent == Path.cwd() for path in paths), "operands must belong to the current probe directory")
    names = tuple(path.name for path in paths)
    reverse = names[-1:] == BASE[:1]
    forward = names[::-1] if reverse else names
    require(forward[:3] == BASE, "unexpected operand order")
    tail = forward[3:]
    force = tail[-1:] == ("context.cue",)
    files = tail[:-1] if force else tail
    if route == "guard":
        require(files == OWNERS and not (force or reverse), "unexpected guard tuple")
    elif route == "policy":
        require(files == OWNERS or not force and files == ("renamed-body.cue", *OWNERS[1:]), "unexpected policy tuple")
    elif route == "owners":
        require(not force and not reverse and files in (("body.cue", "tables.cue"), OWNERS[:2]), "unexpected owner omission")
    elif route == "tables":
        require(files[:2] == OWNERS[:2] and (files[2:] in (("raw-tables.cue",), ("native-tables.json",))
                or not force and files[2:] in ((), ("missing.json",))), "unexpected Tables tuple")
    else:
        raise ValueError("unapproved call site")
    return dict(zip(names, paths, strict=True)), files, force, reverse


def project(config, route, paths):
    slots_path, test_path = config[6:]
    helpers = {}
    for name, path in zip(ANCHORS, config[:6], strict=True):
        locked(path, ANCHORS[name])
        helpers[name] = runpy.run_path(str(path))
    probe, stager, owners, consumers, slotlib, named = helpers.values()
    inputs, files, force, reverse = tuple_role(route, paths)
    locks = {n: value[1] for n, value in owners["SOURCES"].items()}
    locks.update({"context.cue": stager["LOCKED_SOURCE"]["pratt-lowering-no-increment.cue"],
                  "renamed-body.cue": RENAMED, "raw-tables.cue": locks["tables.cue"], "native-tables.json": TABLES})
    data = {n: locked(path, locks[n]) for n, path in inputs.items() if n != "missing.json"}
    renamed = data.get("renamed-body.cue")
    if renamed is not None:
        body = renamed.decode()
        for original, changed in RENAME:
            body = body.replace(changed, original)
        require(digest(body.encode()) == locks["body.cue"], "renamed Body inverse changed")
    else:
        body = data["body.cue"].decode()
    sources = {probe["BRIDGE"]: data["bridge.cue"].decode(), probe["SELECTORS"]["canonical"]: data["selector.cue"].decode(),
               probe["BODY"]: body}
    if "add.cue" in files:
        sources[probe["ADD"]] = data["add.cue"].decode()
    for key in ("tables.cue", "raw-tables.cue"):
        if key in files:
            sources[probe["TABLES"]] = data[key].decode()
    expected_field = None
    variant = {}
    if route == "owners":
        variant = {"omit": probe["ADD"] if "add.cue" not in files else probe["TABLES"]}
        expected_field = "cases.add" if "add.cue" not in files else "aliases.parseGroup"
    elif route == "tables" and "raw-tables.cue" not in files:
        variant = {"omit": probe["TABLES"]}
        operand = files[2] if len(files) == 3 else None
        if operand is None:
            expected_field = "aliases.parseGroup"
        else:
            if operand == "missing.json":
                tree, fields = slotlib["expected_tables"](locked(test_path, slotlib["TABLES"]))
                partial = read(inputs[operand])
                for section, name in fields:
                    omitted = copy.deepcopy(tree)
                    del omitted[section][name]
                    if partial == consumers["canonical"](omitted):
                        expected_field = f"{section}.{name}"
                        break
                require(expected_field is not None, "unapproved partial Tables bytes")
            variant["context"] = stager["object_operand"](inputs[operand])
    slots = locked(slots_path, owners["SLOTS"]).decode()
    projection = probe["Projection"](sources, slots)
    rendered = (projection.render("canonical", **variant) if renamed is None
                else consumers["renamed_projection"](probe, projection, body, renamed.decode()))
    return named["named_definition"](rendered, probe), expected_field, force, reverse, probe["POLICY_RECEIPTS"]


def child(command, env, *, data=b""):
    def cap():
        resource.setrlimit(resource.RLIMIT_FSIZE, (LIMIT, LIMIT))
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        result = subprocess.run(command, env=env, input=data, stdout=stdout, stderr=stderr,
                                preexec_fn=cap, timeout=12, check=False)
        stdout.seek(0)
        stderr.seek(0)
        output, diagnostic = stdout.read(), stderr.read()
    require(len(output) < LIMIT and len(diagnostic) < LIMIT, "child output exceeded cap")
    return result.returncode, output, diagnostic


def run(args):
    oracle, jq, *tail = args
    require(len(tail) >= 14, "incomplete adapter invocation")
    config = tuple(map(Path, tail[:8]))
    claimed, route, action, *actual = tail[8:]
    require(oracle == claimed and Path(oracle).is_absolute(), "wrong candidate tool identity")
    require(action == "export", "unapproved operation")
    stage, expected, force, reverse, receipts = project(config, route, list(map(Path, actual)))
    env = {"HOME": str(Path.cwd() / "home"), "PATH": "/unusable", "CUE_REGISTRY": "none"}
    with tempfile.NamedTemporaryFile(prefix="qualified-pratt-", suffix=".cue", dir=Path.cwd()) as staged:
        staged.write(stage)
        staged.flush()
        paths = {Path(name).name: name for name in actual}
        operands = [paths["schema.cue"], staged.name, paths["selector.cue"]]
        if force:
            operands.append(paths["context.cue"])
        status, output, diagnostic = child([oracle, "export", *(operands[::-1] if reverse else operands)], env)
    if expected:
        require(status == 1 and not output and diagnostic.startswith(f"{expected}: incomplete value ".encode()),
                "unexpected candidate refusal phase or field")
    else:
        require(status == 0 and output and not diagnostic, "expected complete candidate policy")
        normalized, sorted_json, rejected = child([jq, "-S", "."], env, data=output)
        receipt = receipts["no-increment" if force else "canonical"][1]
        require(normalized == 0 and not rejected and digest(sorted_json) == receipt, "candidate whole policy differs")
    sys.stdout.buffer.write(output)
    sys.stderr.buffer.write(diagnostic)
    return status


if __name__ == "__main__":
    try:
        sys.exit(run(sys.argv[1:]))
    except (ValueError, OSError, AssertionError, KeyError, subprocess.SubprocessError) as error:
        print(f"Pratt Cargo adapter setup/contract failure: {error}", file=sys.stderr)
        sys.exit(125)
