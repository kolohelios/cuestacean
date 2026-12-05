#!/usr/bin/env python3
"""Opt-in #401 replay of the eleven #530 JSON wrapper removals (fixed #532 inputs)."""

import argparse
from dataclasses import dataclass
import hashlib
import importlib.util
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("sandbox_pilot", HERE / "sandbox_pilot.py")
sandbox = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sandbox)
pilot, ledger = sandbox.pilot, sandbox.ledger
runner = pilot.runner

BASE = "3314f447be3e7b957cbdaaba3389cf28cf4b9fd8"
RECEIPT_DIR = Path("/nix/store/d8yqipwz5cx8n02sbjiw0p51xd699s6s-cue-v018-sandbox-pilot")
RECEIPTS = {
    "candidate-inventory.json": sandbox.INVENTORY_SHA256,
    "pilot-v11.json": ledger.PILOT_V11_SHA256,
    "reconciliation-v11.json": sandbox.LEDGER_SHA256[11],
}
SOURCE_ROLES = ("reviewed", "candidate")
LANES = (  # Label, executable role, original archive role, in control order.
    ("reviewed", "reviewed", "reviewed"),
    ("nativeOnReviewed", "native", "reviewed"),
    ("candidate", "candidate", "candidate"),
    ("nativeOnCandidate", "native", "candidate"),
)
INPUT_REFUSAL = "input must be an explicit .cue/.json file or - for stdin"
EXPECTED_VALUE = "invalid JSON: expected value at line 1 column 1"


class ToolDrift(ValueError):
    """Executable identity failed before any fixture launch."""


@dataclass(frozen=True)
class Case:
    path: str
    name: str
    argv: tuple[str, ...]
    go_message: str
    location: str
    native_message: str
    after_copy: bool = False

    @property
    def operand(self):
        return self.argv[-1]

    @property
    def unsupported(self):
        return self.operand == "x5.jsonl"

    @property
    def fixture_copy(self):
        origin, target = pilot.FILETYPES_COPY
        return {"from": origin, "to": target} if self.after_copy else None

    @property
    def key(self):
        return self.path, self.name


def trailing(token):
    return f"invalid character '{token}' after top-level value"


def trailing_native(line, column):
    return f"invalid JSON: trailing characters at line {line} column {column}"


def beginning(token):
    return f"invalid character '{token}' looking for beginning of value"


