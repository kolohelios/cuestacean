#!/usr/bin/env python3
"""Opt-in #537 cmd_filetypes host evidence with the fixed #532 Linux inputs."""

import argparse
from dataclasses import dataclass
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("candidate_pilot", HERE / "candidate_pilot.py")
pilot = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pilot)
runner = pilot.runner
Absolute = pilot.AbsoluteFiletypeOperand
Nested = pilot.NestedFiletypeOperand
IN_MODULE = pilot.FiletypeReplayOperand.EXPORT_PACKAGE
WORK = pilot.WORK_PREFIX
COPY = pilot.FILETYPES_COPY

PYTHON = "/nix/store/kp6p38x6zb21n7gdlnp9nsm2aagq7sg2-python3-3.13.17/bin/python3"
# #532 inventory receipt, not a test oracle or a source of case IDs.
INVENTORY_SHA256 = "7ffafe0a0a31711ed819dc5f2d9537e375f9ad7afcda1704ca74324b00fcedf6"
LANES = {
    "reviewed": ("reviewed", "reviewed"),
    "native": ("native", "reviewed"),
    "candidate": ("candidate", "candidate"),
    "nativeOnCandidate": ("native", "candidate"),
}
INPUT_REFUSAL = b"cuestacean: input must be an explicit .cue/.json file or - for stdin\n"
OUTSIDE_ROOT = b'cannot determine import path for "./../somepkg" (dir outside of root)\n'
OUTSIDE_MODULE = b"cuestacean: target outside module: ${WORK}${/}somepkg\n"


@dataclass(frozen=True)
class Case:
    name: str
    operand: Absolute | Nested | pilot.FiletypeReplayOperand
    reviewed_case: str | None = None
    drift: str | None = None

    @property
    def nested(self):
        return isinstance(self.operand, Nested)

    @property
    def after_copy(self):
        return not isinstance(self.operand, Absolute) or self.operand.after_copy

    @property
    def argv(self):
        if isinstance(self.operand, Absolute):
            return ["export", self.operand.script_operand]
        if isinstance(self.operand, Nested):
            return ["export", self.operand.value]
        return self.operand.value.argv


