"""Compare the current Right Field backfill with its exact historical inverse."""

import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

TEST = "5fc419c2a6d4bd646202c95151f1863f71b94d4887932fea90b1a935ce061808"
HELPER = "3f9120f4f73e365a38a7181e4cbeff453193150ef5ff93479a78fcc3222d7d6e"
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
COMPLETE = "af396f28396c425793e3feac9a9e0ab574ce0cf317cfc579da9c1c93ae8648ff"
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
FIELD = "#InstructionRightField.field: "
GROUP = ("sum", "less", "lessEqual", "greater", "greaterEqual", "notEqual", "remainder", "unify")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def once(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after, 1)


def inside(text, prefix, suffix):
    assert text.startswith(prefix) and text.endswith(suffix)
    return text[len(prefix):-len(suffix)]


def original_bridge(src):
    # Mirror the byte-locked Rust test's inverse; this is not the Right Operand
    # verifier's inverse, which leaves the separate Right field provider live.
    b, module, r, runtime, group = (src[k].decode() for k in ("BRIDGE", "MODULE", "OPERAND", "RUNTIME", "GROUP"))
    module = inside(module, "package bootstrap\n\n#InstructionModule: {\n", "}\n")
    b = once(b, "#InstructionModule: close({module: _})\n\n", "")
    b = once(b, "\tmodule: #InstructionModule.module\n", module)
    prefix, shape = b.split("#InstructionBinaryRuntimeShape:")
    _, suffix = shape.split("// Executable recursion")
    lets, concat = inside(runtime, "package bootstrap\n\n#InstructionBinaryRuntime: {\n", "}\n").split("\top: ")
    concat = concat.rstrip().replace("\n\t\t", "\n\t\t\t").replace("\n\t]", "\n\t\t]}")
    b = prefix + "// Executable recursion" + suffix
    root = "#InstructionLowering: #LoweringPolicy & {\n"
    b = once(b, root, root + lets)
    b = once(b, "\t\tbinaryRuntime:    #InstructionBinaryRuntime", "\t\tbinaryRuntime: {op: " + concat)
    # Normalize underscore spacing only in the cases block, as in the inverse.
    first, rest = b.split("\tcases: {\n", 1)
    entries, end = rest.split("\n\t}\n", 1)
    entries = "\n".join(line[:-1].rstrip() + " _" if line.startswith("\t\t") and line.endswith("_") else line
                        for line in entries.splitlines())
    b = first + "\tcases: {\n" + entries + "\n\t}\n" + end
    before, shape = b.split("#InstructionOperandCases: close({\n")
    _, after = shape.split("// Executable recursion")
    b = once(before + "// Executable recursion" + after, "\t\t#InstructionOperandCases.cases\n", "")
    left, = [line for line in group.splitlines() if line.startswith("\tlet L = ")]
    b = once(b, "\tlet L = #InstructionOperandCases.leftOperand", left)
    _, cases = group.split("\tcases: {\n")
    assert cases.endswith("\t}\n}\n")
    cases = cases[:-len("\t}\n}\n")]
    for i, name in enumerate(GROUP):
        prefix = f"\t\t{name}:"
        start = cases.index(prefix)
        end = cases.index(f"\t\t{GROUP[i + 1]}:") if i + 1 < len(GROUP) else len(cases)
        slot, = [line for line in b.splitlines() if line.startswith(prefix)]
        b = once(b, slot + "\n", cases[start:end])
    r = r.strip().removeprefix("package bootstrap\n\n#InstructionRightOperand: ")
    b = once(b, "#InstructionRightOperand: close({op: string, value: close({op: string, value: close({op: string, field: string})})})\n", "")
    b = once(b, "\tlet R = #InstructionRightOperand\n", f"\tlet R = {r}\n")
    b = once(b, "#InstructionRightField: close({field: string})\n", "")
    return once(b, "#InstructionRightField.field", '*"right" | "left"').encode()


def historical_meet(raw):
    # Only the alias embedding and the two finite record boundaries change.
    b = raw.decode()
    b = once(b, "\t\t#InstructionBinaryTables.aliases\n", '\t\tfor key, value in #InstructionBinaryTables.aliases {"\\(key)": value}\n')
    b = once(b, "\taliases: {\n", "\taliases: close({\n")
    b = once(b, "\n\t}\n\tmodule: [{", "\n\t})\n\tmodule: [{")
    b = once(b, '\tcases: {\n\t\t"null": _', '\tcases: close({\n\t\t"null": _')
    return once(b, "\t\tlistSlice: _\n\t}\n}", "\t\tlistSlice: _\n\t})\n}").encode()


def context():
    leaf = '{value: value: field: "left"}'
    cases = [f"binaryRuntime: {{parts: [_, _, _, _, {leaf}, _]}}"]
    cases.extend(f"{key}: {{args: [_, {leaf}]}}" for key in GROUP[:-1])
    cases.append(f"unify: {{parts: [_, {{args: [_, {leaf}]}}, _]}}")
    return ("package bootstrap\n#InstructionLowering & {cases: {" + ",\n".join(cases) + "}}\n").encode()


