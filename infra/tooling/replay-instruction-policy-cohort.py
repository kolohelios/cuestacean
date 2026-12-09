"""Replay the canonical complete policy cohort and its original Go contexts."""

import copy
import hashlib
import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

TEST = "6c696d87a372a27f80adcef46c57a968fde8041e185e68e6e3d0601a25a8f4b0"
LOCKS = (
    "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e",
    "ba5e1e57a8f36f3036b74ed67d5ce9bbb5b41413ee4c6da9f359153a9e4ff161",
    "28c7d33d1ec998f5dc7f6dc0b61e046ef46bb5e00f5c3b3a3bb63505545654c5",
    "a23accdf852e615fd064cfaec628f334f58d7dfa8baed026d91c5d315982b24c",
    "f9d294129ff539339e7887677b497161744012abfebe319965fff89b6e3562fd",
)
COMPOSER = "4ef1cbfac884f91ec2bb21a6b4cf07336b17fb251d557888a79a3cb15e8013c7"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
STAGED = "instruction-verifier-meet.cue"


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Receipt:
    """Each invocation owns its inputs; all invocations in a role share an empty HOME."""

    def __init__(self, tool, root, lane):
        self.tool, self.home, self.lane = tool, root / "home", lane
        self.home.mkdir(parents=True)
        self.rows = []

    def run(self, case, phase, argv, files, reverse=False, *, program=None, refuse=None):
        cwd = self.home.parent / f"attempt-{len(self.rows)}"
        cwd.mkdir()
        names = list(files)
        if reverse:
            names.reverse()
        for name, data in files.items():
            (cwd / name).write_bytes(data)
        flags = [*argv, *([str(program)] if program is not None else [])]
        result = subprocess.run([self.tool, *flags, *(cwd / n for n in names)], cwd=cwd,
                                env={"HOME": str(self.home), "PATH": "/nonexistent"}, input=b"",
                                capture_output=True, timeout=15, check=False)
        if refuse is None:
            assert result.returncode == 0 and result.stdout and not result.stderr, (self.lane, case, phase, result.returncode, result.stderr[:400])
        else:
            assert result.returncode == 1 and not result.stdout and result.stderr.decode().splitlines()[0] == refuse, (self.lane, case, phase, result.returncode, result.stderr[:400])
        row = {"lane": self.lane, "case": case, "phase": phase,
               "argv": [*argv, *([program.name] if program else []), *names],
               "inputSha256": [digest(files[n]) for n in names], "status": result.returncode,
               "stdoutSha256": digest(result.stdout), "stderrSha256": digest(result.stderr), "heading": refuse}
        if program:
            row["programSha256"] = digest(program.read_bytes())
        self.rows.append(row)
        return result.stdout


