"""Replay the Core opcode assertions and separate, isolated leaf controls."""

import hashlib
import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


FILES = {
    "schema.cue": "schema.cue",
    "bridge.cue": "lowering-fragments.cue",
    "context.cue": "lowering.cue",
    "shape.cue": "instruction-core-cases-schema.cue",
    "package.cue": "native-policy-package.cue",
    "binary.cue": "instruction-binary-tables.cue",
    "unary.cue": "instruction-unary-tables.cue",
    "right.cue": "instruction-right-field.cue",
    "operand.cue": "instruction-right-operand.cue",
    "group.cue": "instruction-operand-cases.cue",
    "runtime.cue": "instruction-binary-runtime.cue",
    "module.cue": "instruction-module.cue",
    "module-shape.cue": "instruction-module-schema.cue",
    **{f"{n}.cue": f"instruction-module-{n}.cue" for n in ("text", "first", "step")},
}
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"
INVALID = "unknownCoreOpcode"
ROOT_CONFLICT = f'cases.text.op: conflicting values "call" and "{INVALID}":'
ARG_CONFLICT = f'cases.text.args.0.op: conflicting values "path" and "{INVALID}":'
ARG_CLOSED = "cases.text.args: field not allowed:"


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def node(op, value):
    return {"op": op, "value": value}


def path(value):
    return node("path", value)


def read(op, field):
    return {"op": op, "field": field}


def call(proc, args):
    return {"op": "call", "path": proc, "args": args}


def baseline():
    # Independent transcription of Rust expected(), not JSON exported by either pin.
    two = [path("node"), read("string", "field")]
    four = [*two, path("_context"), path("evaluate")]
    cases = {
        label: node("ok", path("runtime::Value::" + kind))
        for label, kind in [("null", "Null"), ("top", "Top"), ("int", "Int"), ("bool", "Bool"), ("stringType", "String")]
    }
    cases.update({k: call(f"runtime::{k}", two) for k in ("text", "list", "record")})
    cases.update(
        recordExpression=call("runtime::record_expression", four),
        listExpression=call("runtime::list_expression", four),
        boolean=node("ok", call("runtime::Value::Boolean", [read("boolean", "value")])),
        field=call("runtime::integer", two),
        evaluate=call("evaluate", [node("try", call("runtime::field", two)), path("_context")]),
        conjunction=call("runtime::conjunction", four),
        slice=call("runtime::slice_fields", [path("node"), *[read("string", field) for field in ("operandField", "lowerField", "upperField")], path("_context"), path("evaluate")]),
        listSlice={"op": "concat", "parts": [
            node("text", "(|_context: &mut runtime::EvaluationContext| "),
            call("runtime::list_slice", [node("try", node("group", read("lower", k))) for k in ("value", "lower", "upper")]),
            node("text", ")(_context)"),
        ]},
    )
    return json.loads(encoded({"cases": cases}))