ROOT_CASES = (
    Case("absolute-package", Absolute.ABSOLUTE_PACKAGE, "reject-absolute-package", "behavior"),
    Case("absolute-package-slash", Absolute.ABSOLUTE_PACKAGE_SLASH, "reject-absolute-package-slash", "behavior"),
    Case("absolute-extensionless", Absolute.ABSOLUTE_EXTENSIONLESS, "reject-absolute-extensionless",
         "diagnostic-classification"),
)
SETUP = Case("native-in-module-setup", IN_MODULE)
NESTED_CASES = (
    Case("nested-module-relative", Nested.RELATIVE),
    Case("nested-module-absolute", Nested.ABSOLUTE),
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def json_receipt(value):
    return json.dumps(value, indent=2, sort_keys=True) + "\n"


def preflight():
    if (platform.system(), platform.machine()) != ("Linux", "x86_64"):
        raise ValueError("candidate paths evidence requires x86_64-linux")
    if sys.executable != PYTHON:
        raise ValueError("candidate paths evidence requires the fixed #532 Python")
    # Authenticate both source NARs, the exact three executable paths/digests,
    # the reviewed manifest and fixed inventory, then the original archive
    # roles, raw directives/blocks (Apache-2.0), and whole member bytes.
    inputs = pilot.verify_inputs()
    inventory = pilot.sources.report(pilot.NIX, pilot.ROOTS["reviewed"], pilot.ROOTS["candidate"])
    if sha256(json_receipt(inventory).encode("utf-8")) != INVENTORY_SHA256:
        raise ValueError("fixed #532 inventory receipt differs")
    return inputs, pilot.prepare_filetypes()


def members_for(case, source, archives):
    archive = archives[source]
    if (archive.sha256 != pilot.FILETYPES_ARCHIVE_SHA256[source]
            or archive.directive_sha256 != pilot.FILETYPES_DIRECTIVE_SHA256[source]):
        raise ValueError("unexpected filetypes archive role")
    members = pilot.filetype_copy(archive.members, case.after_copy)
    pilot.guard_filetype_replay_members(source, case, members)
    return members


def guard_stage(root, cwd, case, members):
    work = root / "work"
    expected_cwd = work / "nested" if case.nested else work
    marker = root / "cue.mod"
    if (cwd != expected_cwd or not cwd.is_dir() or cwd.resolve(strict=True) != cwd
            or marker.is_symlink() or not marker.is_dir() or any(marker.iterdir())):
        raise ValueError("wrong physical cwd or missing/changed empty parent cue.mod marker")

    # Exact staged tree, including intermediate dirs. Do not follow a
    # symlink, even one pointing to the correct bytes inside this tree.
    entries = {work / name: content for name, content in members.items()}
    directories = {parent for path in entries for parent in path.parents if work in parent.parents}
    pending = [work]
    while pending:
        for path in pending.pop().iterdir():
            if path.is_symlink():
                raise ValueError("symlink in staged filetypes tree")
            if path in directories and path.is_dir():
                directories.remove(path)
                pending.append(path)
            elif path in entries and path.is_file() and path.read_bytes() == entries[path]:
                del entries[path]
            else:
                raise ValueError("unexpected or changed staged filetypes member")
    if entries or directories:
        raise ValueError("missing staged filetypes member")


def invoke(case, lane, members):
    # The unchanged pilot launcher cannot combine candidate-tree/native root
    # lanes with the exact tree guard and the new post-copy setup control.
    if (case not in (*ROOT_CASES, SETUP, *NESTED_CASES) or lane not in LANES
            or (case.nested and lane not in ("candidate", "nativeOnCandidate"))
            or (case == SETUP and lane != "nativeOnCandidate")):
        raise ValueError("unlisted filetypes case or lane")
    tool, source = LANES[lane]
    pilot.guard_filetype_replay_members(source, case, members)
    with tempfile.TemporaryDirectory(prefix="conformance-") as temporary:
        root = Path(temporary).resolve(strict=True)
        work, home = root / "work", root / "home"
        for directory in (work, home, root / "cue.mod"):
            directory.mkdir()
        for name, data in members.items():
            target = work / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        cwd = work / "nested" if case.nested else work
        guard_stage(root, cwd, case, members)
        argv = case.argv
        # Only the fixed absolute operand slots bind to the physical root.
        # String concatenation retains the deliberate trailing slash.
        if argv[-1].startswith(WORK):
            argv[-1] = str(work) + "/" + argv[-1].removeprefix(WORK).replace("${/}", "/")
        env = {"HOME": str(home), "PATH": "", "LANG": "C", "CUE_REGISTRY": "none",
               "TMPDIR": str(root), "XDG_CACHE_HOME": str(home / "cache"),
               "XDG_CONFIG_HOME": str(home / "config")}
        with tempfile.TemporaryFile(dir=root) as out, tempfile.TemporaryFile(dir=root) as err:
            with subprocess.Popen([pilot.TOOLS[tool][0], *argv], cwd=cwd, env=env,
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


def observation(case, lane, archives, blocked=None):
    tool, source = LANES[lane]
    record = dict(toolRole=tool, sourceRole=source)
    if blocked:
        return dict(record, outcome="not-run", reason=blocked)
    try:
        work, result = invoke(case, lane, members_for(case, source, archives))
    except (OSError, ValueError, subprocess.SubprocessError):
        return dict(record, outcome="error", reason="fixture setup or execution failed")
    status, out, err = result
    if status is None:
        return dict(record, outcome="timeout")
    if status not in (0, 1):
        return dict(record, outcome="error", reason="abnormal exit", exitCode=status)

    outcome, stage, diagnostic = "pass", "export", b""
    if case == SETUP or (tool == "candidate" and case in ROOT_CASES[:2]):
        matched = runner.compare(result, pilot.FILETYPE_REPLAY_VALUE, "json", tool)[0] == "pass"
        if tool == "candidate":
            matched = matched and out == archives[source].members[pilot.FILETYPES_GOLDEN]
        else:
            outcome = "setup-pass"
    else:
        if tool == "reviewed":
            stage = "input-admission"
            diagnostic = f'cannot use absolute directory "{case.argv[-1]}" as package path\n'.encode("ascii")
        elif tool == "candidate":
            if case.nested:
                stage, diagnostic = "module-admission", OUTSIDE_ROOT
            else:
                stage, diagnostic = "file-as-package", b"./somefile is a file and not a package directory\n"
        elif case.operand is Nested.RELATIVE:
            outcome, stage, diagnostic = "observed", "module-admission", OUTSIDE_MODULE
        else:
            outcome = "observed" if case.nested else "unsupported"
            stage, diagnostic = "input-admission", INPUT_REFUSAL
        # Check the full, real path before rendering a stable receipt. Go's
        # OUTSIDE_ROOT diagnostic stays relative even for the absolute argv.
        expected = diagnostic.replace(b"${/}", b"/").replace(b"${WORK}", os.fsencode(work))
        matched = result == (1, b"", expected)
    if not matched:
        return dict(record, outcome="mismatch", reason="did not match exact exit/stream contract")
    return dict(record, outcome=outcome, stage=stage, exitCode=status, stdoutEmpty=not out,
                stdoutSha256=sha256(out), diagnostic=diagnostic.decode("ascii"))


def row(case, archives, results):
    sources = {record["sourceRole"] for record in results.values() if record["outcome"] != "not-applicable"}
    source_file, copied_file = COPY
    receipt = dict(
        path=pilot.FILETYPES, case=case.name, argv=case.argv, cwd="work/nested" if case.nested else "work",
        parentModuleMarker="cue.mod", fixtureCopy={"from": source_file, "to": copied_file} if case.after_copy else None,
        memberSha256={source: {name: sha256(data) for name, data in members_for(case, source, archives).items()}
                      for source in sorted(sources)}, results=results,
    )
    if case.reviewed_case:
        receipt.update(reviewedCase=case.reviewed_case, goDrift=case.drift)
    if case in ROOT_CASES[:2]:
        receipt["goldenSha256"] = sha256(archives["candidate"].members[pilot.FILETYPES_GOLDEN])
    if case.nested:
        receipt["setupControls"] = [ROOT_CASES[0].name, SETUP.name]
    return receipt


def report():
    inputs, archives = preflight()
    cases = []
    for case in ROOT_CASES:
        reviewed = observation(case, "reviewed", archives)
        native = observation(case, "native", archives)
        controls_ok = reviewed["outcome"] == "pass" and native["outcome"] == "unsupported"
        candidate = observation(case, "candidate", archives,
                                None if controls_ok else "reviewed-source controls must match")
        native_candidate = observation(case, "nativeOnCandidate", archives,
                                       None if candidate["outcome"] == "pass" else "candidate Go contract must match")
        cases.append(row(case, archives, dict(reviewed=reviewed, native=native, candidate=candidate,
                                               nativeOnCandidate=native_candidate)))
    setup = observation(SETUP, "nativeOnCandidate", archives)
    cases.append(row(SETUP, archives, dict(nativeOnCandidate=setup)))
    ready = cases[0]["results"]["candidate"]["outcome"] == "pass" and setup["outcome"] == "setup-pass"
    for case in NESTED_CASES:
        candidate = observation(case, "candidate", archives, None if ready else "both in-module controls must match")
        native_candidate = observation(case, "nativeOnCandidate", archives,
                                       None if candidate["outcome"] == "pass" else "candidate Go contract must match")
        cases.append(row(case, archives, dict(reviewed=dict(toolRole="reviewed", sourceRole="reviewed",
                                                            outcome="not-applicable"),
                                               candidate=candidate, nativeOnCandidate=native_candidate)))
    archive_roles = ("reviewed", "candidate")
    return dict(formatVersion=1, platform="x86_64-linux", adapterVersion=runner.ADAPTER_VERSION,
                parityCredit="none", inputs=inputs, inventorySha256=INVENTORY_SHA256,
                archiveSha256={role: archives[role].sha256 for role in archive_roles},
                directiveSha256={role: archives[role].directive_sha256 for role in archive_roles}, cases=cases)


def matched(current):
    expected = {
        **{case.name: dict(reviewed="pass", native="unsupported", candidate="pass", nativeOnCandidate="unsupported")
           for case in ROOT_CASES},
        SETUP.name: dict(nativeOnCandidate="setup-pass"),
        **{case.name: dict(reviewed="not-applicable", candidate="pass", nativeOnCandidate="observed")
           for case in NESTED_CASES},
    }
    rows = current["cases"]
    return [row["case"] for row in rows] == list(expected) and all(
        {lane: record["outcome"] for lane, record in row["results"].items()} == expected[row["case"]] for row in rows
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        current = report()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        parser.exit(1, f"candidate paths preflight failed: {error}\n")
    print(json_receipt(current), end="")
    return 0 if matched(current) else 1


if __name__ == "__main__":
    raise SystemExit(main())
