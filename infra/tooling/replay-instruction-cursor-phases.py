"""Replay the fixed Module cursor omissions, preserving the pre-export gates."""

import hashlib
import json
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


TEST = "d5b65d7c2c5c79e15f5acb815cef004945438c1982d92847351806037199989c"
BRIDGE = "73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228"
MEET = "74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27"
CANONICAL = "d6f9f6cc2dc8d8108082c0c0c82f1351ae54059021e50c11f5000584c1d79f21"
SHAPE = {"schema.cue": "SCHEMA", "bridge.cue": "BRIDGE"}
RIGHT = {"right.cue": "RIGHT"}
OPERAND = RIGHT | {"operand.cue": "OPERAND"}
GROUP = OPERAND | {"group.cue": "GROUP"}
ABSTRACT = b'"firstRule" | "lastRule" | "nextRule" | "previousRule" | "kind" | "expression"'
ALIAS = "#InstructionLowering.aliases.length: field not allowed:"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def cursor_slots(stdout, first_concrete, step_concrete):
    # Inspect only the evaluated public module, not the preceding definitions.
    module = stdout.rsplit(b"\nmodule: [", 1)[1]
    outer = re.findall(rb"^    op: +(.+)$", module, re.M)
    body = re.findall(rb"^        op: +(.+)$", module, re.M)
    first = b'"firstRule"' if first_concrete else ABSTRACT
    step = b'"nextRule"' if step_concrete else ABSTRACT
    assert outer == [b'"text"', first, b'"whileRules"', b'"text"'], outer
    assert body == [b'"kind"', b'"text"', b'"expression"', b'"text"', step], body
    return [first.decode(), step.decode()]