class Replay:
    def __init__(self, cue, home, files, lane):
        self.cue, self.home, self.files, self.lane = cue, home, files, lane
        home.mkdir()
        self.rows = []
        self.count = 0
        self.values = {}
        self.streams = {}

    def run(self, case, phase, command, inputs, *, overrides=None, refuse=None, witness=None, masked=False):
        files = self.files | (overrides or {})
        for name in inputs:
            (self.home / name).write_bytes(files[name])
        argv = [*command, *(str(self.home / name) for name in inputs)]
        p = subprocess.run([self.cue, *argv], cwd=self.home, env={"PATH": "/unusable", "HOME": str(self.home)},
                           input=b"", capture_output=True, timeout=15, check=False)
        self.count += 1
        key = (self.lane, case, phase)
        lines = p.stderr.decode().splitlines()
        if refuse is None:
            assert p.returncode == 0 and p.stdout and not lines, (key, p.returncode, lines[:4])
        else:
            assert p.returncode == 1 and not p.stdout and lines and lines[0] == refuse, (key, p.returncode, lines[:4])
            if witness:
                assert witness in lines, (key, witness)
            if masked:
                assert not any(line.startswith("cases.text.args.0.op:") for line in lines), key
        self.rows.append({
            "lane": self.lane, "case": case, "phase": phase, "argv": [*command, *inputs],
            "inputSha256": [digest(files[n]) for n in inputs], "status": p.returncode,
            "stdoutSha256": digest(p.stdout), "stderrSha256": digest(p.stderr),
            "heading": refuse, "leafWitness": witness,
        })
        return p.stdout

    def full(self, case, data, *, root=False, nested=False):
        original = ["schema.cue", "bridge.cue"]
        self.shape(case, data)
        for expr, provider in [("RightField", self.files["right.cue"]), ("BinaryTables", self.placed)]:
            self.run(case, expr, ["export", "-e", "#Instruction" + expr], [*original, "provider.cue"],
                     overrides={"provider.cue": provider})
        helpers = ["right.cue", "operand.cue", "group.cue"]
        for expr, names in [("RightOperand", helpers[:2]), ("OperandCases", helpers),
                            ("BinaryRuntime", [*helpers, "binary-placed.cue", "runtime.cue"])]:
            self.run(case, expr, ["export", "-e", "#Instruction" + expr], [*original, *names],
                     overrides={"binary-placed.cue": self.placed})
        module = ["module.cue", "text.cue", "first.cue", "step.cue"]
        for expr in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
            self.run(case, expr, ["export", "-e", "#Instruction" + expr], ["module-shape.cue", *module])
        for route in (["raw", "staged"] if self.lane == "candidate" else ["raw"]):
            bridged = route == "staged"
            inputs = ["schema.cue", "instruction-verifier-meet.cue" if bridged else "bridge.cue",
                      "binary-placed.cue", "unary.cue", "text.cue", "module.cue", "first.cue", "step.cue",
                      *helpers, "runtime.cue", "context.cue", "body.json"]
            refuse = witness = None
            if self.lane == "candidate" and not bridged:
                refuse = ALIAS
            elif root:
                refuse = f"cases.text: {2 if bridged else 10} errors in empty disjunction:"
                witness = ROOT_CONFLICT
            elif nested:
                refuse = ARG_CLOSED if bridged else "cases.text: 9 errors in empty disjunction:"
            out = self.run(case, route + "-full", ["export"], inputs,
                           overrides={"binary-placed.cue": self.placed, "body.json": encoded(data)},
                           refuse=refuse, witness=witness, masked=nested)
            if refuse is None:
                value = json.loads(out)
                assert encoded(value["cases"]["text"]) == encoded(data["cases"]["text"])
                self.values[case] = encoded(value)
                self.streams[case] = out

    def shape(self, case, data, phase="shape-gate"):
        out = self.run(case, phase, ["export"], ["shape.cue", "body.json"], overrides={"body.json": encoded(data)})
        assert encoded(json.loads(out)) == encoded(data)

    def replay(self):
        raw = self.run("setup", "binary-raw", ["export"], ["package.cue", "binary.cue"])
        self.placed = self.run("setup", "binary-place", ["import", "-p", "bootstrap", "-l", "#InstructionBinaryTables:", "--outfile", "-"],
                               ["binary.json"], overrides={"binary.json": raw})
        root, nested, invalid, long, repaired, text = (baseline() for _ in range(6))
        root["cases"]["text"]["op"] = INVALID
        nested["cases"]["text"]["args"][0]["op"] = INVALID
        invalid["cases"]["text"]["args"] = {}
        long["cases"]["text"]["args"][1]["field"] = "x" * 129
        text["cases"]["text"]["args"][0]["op"] = "text"
        for label, fixture in [("root-opcode", root), ("nested-opcode", nested)]:
            self.shape(label, fixture, "standalone-shape")
            self.full(label, fixture, root=label == "root-opcode", nested=label == "nested-opcode")
        self.run("table-not-list", "shape", ["export"], ["shape.cue", "invalid.json"],
                 overrides={"invalid.json": encoded(invalid)},
                 refuse="cases.text.args: conflicting values {} and [Path,Read] (mismatched types struct and list):")
        self.full("long-selector", long)
        self.full("repaired-path", repaired)
        self.full("valid-text-opcode", text)
        # Probe the same first argument under the original generic expression schema.
        # This is not loaded by any raw or staged full export, or by the shape gate.
        for label, fixture in [("repaired-path", repaired), ("valid-text-opcode", text), ("nested-opcode", nested)]:
            bad = label == "nested-opcode"
            data = fixture["cases"]["text"]["args"][0]
            out = self.run(label, "isolated-leaf", ["export", "-e", "cases.text.args[0]"],
                           ["schema.cue", "project-list.cue", "body.json"],
                           overrides={"body.json": encoded(fixture)},
                           refuse="cases.text.args.0: 10 errors in empty disjunction:" if bad else None,
                           witness=ARG_CONFLICT if bad else None)
            if not bad:
                assert encoded(json.loads(out)) == encoded(data)


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    source, projector, reviewed, candidate, output = (Path(x).resolve() for x in sys.argv[1:])
    assert reviewed != candidate and all(p.is_file() for p in (reviewed, candidate))
    assert digest((source / "spec-export/tests/instruction_core_cases.rs").read_bytes()) == "b16b39df2903bcd2bfec561b87ee699f46f433bf0c4f9971baea0d08e84f8894"
    files = {name: (source / src).read_bytes() for name, src in FILES.items()}
    assert digest(files["bridge.cue"]) == "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
    files["instruction-verifier-meet.cue"] = runpy.run_path(str(projector))["closed_cases"](files["bridge.cue"])
    assert digest(files["instruction-verifier-meet.cue"]) == "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
    files["project-list.cue"] = b"package bootstrap\n\ncases: text: args: [#LoweringExpression, ...]\n"
    with tempfile.TemporaryDirectory() as directory:
        old, new = (Replay(cue, Path(directory) / lane, files, lane) for lane, cue in [("reviewed", reviewed), ("candidate", candidate)])
        old.replay()
        new.replay()
        assert old.count == 63 and new.count == 68, (old.count, new.count)
        assert old.values == new.values and set(old.values) == {"long-selector", "repaired-path", "valid-text-opcode"}
    summary = {
        "observations": [*old.rows, *new.rows],
        "fullPositive": {k: {"valueSha256": digest(v), "stdoutIdentical": old.streams[k] == new.streams[k]}
                         for k, v in old.values.items()},
    }
    with output.open("x", encoding="utf-8") as stream:
        json.dump(summary, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Core opcode phase replay:", old.count, "reviewed calls and", new.count, "candidate calls")


if __name__ == "__main__":
    main()
