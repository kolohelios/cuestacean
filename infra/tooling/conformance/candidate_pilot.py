#!/usr/bin/env python3
"""Opt-in #401 comparison using the realized x86_64-linux pilot inputs only."""

import argparse
from dataclasses import dataclass
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess


HERE = Path(__file__).resolve().parent


def load_local(name):
    # The documented invocation uses isolated Python, without local sys.path.
    spec = importlib.util.spec_from_file_location(name, HERE / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


runner = load_local("run")
sources = load_local("candidate_inventory")

NIX = Path("/nix/store/yhr7fyambqxzwvr8z3scq302vdc2dyzp-nix-2.34.9/bin/nix")
ROOTS = {
    "reviewed": Path("/nix/store/f2wbig2h7zi6q39ynn7sakvp50m4j3i5-source"),
    "candidate": Path("/nix/store/7cbl1p0didfw4h2z2bk5lk1s09cmla2f-cue-81b90d2963ed1d60b99306e45507fe6d73f37bb5-source"),
}
# Exact executable receipts from the documented locked derivations, not PATH
# lookups or self-reported versions (the reviewed CLI reports '(devel)').
TOOLS = {
    "native": ("/nix/store/3cvjw1h4kzcn0vgf8vm4y6lg8bqi9lrd-cuestacean/bin/cuestacean",
               "d0823f362db59197c539861c1ac3da0e72d99b264a69666b2d0f7de6612a6743"),
    "reviewed": ("/nix/store/nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue",
                 "e67cd476bb3e54cab81b60a3a041fdc969377d659001984368bfe28a77ec294a"),
    "candidate": ("/nix/store/23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue",
                  "9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb"),
}
ISSUE174 = runner.CLI + "issue174.txtar"
VET_TRAILING = runner.CLI + "vet_trailing.txtar"

# Go CUE v0.16.1 and v0.18.0 (Apache-2.0). These are the only changed
# archives admitted: pin both complete archives, including the evaluator dumps
# (staged as context, never used as expectations).
EXPORT_ARCHIVE_SHA256 = {
    runner.LANG + "000.txtar": {
        "reviewed": "4f195886888dc4c5e5bc860b2dfe750b613e9cc2002876a8e413303ed98f6cdd",
        "candidate": "d65247000b152e3508221835f58b244c01fc578ac520cff02f0fd8dc783c0d7b",
    },
    runner.LANG + "003.txtar": {
        "reviewed": "5bac57c6b371c1196544e677ac3f3dd7eebf4dbddacec8c175ead29193b804e1",
        "candidate": "e8b3cb7b32b19be6adf9959d085a5f8feb239ae5a97430f1432c79920c7a5f17",
    },
}
CANDIDATE_PREAMBLE = "#inlinetest:exclude skip — tests export format, not evaluator semantics\n".encode("utf-8")


@dataclass(frozen=True)
class Archive:
    sha256: str
    members: dict[str, bytes]


@dataclass(frozen=True)
class Case:
    path: str
    name: str
    argv: list[str]
    archives: dict[str, Archive]
    contract: str | runner.Rejection
    expected: object = None
    bad_token: bytes | None = None
    in_cue_sha256: str | None = None


def verify_inputs():
    if runner.ADAPTER_VERSION != 11:
        raise ValueError("pilot requires the reviewed v11 adapter")
    pins = {"reviewed": sources.load_inventory().PIN, "candidate": sources.CANDIDATE_PIN}
    receipt = {}
    for role, root in ROOTS.items():
        if sources.verify_source(NIX, root, pins[role]) != root:
            raise ValueError(f"{role} source did not resolve to the fixed root")
        receipt[role] = {"sourceRoot": str(root), "sourcePin": pins[role]}
    receipt["native"] = {"baseRevision": "0e627ec493966e56fc57420a5b7bbc0f4ae4a9e9"}
    for role, (tool, expected) in TOOLS.items():
        if Path(tool).resolve(strict=True) != Path(tool):
            raise ValueError(f"{role} executable did not resolve to the fixed path")
        with open(tool, "rb") as binary:
            if hashlib.file_digest(binary, "sha256").hexdigest() != expected:
                raise ValueError(f"{role} executable digest mismatch")
        receipt[role].update(executable=tool, executableSha256=expected)
    return receipt


def export_cases(path):
    expected_digests = EXPORT_ARCHIVE_SHA256[path]
    archives = {}
    common_members = {"in.cue", "out/eval/stats", "out/evalalpha"}
    for role, expected_preamble, expected_members in (
        ("reviewed", b"", common_members | {"out/compile"}),
        ("candidate", CANDIDATE_PREAMBLE, common_members),
    ):
        archive_path = ROOTS[role] / path
        preamble, members = runner.archive(archive_path)
        if preamble != expected_preamble:
            raise ValueError(f"unexpected {role} evaluator preamble: {path}")
        if members.keys() != expected_members:
            raise ValueError(f"unexpected {role} evaluator context: {path}")
        # Both reads are from the already verified immutable tree.
        digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
        archives[role] = Archive(digest, members)
    source = archives["reviewed"].members["in.cue"]
    if source != archives["candidate"].members["in.cue"]:
        raise ValueError(f"pilot evaluator in.cue is not byte-identical: {path}")
    for role, archive in archives.items():
        if archive.sha256 != expected_digests[role]:
            raise ValueError(f"unexpected {role} evaluator archive digest: {path}")
    archives["native"] = archives["reviewed"]
    source_digest = hashlib.sha256(source).hexdigest()
    # Do not interpret the preamble or invoke any part of the Go harness.
    # Publish and vet the original operand with each tree's complete members.
    return [
        Case(path, "in.cue:export", ["export", "in.cue"], archives, "json",
             expected=runner.typed(runner.LITERAL_EXPORTS[path]), in_cue_sha256=source_digest),
        Case(path, "in.cue:vet-concrete", ["vet", "-c", "in.cue"], archives, "silent",
             in_cue_sha256=source_digest),
    ]


def unchanged_case(path, name, digest, prepared, bad_token=None):
    argv, members, contract = prepared
    return Case(path, name, argv, dict.fromkeys(TOOLS, Archive(digest, members)), contract, bad_token=bad_token)


def prepare_cases():
    # Preserve the strict whole-archive equality guard for the script cases.
    # Use the reviewed copy for all three tools.
    archives = []
    for path in (ISSUE174, VET_TRAILING):
        reviewed = ROOTS["reviewed"] / path
        candidate = ROOTS["candidate"] / path
        data = reviewed.read_bytes()
        if data != candidate.read_bytes():
            raise ValueError(f"pilot archive is not byte-identical: {path}")
        archives.append((reviewed, hashlib.sha256(data).hexdigest()))
    (issue, issue_sha), (vet, vet_sha) = archives
    cases = [
        unchanged_case(ISSUE174, "reject-missing-package-declaration", issue_sha, runner.missing_package_case(issue)),
        unchanged_case(VET_TRAILING, "vet-trailing-garbage", vet_sha, runner.vet_trailing_case(vet, "garbage"), b"h"),
        unchanged_case(VET_TRAILING, "vet-trailing-mismatch", vet_sha, runner.vet_trailing_case(vet, "mismatch"), b"{"),
    ]
    for path in EXPORT_ARCHIVE_SHA256:
        cases.extend(export_cases(path))
    return cases


def observe(role, case):
    try:
        result = runner.invoke(TOOLS[role][0], case.argv, case.archives[role].members)
        verdict = runner.compare(result, case.expected, case.contract, role)
    except (OSError, ValueError, subprocess.SubprocessError):
        return "error", f"{role} fixture setup or execution failed"
    if verdict[0] != "pass" or case.bad_token is None or role == "native":
        return verdict

    # The v11 category assertion accepts both stderr forms. Compare the exact
    # observed diagnostics for these two vet cases, allowing only the reviewed
    # per-invocation workdir prefix to vary. The shared contract already checked
    # exit 1 and empty stdout. No other candidate difference is blessed.
    name = case.argv[-1].encode()
    tail = (b"invalid character '" + case.bad_token + b"' after top-level value:\n"
            b"    ./" + name + b":4:1\n")
    stderr = result[2]
    reviewed = (rb'invalid JSON for file "[^"\r\n]+/conformance-[^/"\r\n]+/work/'
                + re.escape(name + b'": ' + tail))
    if re.fullmatch(reviewed, stderr):
        return verdict
    if role == "candidate" and stderr == b"invalid JSON: " + tail:
        return "known-diagnostic-drift", "omitted file wrapper; same trailing JSON token and location"
    return "mismatch", f"{role} did not match the pilot's exact trailing JSON diagnostic"


def report():
    inputs = verify_inputs()
    rows = []
    for case in prepare_cases():
        reviewed = observe("reviewed", case)
        native = observe("native", case)
        candidate = (observe("candidate", case) if reviewed[0] == native[0] == "pass"
                     else ("not-run", "reviewed and native controls must both pass"))
        results = {role: dict(outcome=outcome, reason=reason)
                   for role, (outcome, reason) in (("reviewed", reviewed), ("native", native), ("candidate", candidate))}
        row = dict(path=case.path, case=case.name, argv=case.argv, results=results,
                   archiveSha256={role: archive.sha256 for role, archive in case.archives.items()})
        if case.in_cue_sha256 is not None:
            row["inCueSha256"] = case.in_cue_sha256
        rows.append(row)
    return dict(formatVersion=2, adapterVersion=runner.ADAPTER_VERSION, inputs=inputs, cases=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        current = report()
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"pilot preflight failed: {error}\n")
    print(json.dumps(current, indent=2, sort_keys=True))
    return int(any(
        row["results"]["reviewed"]["outcome"] != "pass" or row["results"]["native"]["outcome"] != "pass"
        or row["results"]["candidate"]["outcome"] not in ("pass", "known-diagnostic-drift")
        for row in current["cases"]
    ))


if __name__ == "__main__":
    raise SystemExit(main())