class Replay:
    def __init__(self, lane, cue, jq, home, includes, meet):
        self.lane, self.cue, self.jq, self.home = lane, cue, jq, home
        self.includes, self.meet = includes, meet
        home.mkdir()
        self.env = {"HOME": str(home), "PATH": "/unusable"}
        self.rows = []

    def call(self, key, stage, flags, files, *, reverse=False, refuse=None):
        data = {name: self.includes[v] if isinstance(v, str) else v for name, v in files.items()}
        names = list(data)
        if reverse:
            names.reverse()
        for name in names:
            (self.home / name).write_bytes(data[name])
        p = subprocess.run([self.cue, *flags, *(self.home / n for n in names)], cwd=self.home, env=self.env,
                           input=b"", capture_output=True, timeout=15, check=False)
        status = int(refuse is not None)
        assert p.returncode == status, (self.lane, key, stage, p.returncode, p.stderr[:500])
        if refuse:
            assert not p.stdout and p.stderr.decode().splitlines()[0] == refuse, (self.lane, key, stage, p.stderr[:500])
        else:
            assert p.stdout and not p.stderr, (self.lane, key, stage)
        self.rows.append({
            "lane": self.lane, **key, "stage": stage, "argv": [*flags, *names],
            "inputs": [digest(data[n]) for n in names], "status": p.returncode,
            "stdoutSha256": digest(p.stdout), "stderrSha256": digest(p.stderr), "heading": refuse,
        })
        return p.stdout

    def placed(self, key, helper, value, filename="data.json"):
        return self.call(key, "import-" + helper,
                         ["import", "-p", "bootstrap", "-l", "#Instruction" + helper + ":", "--outfile", "-"],
                         {filename: value})

    def policy(self, case, first, step, reverse, action):
        key = {"case": case, "operation": action, "reverse": reverse}
        self.call(key, "Core", ["export"], {"core-shape.cue": "CORE_SHAPE", "core.cue": "CORE"}, reverse=reverse)
        raw = self.call(key, "Binary-raw", ["export"], {"binary-package.cue": "PACKAGE", "binary-raw.cue": "BINARY"}, reverse=reverse)
        binary = {"binary-placed.cue": self.placed(key, "BinaryTables", raw, "binary.json")}
        for helper, inputs in [
            ("BinaryTables", binary), ("RightField", RIGHT), ("RightOperand", OPERAND),
            ("OperandCases", GROUP), ("BinaryRuntime", GROUP | binary | {"runtime.cue": "RUNTIME"}),
        ]:
            self.call(key, helper, ["export", "-e", "#Instruction" + helper], SHAPE | inputs, reverse=reverse)
        optional = {name: value for name, value in [("first.cue", first), ("step.cue", step)] if value is not None}
        have_first = case not in ("neither", "missing-first", "empty-first")
        have_step = case not in ("neither", "missing-step", "empty-step")
        # Preserve the helper's action-specific gates. The incomplete export
        # never reaches full policy evaluation, even with a staged adapter.
        if action == "export":
            module = {"module-shape.cue": "MODULE_SHAPE", "module.cue": "MODULE", "text.cue": "TEXT"}
            for helper in ("ModuleText", "ModuleFirst", "ModuleStep", "Module"):
                missing = (helper == "ModuleFirst" and not have_first) or (helper == "ModuleStep" and not have_step)
                refuse = f"#Instruction{helper}.op: incomplete value string:" if missing else None
                self.call(key, helper, ["export", "-e", "#Instruction" + helper], module | optional,
                          reverse=reverse, refuse=refuse)
                if missing:
                    return
        names = SHAPE | {"module.cue": "MODULE", "core.cue": "CORE", "text.cue": "TEXT", "unary.cue": "UNARY"} | binary | GROUP | {
            "runtime.cue": "RUNTIME",
        } | optional | {"context.cue": "SELECTOR"}
        if self.lane == "candidate":
            self.call(key, "raw-full", [action], names, reverse=reverse, refuse=ALIAS)
            assert list(names).count("bridge.cue") == 1
            names = {("instruction-verifier-meet.cue" if n == "bridge.cue" else n): (self.meet if n == "bridge.cue" else v)
                     for n, v in names.items()}
        label = "staged-full" if self.lane == "candidate" else "raw-full"
        out = self.call(key, label, [action], names, reverse=reverse)
        if action == "eval":
            self.rows[-1]["cursorOps"] = cursor_slots(out, have_first, have_step)
        else:
            normalized = subprocess.run([self.jq, "-S", "."], input=out, cwd=self.home, env=self.env,
                                        capture_output=True, timeout=10, check=True)
            assert not normalized.stderr and digest(normalized.stdout) == CANONICAL

    def replay(self):
        key = {"case": "setup", "operation": "import", "reverse": False}
        first = self.placed(key, "ModuleFirst", b'{"op":"firstRule"}')
        step = self.placed(key, "ModuleStep", b'{"op":"nextRule"}')
        empty_first = self.placed(key | {"case": "empty-first"}, "ModuleFirst", b"{}")
        empty_step = self.placed(key | {"case": "empty-step"}, "ModuleStep", b"{}")
        for case, a, b in [
            ("neither", None, None), ("missing-first", None, step), ("missing-step", first, None),
            ("empty-first", empty_first, step), ("empty-step", first, empty_step), ("complete", first, step),
        ]:
            for reverse in (False, True):
                for action in ("eval", "export"):
                    self.policy(case, a, b, reverse, action)


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, projection, reviewed, candidate, jq, output = map(Path, sys.argv[1:])
    assert reviewed != candidate and all(p.is_absolute() and p.is_file() for p in (reviewed, candidate, jq))
    test = (root / "spec-export/tests/instruction_module_controls.rs").read_bytes()
    assert digest(test) == TEST
    includes = {name: (root / path).read_bytes() for name, path in re.findall(
        r'const (\w+): &str = include_str!\("../../([^\"]+)"\);', test.decode())}
    assert len(includes) == 21 and digest(includes["BRIDGE"]) == BRIDGE
    meet = runpy.run_path(str(projection))["closed_cases"](includes["BRIDGE"])
    assert digest(meet) == MEET
    rows = []
    with tempfile.TemporaryDirectory() as directory:
        for lane, tool, count in [("reviewed", reviewed, 242), ("candidate", candidate, 256)]:
            replay = Replay(lane, tool, jq, Path(directory) / lane, includes, meet)
            replay.replay()
            assert len(replay.rows) == count, (lane, len(replay.rows))
            rows.extend(replay.rows)
    with output.open("x", encoding="utf-8") as stream:
        json.dump({"completeSortedSha256": CANONICAL, "observations": rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Module cursor phase replay: 242 reviewed calls and 256 candidate calls")


if __name__ == "__main__":
    main()
