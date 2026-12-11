"""Isolate extra-field admission for the historical inline Runtime tuple."""

import json
import re
import runpy
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

RUNTIME = "2e662ac16affa385d8b76d4a71f83d7bc5d313ce60b466727d7b5e5ed361e1f6"
ADMISSION = "a2b9b217a1e2e5536a5ae8e323b6cc4e267e5f144c40a0a599649945a7968650"
RAW_CASE = "cases.unknown: 11 errors in empty disjunction:"
RAW_CASE_WITNESS = 'cases.unknown.op: conflicting values "call" and "text":'
EMBEDDED_RUNTIME = "#InstructionLowering.cases.binaryRuntime: field not allowed:"


def forms(runtime, source):
    once = runtime["once"]
    closed = runtime["historical_meet"](source)
    assert runtime["sha"](closed) == runtime["PROJECTED"]

    def open_aliases(bridge):
        bridge = once(bridge, b'\taliases: close({\n\t\tlowerExclusiveBound:',
                      b'\taliases: {\n\t\tlowerExclusiveBound:')
        return once(bridge, b"\t})\n\tmodule: [{\n", b"\t}\n\tmodule: [{\n")

    def open_cases(bridge):
        bridge = once(bridge, b'\tcases: close({\n\t\t"null": _', b'\tcases: {\n\t\t"null": _')
        return once(bridge, b"\t\tlistSlice: _\n\t})\n}", b"\t\tlistSlice: _\n\t}\n}")

    result = {"raw": source, "projected-open": open_cases(open_aliases(closed)),
              "aliases-only": open_cases(closed), "cases-only": open_aliases(closed), "closed": closed}
    assert tuple(runtime["sha"](result[name]) for name in ("projected-open", "aliases-only", "cases-only")) == (
        "10124b6b7c2322fcac495d7d7559bfc95f698fb7f023c19ec554fbe191cdcfed",
        "62cb17d6c535917f3190fa862c39d2c79f50412c74261aa3b04c636dc968fd4e",
        "ba809783b7942219534d2394637fbe649630388ad7cbec116730b407dadf2ab8",
    )
    embedding = b"\t\t#InstructionOperandCases.cases\n"
    for label in ("projected-open", "aliases-only", "cases-only", "closed"):
        bridge = result[label]
        # Restore the embedding and remove only the eight explicit forwards.
        assert embedding not in bridge
        for name in runtime["GROUP"]:
            ref = b"\t\t" + name + b": #InstructionOperandCases.cases." + name
            bridge = once(bridge, ref + b"\n", b"\t\t" + name + b": _\n")
        null = b'\t\t"null": _\n'
        result["embedded-" + label] = once(bridge, null, embedding + null)
    assert result["embedded-projected-open"] == once(
        source, b"\t\t#InstructionBinaryTables.aliases\n",
        b'\t\tfor key, value in #InstructionBinaryTables.aliases {"\\(key)": value}\n')
    result["forwarded-raw"] = once(
        result["projected-open"], b'\t\tfor key, value in #InstructionBinaryTables.aliases {"\\(key)": value}\n',
        b"\t\t#InstructionBinaryTables.aliases\n")
    locks = {
        "embedded-projected-open": "694bb5d90f3035f80f11324d3e04148bd35da50f25d6dc88183ae4f208e1b996",
        "embedded-aliases-only": "55ee0e5f0609758aa864bca7f7a295475f7bedd3405f8bc07c0cb11b7bcb4af5",
        "embedded-cases-only": "7ad900f8df3aa7ad5635d37df72cc7e9351d9027fd88859b9727f5b78a672d87",
        "embedded-closed": "cb0893971d1bfd2627ca999f2b75b4a2fb2dd417b62bb191e154ad5d6a84359c",
        "forwarded-raw": "5bdc7568663ac7a2cd7326f57ea0dfef97ec9bcb3282b8ba393f33a1b3ccf7fe",
    }
    assert all(runtime["sha"](result[label]) == digest for label, digest in locks.items())
    return result


def rejection(lane, bridge, test, admission):
    embedded = bridge.startswith("embedded-")
    if embedded and lane == "candidate":
        # Removing the alias refusal exposes a second embedding refusal.
        return EMBEDDED_RUNTIME, None
    if lane == "reviewed" and test == "cases" and (bridge == "raw" or embedded):
        return RAW_CASE, RAW_CASE_WITNESS
    return admission["rejection"](lane, bridge.removeprefix("embedded-").removeprefix("forwarded-"), test), None