def expected(test, code, table, group, unary, runtime):
    header, = re.findall(r'const HEADER: &str = concat!\(\n(.*?)\n\);', test.decode(), re.S)
    footer, = re.findall(r'const FOOTER: &str = (".*?");\n', test.decode())
    header = "".join(json.loads("[" + header + "]"))
    footer = json.loads(footer)
    module = {"module": [
        {"op": "text", "value": header}, {"op": "firstRule"}, {"op": "whileRules", "body": [
            {"op": "kind"}, {"op": "text", "value": " => "}, {"op": "expression"},
            {"op": "text", "value": ",\n"}, {"op": "nextRule"},
        ]}, {"op": "text", "value": footer},
    ]}
    first, step = {"op": "firstRule"}, {"op": "nextRule"}
    stages = (code, unary, {"cases": group["cases"]},
              {"formatVersion": 1, "aliases": table["aliases"], "cases": {"binaryRuntime": runtime}}, module)
    checks = ({"field": "right"}, {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": "right"}}},
              group, table, runtime, {"header": header.removesuffix("\n"), "footer": footer}, first, step, module)
    return checks, stages


def pair(r, case, phase, owner, other, reverse=False):
    flags = ["export"] if r.lane != "native" else []
    assert len(owner) + len(other) <= 65536
    out = r.run(case, phase, flags, {"ordinary.cue": owner, "unrelated.cue": other}, reverse)
    assert len(out) <= 65536
    return out


def adapter(root, *values):
    return root + b"".join(b"\n#Instruction" + name.encode() + b": " + blob for name, blob in values)


def chain(api, s, checks, parts):
    def produce(name, root):
        return pair(api, "chain", name, s[name], root)

    right = produce("RIGHT", s["RIGHT_ROOT"])
    operand = produce("OPERAND", adapter(s["OPERAND_ROOT"], ("RightField", right)))
    group = produce("GROUP", adapter(s["GROUP_ROOT"], ("RightOperand", operand)))
    binary = produce("BINARY", s["PACKAGE"])
    runtime = produce("RUNTIME", adapter(s["RUNTIME_ROOT"], ("BinaryTables", binary), ("OperandCases", group), ("RightOperand", operand)))
    text, first, step = (produce(k, s[k + "_ROOT"]) for k in ("TEXT", "FIRST", "STEP"))
    module = produce("MODULE", adapter(s["MODULE_ROOT"], ("ModuleText", text), ("ModuleFirst", first), ("ModuleStep", step)))
    assert tuple(map(json.loads, (right, operand, group, binary, runtime, text, first, step, module))) == checks
    group_adapter = adapter(s["PACKAGE"], ("OperandCases", group))
    shell_adapter = adapter(s["PACKAGE"], ("BinaryTables", binary), ("BinaryRuntime", runtime))
    blobs = (produce("CORE", s["PACKAGE"]), produce("UNARY", s["PACKAGE"]), produce("GROUP_VIEW", group_adapter),
             produce("SHELL_VIEW", shell_adapter), module)
    assert tuple(map(json.loads, blobs)) == parts
    return blobs, group_adapter, shell_adapter


def union(left, right):
    for key, value in right.items():
        if key in left:
            assert isinstance(value, dict) and isinstance(left[key], dict)
            union(left[key], value)
        else:
            left[key] = copy.deepcopy(value)


def compose(jq, source, blobs, parts, encode):
    program = jq.home.parent / "compose-policy.jq"
    program.write_bytes(source)
    value, want = json.loads(blobs[0]), copy.deepcopy(parts[0])
    for i, (blob, expected_part) in enumerate(zip(blobs[1:], parts[1:], strict=True), 1):
        files = {"left.json": encode(value), "right.json": encode(json.loads(blob))}
        assert all(len(data) <= 65536 for data in files.values())
        out = jq.run("composer", str(i), ["-s", "-S", "-f"], files, program=program)
        assert len(out) <= 65536
        union(want, expected_part)
        value = json.loads(out)
        assert value == want
    return want


def views(api, cli, lanes, source, group, shell, parts):
    def rename(value):
        for old, new in ((b"#InstructionOperandCases", b"#Collection"), (b"#InstructionBinaryTables", b"#Methods"),
                         (b"#InstructionBinaryRuntime", b"#Expression")):
            value = value.replace(old, new)
        return value

    for name, root, wanted in (("GROUP_VIEW", group, parts[2]), ("SHELL_VIEW", shell, parts[3])):
        owner = source[name]
        original = pair(api, name, "original", owner, root)
        for reverse in (False, True):
            case = name + ("-reverse" if reverse else "-forward")
            for i in (1, 2):
                assert pair(api, case, f"repeat-{i}", owner, root, reverse) == original
                cli_data = pair(cli, case, f"repeat-{i}", owner, root, reverse)
                assert cli_data == original and json.loads(cli_data) == wanted
            for r in lanes:
                assert json.loads(pair(r, case, "placement", owner, root, reverse)) == wanted
            a, b = rename(owner), rename(root)
            assert a != owner and b != root
            assert json.loads(pair(api, case, "renamed", a, b)) == wanted
            assert json.loads(pair(cli, case, "renamed", a, b, reverse)) == wanted
            for r in lanes:
                assert json.loads(pair(r, case, "renamed", a, b, reverse)) == wanted


def go_policy(r, tag, s, context, reverse, want, table, encode, meet):
    binary = pair(r, tag, "Binary-produce", s["BINARY"], s["PACKAGE"], reverse)
    value = json.loads(binary)
    assert value == table
    placed = {"binary.cue": adapter(b"package bootstrap", ("BinaryTables", encode(value))) + b"\n"}
    bridge = {"schema.cue": s["SCHEMA"], "bridge.cue": s["BRIDGE"]}
    right = {"right.cue": s["RIGHT"]}
    operand = right | {"r.cue": s["OPERAND"]}
    group = operand | {"group.cue": s["GROUP"]}
    runtime = {"runtime.cue": s["RUNTIME"]}
    core = {"core.cue": s["CORE"]}
    module = {k.lower() + ".cue": s[k] for k in ("MODULE", "TEXT", "FIRST", "STEP")}
    for name, files in (("RightField", right), ("RightOperand", operand), ("OperandCases", group),
                        ("BinaryTables", placed), ("BinaryRuntime", group | placed | runtime)):
        r.run(tag, name, ["export", "-e", "#Instruction" + name], bridge | files, reverse)
    r.run(tag, "Core", ["export"], {"core-shape.cue": s["CORE_SHAPE"]} | core, reverse)
    for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
        r.run(tag, name, ["export", "-e", "#Instruction" + name], {"shape.cue": s["MODULE_SHAPE"]} | module, reverse)
    files = bridge | group | placed | runtime | core | {"unary.cue": s["UNARY"]} | module | {"context.cue": context}
    phase = "raw-full"
    if r.lane == "candidate":
        r.run(tag, phase, ["export"], files, reverse, refuse=ALIAS)
        files = {(STAGED if k == "bridge.cue" else k): (meet if k == "bridge.cue" else v) for k, v in files.items()}
        phase = "staged-full"
    assert json.loads(r.run(tag, phase, ["export"], files, reverse)) == want, (r.lane, tag)


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, core, tables, owners, unary, runtime, probe, reviewed, candidate, api, cli, jq, out = (Path(p).resolve() for p in sys.argv[1:])
    assert tuple(digest(p.read_bytes()) for p in (core, tables, owners, unary, runtime)) == LOCKS
    assert len({reviewed, candidate, api, cli, jq}) == 5 and all(p.is_file() for p in (reviewed, candidate, api, cli, jq))
    test = (root / "spec-export/tests/instruction_policy.rs").read_bytes()
    assert digest(test) == TEST
    s = {k: (root / path).read_bytes() for k, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    lib = runpy.run_path(str(runtime))
    assert len(s) == 30 and digest(s["BRIDGE"]) == lib["BRIDGE"] and digest(s["COMPOSER"]) == COMPOSER
    meet = runpy.run_path(str(probe))["closed_cases"](s["BRIDGE"])
    assert digest(meet) == lib["MEET"]
    core_lib = runpy.run_path(str(core))
    table = runpy.run_path(str(tables))["expected"]()
    encode = core_lib["encoded"]
    checks, parts = expected(test, core_lib["baseline"](), table, runpy.run_path(str(owners))["group_value"](),
                             runpy.run_path(str(unary))["unary"](), lib["runtime_value"](table, "right"))
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        tools = [(api, "native-api"), (cli, "native"), (jq, "jq"), (reviewed, "reviewed"), (candidate, "candidate")]
        a, n, j, old, new = records = [Receipt(tool, home / lane, lane) for tool, lane in tools]
        blobs, g, sh = chain(a, s, checks, parts)
        want = compose(j, s["COMPOSER"], blobs, parts, encode)
        assert digest(encode(want)) == lib["CANONICAL"]
        views(a, n, (old, new), s, g, sh, parts)
        twice, descending = copy.deepcopy(want), copy.deepcopy(want)
        twice["cases"]["sum"]["args"][1] = lib["wrapper"]("left")
        descending["module"][1]["op"], descending["module"][2]["body"][4]["op"] = "lastRule", "previousRule"
        for reverse in (False, True):
            for label, expected_policy in (("SELECTOR", want), ("TWICE", twice), ("REVERSE", descending)):
                tag = label + ("-reverse" if reverse else "-forward")
                for r in (old, new):
                    go_policy(r, tag, s, s[label], reverse, expected_policy, table, encode, meet)
        assert [len(r.rows) for r in records] == [27, 12, 4, 80, 86]
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": [row for r in records for row in r.rows]}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Complete Policy: 80 reviewed, 86 candidate, 27 native API, 12 native CLI and four jq calls")


if __name__ == "__main__":
    main()
