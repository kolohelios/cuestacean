"""Isolate extra-field admission for the historical inline Right Field tuple."""

import itertools
import json
import re
import runpy
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

LEGACY = "fb99783c7c8af22021ecba5b2c41aaf64f809bc92524fef2e02737bb4b1f76ec"
ADMISSION = "a2b9b217a1e2e5536a5ae8e323b6cc4e267e5f144c40a0a599649945a7968650"
SELECTOR = "77bd4dad9b41edc7b5c85849f072fb9660e1485beb282e1886722192c90ecf42"


def forms(raw, builder):
    once = builder["once"]
    both = builder["historical_meet"](raw).decode()

    def without_aliases(text):
        text = once(text, "\taliases: close({\n\t\tlowerExclusiveBound:", "\taliases: {\n\t\tlowerExclusiveBound:")
        return once(text, "\n\t})\n\tmodule: [{", "\n\t}\n\tmodule: [{")

    def without_cases(text):
        text = once(text, '\tcases: close({\n\t\t"null": _', '\tcases: {\n\t\t"null": _')
        return once(text, "\t\tlistSlice: _\n\t})\n}", "\t\tlistSlice: _\n\t}\n}")

    return {"raw": raw, "projected-open": without_cases(without_aliases(both)).encode(),
            "aliases-only": without_cases(both).encode(), "cases-only": without_aliases(both).encode(),
            "closed": both.encode()}


def replay(r, src, bridges, encode, tables, admission, legacy, sites, sha):
    core = {"core.cue": src["CORE"]}
    module = {f"{name.lower()}.cue": src[name] for name in ("MODULE", "TEXT", "FIRST", "STEP")}
    for reverse, priority in itertools.product((False, True), ("right", "left")):
        order = "reverse" if reverse else "forward"
        raw_bridge = {"schema.cue": src["SCHEMA"], "bridge.cue": bridges[priority]["raw"]}

        def run(tag, phase, flags, inputs, **checks):
            names = list(inputs)
            return r.run(f"legacy-{priority}-{order}-{tag}", phase, flags, names[::-1] if reverse else names,
                         overrides=inputs, **checks)

        def gate(name, inputs):
            return run("baseline", name, ["export", "-e", "#Instruction" + name], inputs)

        run("baseline", "Core", ["export"], {"core-shape.cue": src["CORE_SHAPE"]} | core)
        raw = run("baseline", "Binary-raw", ["export"], {"package.cue": src["PACKAGE"], "binary.cue": src["BINARY"]})
        assert encode(json.loads(raw)) == encode(tables)
        placed = run("baseline", "Binary-import", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                     {"data.json": raw})
        binary = {"binary-placed.cue": placed}
        assert encode(json.loads(gate("BinaryTables", raw_bridge | binary))) == encode(tables)
        for name in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
            gate(name, {"module-shape.cue": src["MODULE_SHAPE"]} | module)
        original = raw_bridge | core | binary | {"unary.cue": src["UNARY"]}
        original |= {k: module[k] for k in ("text.cue", "first.cue", "step.cue")}
        original["context.cue"] = src["SELECTOR"]
        for role, bridge in bridges[priority].items():
            for test, extra in admission["CONTEXTS"].items():
                files = original | {"bridge.cue": bridge}
                if extra is not None:
                    files["extra.cue"] = extra
                refuse = admission["rejection"](r.lane, role, test)
                out = run(test, role + "-full", ["export"], files, refuse=refuse)
                if refuse is None:
                    value = json.loads(out)
                    if extra is not None:
                        assert encode(value[test].pop("unknown")) == encode(admission["EXTRAS"][test])
                    for path in sites:
                        node = value
                        for key in path:
                            node = node[int(key) if isinstance(node, list) else key]
                        assert node == {"op": "try", "value": {"op": "group", "value": {"op": "lower", "field": priority}}}
                        node["value"]["value"]["field"] = "right"
                    assert sha(encode(value)) == legacy["CANONICAL"], (r.lane, order, priority, role, test)
    assert r.count == 92, (r.lane, r.count)
    return r.rows


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, legacy, admission, backfill, core, tables, reviewed, candidate, output = (Path(v).resolve() for v in sys.argv[1:])
    assert reviewed != candidate and reviewed.is_file() and candidate.is_file()
    assert sha256(legacy.read_bytes()).hexdigest() == LEGACY and sha256(admission.read_bytes()).hexdigest() == ADMISSION
    legacy, admission = (runpy.run_path(str(p)) for p in (legacy, admission))
    assert sha256(backfill.read_bytes()).hexdigest() == legacy["INVERSE"]
    builder = runpy.run_path(str(backfill))
    sha = builder["sha"]
    assert sha(core.read_bytes()) == builder["HELPER"] and sha(tables.read_bytes()) == legacy["TABLES"]
    test = (root / "spec-export/tests/instruction_right_field.rs").read_bytes()
    assert sha(test) == builder["TEST"]
    src = {key: (root / name).read_bytes() for key, name in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(src) == 20 and sha(src["BRIDGE"]) == builder["BRIDGE"] and sha(src["SELECTOR"]) == SELECTOR
    inventory = test.decode().split("const SITES:", 1)[1].split("fn executable", 1)[0]
    leaves = re.findall(r'"(/cases/[^"\n]+)"', inventory)
    assert len(set(leaves)) == len(leaves) == 9 and all(path.endswith("/value/value/field") for path in leaves)
    sites = tuple(tuple(path.split("/")[1:-3]) for path in leaves)
    old = builder["original_bridge"](src)
    alternate = old.replace(legacy["PREF"], legacy["FLIPPED"], 1)
    assert old.count(legacy["PREF"]) == 1
    bridges = {"right": forms(old, builder), "left": forms(alternate, builder)}
    assert tuple(map(sha, bridges["right"].values())) == (
        legacy["LEGACY"],
        "c749a6e15169b4038ee924e9bdd9bc4351ff2063282463e970b3197de77ac1e0",
        "b2f66e60f39e78e7623045f9890a56cfd9c6b03e20409266945cc765c6739573",
        "887ce234661c26f39b3ccbe691257bd39cd79b3094ab69796f57fd358c3b788c",
        legacy["LEGACY_MEET"],
    )
    for role, data in bridges["right"].items():
        assert data.count(legacy["PREF"]) == 1 and data.replace(legacy["PREF"], legacy["FLIPPED"], 1) == bridges["left"][role]
    driver = runpy.run_path(str(core))
    expected = runpy.run_path(str(tables))["expected"]()
    with tempfile.TemporaryDirectory() as temp:
        rows = []
        for lane, pin in (("reviewed", reviewed), ("candidate", candidate)):
            r = driver["Replay"](pin, Path(temp) / lane, {}, lane)
            rows.extend(replay(r, src, bridges, driver["encoded"], expected, admission, legacy, sites, sha))
    receipt = {"bridgeSha256": {priority: {k: sha(v) for k, v in specs.items()} for priority, specs in bridges.items()},
               "observations": rows}
    with output.open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Historical inline Right Field admission: 120 full exports and 64 setup/gate calls")


if __name__ == "__main__":
    main()