def replay(r, src, bridges, context, encode, binary_want, admission, runtime):
    data = r.run("setup", "Binary-raw", ["export"], ["package.cue", "binary-owner.cue"],
                 overrides={"package.cue": src["PACKAGE"], "binary-owner.cue": src["BINARY"]})
    assert json.loads(data) == binary_want
    placed = r.run("setup", "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                   ["binary.json"], overrides={"binary.json": encode(json.loads(data))})
    legacy = {"schema.cue": src["SCHEMA"], "bridge.cue": bridges["raw"]}
    right = {"right.cue": src["RIGHT"]}
    operand = right | {"r.cue": src["R"]}
    group = operand | {"group.cue": src["GROUP"]}
    core = {"core.cue": src["CORE"]}
    binary = {"binary.cue": placed}
    module = {f"{k.lower()}.cue": src[k] for k in ("MODULE", "TEXT", "FIRST", "STEP")}
    for reverse in (False, True):
        order = "reverse" if reverse else "forward"

        def run(tag, phase, flags, files, **checks):
            argv = list(files)
            return r.run(f"{tag}-{order}", phase, flags, argv[::-1] if reverse else argv, overrides=files, **checks)

        def gate(name, files):
            return run("legacy-gates", name, ["export", "-e", "#Instruction" + name], files)

        gate("RightField", legacy | right)
        gate("RightOperand", legacy | operand)
        gate("OperandCases", legacy | group)
        gate("BinaryTables", legacy | binary)
        run("legacy-gates", "Core", ["export"], {"shape.cue": src["SHAPE"]} | core)
        for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
            gate(name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
        base = legacy | {"unary.cue": src["UNARY"]} | {k: module[k] for k in ("text.cue", "first.cue", "step.cue")}
        base |= group | binary | core | {"context.cue": context}
        for role, bridge in bridges.items():
            files = base | {"bridge.cue": bridge}
            for test, extra in admission["CONTEXTS"].items():
                operands = files if extra is None else files | {"extra.cue": extra}
                refuse, witness = rejection(r.lane, role, test, admission)
                out = run(test, role + "-full", ["export"], operands, refuse=refuse, witness=witness)
                if refuse is None:
                    value = json.loads(out)
                    if test != "natural":
                        assert encode(value[test].pop("unknown")) == encode(admission["EXTRAS"][test])
                    assert runtime["sha"](encode(value)) == runtime["CANONICAL"], (r.lane, order, role, test)
    assert r.count == 80, (r.lane, r.count)
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, runtime, admission, core, tables, reviewed, candidate, output = (Path(v).resolve() for v in sys.argv[1:])
    assert reviewed != candidate and all(p.is_file() for p in (reviewed, candidate))
    assert sha256(runtime.read_bytes()).hexdigest() == RUNTIME
    assert sha256(admission.read_bytes()).hexdigest() == ADMISSION
    runtime, admission = (runpy.run_path(str(p)) for p in (runtime, admission))
    sha = runtime["sha"]
    assert sha(core.read_bytes()) == runtime["CORE"] and sha(tables.read_bytes()) == runtime["TABLES"]
    test = (root / "spec-export/tests/instruction_binary_runtime.rs").read_bytes()
    assert sha(test) == runtime["TEST"]
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 17 and sha(src["BRIDGE"]) == runtime["ORIGINAL"]
    old = runtime["historical"](src)
    assert sha(old) == runtime["HISTORICAL"]
    bridges = forms(runtime, old)
    context = runtime["context"](0, "left", ())
    assert context == b"package bootstrap\n#InstructionLowering & {cases:{}}\n"
    driver = runpy.run_path(str(core))
    binary = runpy.run_path(str(tables))["expected"]()
    with tempfile.TemporaryDirectory() as temp:
        observations = []
        for lane, pin in (("reviewed", reviewed), ("candidate", candidate)):
            r = driver["Replay"](pin, Path(temp) / lane, {}, lane)
            observations += replay(r, src, bridges, context, driver["encoded"], binary, admission, runtime)
    with output.open("x", encoding="utf-8") as receipt:
        json.dump({"bridgeSha256": {k: sha(v) for k, v in bridges.items()}, "observations": observations},
                  receipt, indent=2, sort_keys=True)
        receipt.write("\n")
    print("Historical inline Runtime admission: 120 full exports and 40 prerequisite calls")


if __name__ == "__main__":
    main()