def replay(driver, lane, cue, home, src, historical, current, legacy, test):
    r = driver["Replay"](cue, home, {}, lane)
    encode = driver["encoded"]
    sites = re.findall(r'"(/cases/[^"\n]+)"', test.decode().split("const SITES:", 1)[1].split("fn executable", 1)[0])
    assert len(sites) == len(set(sites)) == 9
    bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": src["BRIDGE"]}
    module = {f"{n.lower()}.cue": src[n] for n in ("MODULE", "TEXT", "FIRST", "STEP")}
    for reverse in (False, True):
        order = "reverse" if reverse else "forward"

        def run(case, stage, flags, files, refuse=None, *, keep_order=False):
            names = list(files)
            if reverse and not keep_order:
                names.reverse()
            return r.run(f"{case}-{order}", stage, flags, names, overrides=files, refuse=refuse)

        def gate(case, helper, files, refuse=None):
            return run(case, helper, ["export", "-e", "#Instruction" + helper], files, refuse)

        for case, body in (("absent", None), ("empty", "{}"), ("integer", "{field: 7}"), ("extra", '{field: "right", extra: 1}')):
            files = bridge | ({"right.cue": f"package bootstrap\n#InstructionRightField: {body}\n".encode()} if body else {})
            if case == "integer":
                mismatch = "7 and string (mismatched types int and string)" if lane == "reviewed" else "string and 7 (mismatched types string and int)"
                refuse = FIELD + f"conflicting values {mismatch}:"
            elif case == "extra":
                refuse = "#InstructionRightField.extra: field not allowed:"
            else:
                refuse = None
            out = run(case, "isolated-eval", ["eval", "-e", "#InstructionRightField"], files, refuse)
            if refuse is None:
                assert out == b"field: string\n"
            refuse = refuse or FIELD + "incomplete value string:"
            run(case, "isolated-export", ["export", "-e", "#InstructionRightField"], files, refuse)
            # Ordinary consumer's first gate, before every full-path prerequisite.
            gate(case, "RightField", files, refuse)

        for case, b, staged in (("current", bridge["bridge.cue"], current), ("historical", historical, legacy)):
            inputs = bridge | {"bridge.cue": b}
            core = {"core.cue": src["CORE"]}
            run(case, "Core", ["export"], {"core-shape.cue": src["CORE_SHAPE"]} | core)
            raw = run(case, "Binary-raw", ["export"], {"package.cue": src["PACKAGE"], "binary.cue": src["BINARY"]})
            placed = run(case, "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                         {"data.json": raw}, keep_order=True)
            inputs |= core | {"binary-placed.cue": placed}
            gate(case, "BinaryTables", {n: inputs[n] for n in ("schema.cue", "bridge.cue", "binary-placed.cue")})
            for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
                gate(case, name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
            inputs |= {"unary.cue": src["UNARY"], **{n: module[n] for n in ("text.cue", "first.cue", "step.cue")}}
            if case == "current":
                inputs |= {"module.cue": src["MODULE"], "operand.cue": src["OPERAND"], "group.cue": src["GROUP"], "runtime.cue": src["RUNTIME"]}
            inputs["context.cue"] = context()
            if lane == "candidate":
                run(case, "raw-full", ["export"], inputs, ALIAS)
                name = "instruction-verifier-meet.cue" if case == "current" else "historical-closed.cue"
                assert list(inputs).count("bridge.cue") == 1
                inputs = {(name if n == "bridge.cue" else n): (staged if n == "bridge.cue" else data) for n, data in inputs.items()}
            out = run(case, "staged-full" if lane == "candidate" else "raw-full", ["export"], inputs)
            tree = json.loads(out)
            for site in sites:
                v = tree
                for part in site.split("/")[1:]:
                    v = v[int(part) if isinstance(v, list) else part]
                assert v == "left", (site, v)
            assert sha(encode(tree)) == COMPLETE
    assert r.count == (64 if lane == "candidate" else 60), (lane, r.count)
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, helper, projector, reviewed, candidate, out = (Path(x).resolve() for x in sys.argv[1:])
    test = (root / "spec-export/tests/instruction_right_field.rs").read_bytes()
    assert sha(test) == TEST and sha(helper.read_bytes()) == HELPER
    assert reviewed != candidate and all(p.is_file() for p in (reviewed, candidate))
    src = {key: (root / path).read_bytes() for key, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 20 and sha(src["BRIDGE"]) == BRIDGE
    driver = runpy.run_path(str(helper))
    current = runpy.run_path(str(projector))["closed_cases"](src["BRIDGE"])
    assert sha(current) == MEET
    old = original_bridge(src)
    assert sha(old) == "614eeb08cb376d374b0c70054cf6cb35d779713303e23dd5d4a2c6715afd0afd"
    legacy = historical_meet(old)
    assert sha(legacy) == "9bfdeb395b3e5f09c956c544422567220180fa4d16b7710baffc3a3b14f98b58"
    rows = []
    with tempfile.TemporaryDirectory() as directory:
        for lane, cue in (("reviewed", reviewed), ("candidate", candidate)):
            rows.extend(replay(driver, lane, cue, Path(directory) / lane, src, old, current, legacy, test))
    report = {"observations": rows, "legacyBridgeSha256": sha(old), "legacyMeetSha256": sha(legacy), "completeValueSha256": COMPLETE}
    with out.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Right Field backfill replay: 60 reviewed calls and 64 candidate calls")


if __name__ == "__main__":
    main()