# Independent process contracts from #530, not extracted from script regexes,
# historical outcomes or live stderr. In particular no Go 1.27 offset alternatives.
CASES = (
    Case(pilot.VET_TRAILING, "vet-trailing-garbage", ("vet", "schema.cue", "data-trailing-garbage.json"),
         trailing("h"), "4:1", trailing_native(4, 1)),
    Case(pilot.VET_TRAILING, "vet-trailing-mismatch", ("vet", "schema.cue", "data-trailing-mismatch.json"),
         trailing("{"), "4:1", trailing_native(4, 1)),
    Case(pilot.JSON_SYNTAX, "reject-missing-object-comma", ("export", "x1.json"),
         "invalid character '\"' after object key:value pair", "4:3",
         "invalid JSON: expected `,` or `}` at line 4 column 3"),
    Case(pilot.JSON_SYNTAX, "reject-trailing-colon", ("export", "x2.json"),
         trailing(":"), "1:6", trailing_native(1, 6)),
    Case(pilot.JSON_SYNTAX, "reject-bare-key", ("export", "x3.json"), beginning("b"), "1:1", EXPECTED_VALUE),
    Case(pilot.JSON_SYNTAX, "reject-empty-input", ("export", "x4.json"),
         "unexpected end of JSON input", "1:1", "invalid JSON: EOF while parsing a value at line 1 column 0"),
    Case(pilot.JSON_SYNTAX, "reject-malformed-jsonl", ("export", "x5.jsonl"), beginning("]"), "8:12", INPUT_REFUSAL),
    Case(pilot.ENCODING_JSONL, "reject-input-many", ("export", "input-many.json"),
         trailing("{"), "2:1", trailing_native(2, 1)),
    Case(pilot.ENCODING_JSONL, "reject-json-input-none", ("export", "json:", "input-none.none"),
         trailing("{"), "2:1", trailing_native(2, 1)),
    Case(pilot.FILETYPES, "reject-json-file", ("export", "json:", "somefile.cue"),
         beginning("a"), "1:1", EXPECTED_VALUE),
    Case(pilot.FILETYPES, "reject-json-extensionless", ("export", "json:", "somefile"),
         beginning("a"), "1:1", EXPECTED_VALUE, after_copy=True),
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_history():
    reports = {}
    for name, digest in RECEIPTS.items():
        data = (RECEIPT_DIR / name).read_bytes()
        sandbox.verify_digest(name, data, digest)
        reports[name] = ledger.load(data)
    return reports


def verify_tools(inputs):
    if sys.executable != sandbox.PYTHON:
        raise ToolDrift("requires the fixed #532 Python")
    for role, (path, digest) in pilot.TOOLS.items():
        binary = Path(path)
        try:
            valid = (path == inputs[role]["executable"] and digest == inputs[role]["executableSha256"]
                     and binary.resolve(strict=True) == binary and binary.is_file() and os.access(binary, os.X_OK))
            if valid:
                with binary.open("rb") as file:
                    valid = hashlib.file_digest(file, "sha256").hexdigest() == digest
        except OSError as error:
            raise ToolDrift(f"{role} executable unavailable") from error
        if not valid:
            raise ToolDrift(f"{role} executable path, mode or digest differs from #532")


def verify_sources(inputs, inventory, scratch):
    pins = {"reviewed": inventory["comparison"]["reviewedPin"],
            "candidate": inventory["candidateInventory"]["pin"]}
    for role in SOURCE_ROLES:
        root = pilot.ROOTS[role]
        if (str(root) != inputs[role]["sourceRoot"] or root.resolve(strict=True) != root
                or pins[role] != inputs[role]["sourcePin"]):
            raise ValueError(f"{role} source identity differs from #532")
    # The fixed helper rechecks both source NARs and the reviewed manifest.
    # It only hashes with offline Nix and a dummy store; never rerun the pilot.
    data = sandbox.run_report("candidate_inventory.py", scratch / "inventory",
                              (pilot.NIX, *(pilot.ROOTS[role] for role in SOURCE_ROLES)),
                              phase="inventory setup", timeout=180)
    sandbox.verify_digest("recomputed candidate inventory", data, RECEIPTS["candidate-inventory.json"])


def prepare_archives():
    prepared = (*pilot.json_syntax_cases(), *pilot.encoding_jsonl_cases(), *pilot.filetype_cases())
    by_case = {(case.path, case.name): case for case in prepared}
    # v11 stages the reviewed copy for all roles here. Guard equality,
    # but prepare each source's own original archive for the new replay.
    vet = {}
    for role in SOURCE_ROLES:
        fixture = pilot.ROOTS[role] / pilot.VET_TRAILING
        preamble, members = runner.archive(fixture)
        for case in CASES:
            if case.path == pilot.VET_TRAILING:
                label = case.operand.removeprefix("data-trailing-").removesuffix(".json")
                argv, _, _ = runner.vet_trailing_case(fixture, label)
                if argv != list(case.argv):
                    raise ValueError(f"{case.name}: guarded vet argv differs")
        vet[role] = pilot.Archive(sha256(fixture.read_bytes()), members, sha256(preamble))
    if vet["reviewed"] != vet["candidate"]:
        raise ValueError("vet_trailing archives are not byte-identical")

    archives = {pilot.VET_TRAILING: vet}
    for case in CASES:
        if case.path == pilot.VET_TRAILING:
            continue
        guarded = by_case[case.key]
        if guarded.argv != list(case.argv) or guarded.after_filetype_copy != case.after_copy:
            raise ValueError(f"{case.name}: guarded argv or copy state differs")
        archives[case.path] = {role: guarded.archives[role] for role in SOURCE_ROLES}
    return archives


def stages(case, archives):
    return {role: pilot.filetype_copy(archive.members, case.after_copy)
            for role, archive in archives[case.path].items()}


def bind_history(history, reconciliation, archives):
    if ((history["adapterVersion"], history["formatVersion"], runner.ADAPTER_VERSION) != (11, 11, 11)
            or reconciliation["pilot"] != {"inputs": history["inputs"], "formatVersion": 11,
                                          "sha256": RECEIPTS["pilot-v11.json"]}):
        raise ValueError("ledger does not identify the fixed v11 pilot")
    old = ledger.index_pilot(row for row in history["cases"]
                             if row["results"]["candidate"]["outcome"] == "known-diagnostic-drift")
    ledger.require_keys("wrapper removal cohort", old, {case.key for case in CASES})
    mapped = ledger.index_pilot(dict(row, case=row["pilotCase"]) for row in reconciliation["rows"]
                                if (row["path"], row["pilotCase"]) in old)
    ledger.require_keys("wrapper removal ledger bindings", mapped, old)
    bindings = {}
    for case in CASES:
        row, binding = old[case.key], mapped[case.key]
        roles = archives[case.path]
        historical = {**roles, "native": roles["reviewed"]}
        outcome = "unsupported" if case.unsupported else "pass"
        assertion = "unchanged" if case.path == pilot.VET_TRAILING else "changed"
        context = {"fixtureCopy": case.fixture_copy} if case.path == pilot.FILETYPES else {}
        evidence = ledger.pilot_evidence(row)
        source_roles = {"reviewed": "reviewed", "native": "reviewed",
                        "candidate": "reviewed" if case.path == pilot.VET_TRAILING else "candidate"}
        if (row["argv"] != list(case.argv)
                or any(result.get("sourceRole", source_roles[role]) != source_roles[role]
                       for role, result in row["results"].items())
                or row["archiveSha256"] != {role: a.sha256 for role, a in historical.items()}
                or evidence["pilotContext"] != context or evidence["pilotCoverage"] is not None
                or evidence["pilotOutcomes"] != {"reviewed": "pass", "native": outcome,
                                                 "candidate": "known-diagnostic-drift"}
                or (binding["relation"], binding["finding"], binding["assertion"]) != (
                    "copied", "diagnostic-drift", assertion)
                or (binding["requiredCase"], binding["requiredOutcome"]) != (case.name, outcome)
                or any(binding[key] != value for key, value in evidence.items())):
            raise ValueError(f"{case.name}: fixed pilot/archive/ledger binding differs")
        if case.path != pilot.VET_TRAILING:
            if (row["directiveSha256"] != {role: a.directive_sha256 for role, a in historical.items()}
                    or any(sha256(members[case.operand]) != row["operandSha256"]
                           for members in stages(case, archives).values())):
                raise ValueError(f"{case.name}: fixed directive or operand digest differs")
        bindings[case.key] = {"ledgerFinding": binding["finding"], "scriptAssertion": assertion,
                              "requiredCase": binding["requiredCase"],
                              "pilotOutcomes": evidence["pilotOutcomes"], "pilotSourceRoles": source_roles}
    return bindings


def guard_stage(work, members):
    if not work.is_dir() or work.resolve(strict=True) != work or work.name != "work":
        raise ValueError("physical work cwd required")
    files = {work / name: data for name, data in members.items()}
    directories = {parent for path in files for parent in path.parents if work in parent.parents}
    for path in work.rglob("*"):
        if path.is_symlink():
            raise ValueError("symlink in staged tree")
        if path in directories and path.is_dir():
            directories.remove(path)
        elif path in files and path.is_file() and path.read_bytes() == files[path]:
            del files[path]
        else:
            raise ValueError("unexpected or changed staged member")
    if files or directories:
        raise ValueError("missing staged member")


def invoke(case, tool, source, members):
    if case not in CASES or (tool, source) not in {(t, s) for _, t, s in LANES}:
        raise ValueError("unlisted diagnostic case or tool/source lane")
    if case.path == pilot.FILETYPES:
        pilot.guard_filetype_replay_members(source, case, members)
    if case.operand not in members or (case.argv[0] == "vet" and "schema.cue" not in members):
        raise ValueError("missing staged argv operand")
    with tempfile.TemporaryDirectory(prefix="conformance-") as temporary:
        root = Path(temporary).resolve(strict=True)
        if any(os.path.lexists(path / "cue.mod") for path in (root, *root.parents)):
            raise ValueError("ambient cue.mod outside the archive")
        work, home = root / "work", root / "home"
        work.mkdir()
        home.mkdir()
        for name, data in members.items():
            target = work / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        guard_stage(work, members)
        # Same launch isolation/limits as runner.invoke, but retain the real
        # cwd for full reviewed-wrapper matching. No argv needs path expansion.
        env = {"HOME": str(home), "PATH": "", "LANG": "C", "CUE_REGISTRY": "none",
               "TMPDIR": str(root), "XDG_CACHE_HOME": str(home / "cache"),
               "XDG_CONFIG_HOME": str(home / "config")}
        with tempfile.TemporaryFile(dir=root) as out, tempfile.TemporaryFile(dir=root) as err:
            with subprocess.Popen([pilot.TOOLS[tool][0], *case.argv], cwd=work, env=env,
                                  stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                  start_new_session=True, preexec_fn=runner.limits) as process:
                try:
                    status = process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    return work, (None, b"", b"")
            out.seek(0)
            err.seek(0)
            return work, (status, out.read(runner.LIMIT), err.read(runner.LIMIT))


def contract(case, tool):
    if tool == "native":
        return f"cuestacean: {case.native_message}\n".encode("ascii")
    tail = f"{case.go_message}:\n    ./{case.operand}:{case.location}\n"
    prefix = (f'invalid JSON for file "{pilot.WORK_PREFIX}{case.operand}": '
              if tool == "reviewed" else "invalid JSON: ")
    return (prefix + tail).encode("ascii")


def expected_outcome(case, lane):
    if lane == "candidate":
        return "known-diagnostic-drift"
    if lane in ("nativeOnReviewed", "nativeOnCandidate") and case.unsupported:
        return "unsupported"
    return "observed-rejection" if lane == "nativeOnCandidate" else "pass"


def observe(case, lane, tool, source, members, blocked):
    record = {"toolRole": tool, "sourceRole": source}
    if blocked:
        return dict(record, outcome="not-run", reason=f"{blocked} contract must match first")
    try:
        work, result = invoke(case, tool, source, members)
    except (OSError, ValueError, subprocess.SubprocessError):
        return dict(record, outcome="setup-error", reason="fixture staging or launch failed")
    status, out, err = result
    if status is None:
        return dict(record, outcome="timeout")
    if status not in (0, 1):
        return dict(record, outcome="abnormal-exit", exitCode=status)
    diagnostic = contract(case, tool)
    expected = diagnostic.replace(pilot.WORK_PREFIX.encode("ascii"), os.fsencode(work) + b"/")
    if result != (1, b"", expected):
        return dict(record, outcome="mismatch", reason="exact exit/stream contract differs",
                    exitCode=status, stdoutEmpty=not out)
    return dict(record, outcome=expected_outcome(case, lane), exitCode=status, stdoutEmpty=True,
                stdoutSha256=sha256(b""), diagnostic=diagnostic.decode("ascii"),
                stage="input-admission" if tool == "native" and case.unsupported else "json-decode")


def replay(case, members):
    results = {}
    blocked = None
    for lane, tool, source in LANES:
        results[lane] = observe(case, lane, tool, source, members[source], blocked)
        if blocked is None and results[lane]["outcome"] != expected_outcome(case, lane):
            blocked = lane
    return results


def report():
    if (platform.system(), platform.machine()) != ("Linux", "x86_64"):
        raise ValueError("only x86_64-linux #532 inputs are supported")
    receipts = read_history()
    old = receipts["pilot-v11.json"]
    inputs = old["inputs"]
    verify_tools(inputs)
    with tempfile.TemporaryDirectory(prefix="candidate-diagnostics-") as temporary:
        verify_sources(inputs, receipts["candidate-inventory.json"], Path(temporary).resolve(strict=True))
    archives = prepare_archives()
    bindings = bind_history(old, receipts["reconciliation-v11.json"], archives)
    rows = []
    for case in CASES:
        members = stages(case, archives)
        rows.append(dict(path=case.path, case=case.name, argv=list(case.argv), cwd="work/",
                         fixtureCopy=case.fixture_copy, historical=bindings[case.key],
                         stagedMemberSha256={role: {name: sha256(data) for name, data in files.items()}
                                             for role, files in members.items()},
                         results=replay(case, members)))
    return dict(kind="candidate-diagnostic-replay-only", baseCommit=BASE, formatVersion=1,
                adapterVersion=11, platform="x86_64-linux", validation="host-only", parityCredit="none",
                inputs=inputs, receiptSha256=RECEIPTS, cases=rows,
                archives={path: {role: dict(archiveSha256=a.sha256, directiveSha256=a.directive_sha256)
                                 for role, a in roles.items()} for path, roles in archives.items()})


def matched(current):
    rows = current["cases"]
    return [(row["path"], row["case"]) for row in rows] == [case.key for case in CASES] and all(
        {lane: record["outcome"] for lane, record in row["results"].items()}
        == {lane: expected_outcome(case, lane) for lane, _, _ in LANES}
        for case, row in zip(CASES, rows, strict=True)
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.parse_args()
    try:
        current = report()
    except ToolDrift as error:
        parser.exit(1, f"candidate diagnostics tool-drift: {error}\n")
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        parser.exit(1, f"candidate diagnostics setup-error: {error}\n")
    sys.stdout.write(ledger.json_receipt(current))
    return 0 if matched(current) else 1


if __name__ == "__main__":
    raise SystemExit(main())
