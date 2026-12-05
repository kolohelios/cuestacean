#!/usr/bin/env python3
"""Opt-in #401 comparison using the realized x86_64-linux pilot inputs only."""

import argparse
from dataclasses import dataclass, replace
from enum import Enum
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import tempfile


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
JSON_SYNTAX = runner.CLI + "json_syntax_error.txtar"
ENCODING_JSONL = runner.CLI + "encoding_jsonl.txtar"
FILETYPES = runner.CLI + "cmd_filetypes.txtar"
RESOLVE = "cue/testdata/resolve/023_correct_error_messages.txtar"
DOTFILE = runner.CLI + "dotfile.txtar"
ISSUE425 = runner.CLI + "issue425.txtar"

# Unchanged Go CUE v0.16.1/v0.18.0 archives (Apache-2.0). These digests
# are fixed, not merely a check that the two sources agree.
GAP_ARCHIVE_SHA256 = {
    DOTFILE: "ecde39ec359998933727dfc06b97b83c4c28edb4267ce27f24321a548ec115fd",
    ISSUE425: "d0cc9596e217ca163be44969ffb2d957f594a56bb038fb9c8fbc1e4e7b9ac327",
}

DOTFILE_MEMBER_SHA256 = {
    ".foo/x.cue": "90dbb2037fd887e38ce1fe8deca551e68e23bf65312f07f328c463a03d76e317",
    "stdout.golden": "5e382948898d50a1604949c2d16be30c176ef23db6c312c36c5d02418cff3a31",
}

# Go CUE v0.16.1 and v0.18.0 (Apache-2.0). Pin both complete evaluator
# archives, including the dumps (staged as context, never used as expectations).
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

# json_syntax_error.txtar from the same Apache-2.0 trees. The directive
# digests cover each raw preamble, including comments and whitespace. The
# candidate script's Go 1.27 offset alternatives are not live expectations.
JSON_SYNTAX_ARCHIVE_SHA256 = {
    "reviewed": "3009c000a94096745be4df99a21a8ad4a632af5d17720100cb6d5c3b3813e5b0",
    "candidate": "ef5e6c8889734aedfc862190b5ef2835cf01ffa14c1a3aa7c2d5634f3af3fbde",
}
JSON_SYNTAX_DIRECTIVE_SHA256 = {
    "reviewed": "706af76e7fd2223df4be9fe649aaec91e090ecc40ee088b83263951ff426415d",
    "candidate": "c311b0727d5f32a7304db622878345f7175f8b44255897d6701a70ea16b3d95b",
}


# encoding_jsonl.txtar from the same Apache-2.0 trees. Only the preambles
# differ, including an unadapted import diagnostic; neither script is run.
ENCODING_JSONL_ARCHIVE_SHA256 = {
    "reviewed": "921de86100a91d2da2b31ef81398ecadbdfaeb0988303e5b83ef25004354ef96",
    "candidate": "415188c57541f8dc3c1b10cce4fa19948eb71f150b7f266dc4f46e4525fd67f6",
}
ENCODING_JSONL_DIRECTIVE_SHA256 = {
    "reviewed": "65e53cccbf6a46c078dda528625c16e2c6076b146dcc01164fcb5c2c0d4d64ed",
    "candidate": "daa6bfa5dc907f9202b13d1cf28a226fb04d688f1ee6ed33491e02b388b8de57",
}

# cmd_filetypes.txtar from the same Apache-2.0 trees. The candidate changes
# the absolute package assertions and adds two nested-module assertions.
FILETYPES_ARCHIVE_SHA256 = {
    "reviewed": "bfbf9f04c95c0c8e9fd0b2f35c8344bdc5b448d86a5a8ccaf893e54bf5dc8046",
    "candidate": "ea8015255b35eb22e22349f06c7592201e8edbf53968d38ff7f4f047d27efe2b",
}
FILETYPES_DIRECTIVE_SHA256 = {
    "reviewed": "30684d005f88a032406aaecb67c9675c664a007dd9b61c4ed399699a446170b8",
    "candidate": "e99080bda78a60d8a234851972fbc35284d162544a78cec688e07e5f0dfc445e",
}
FILETYPES_COPY = ("somefile.cue", "somefile")
FILETYPES_GOLDEN = "export.golden"
FILETYPES_SHARED_MEMBERS = {"cue.mod/module.cue", "somefile.cue", "somepkg/somefile.cue", FILETYPES_GOLDEN}
FILETYPES_NESTED_MEMBERS = {"nested/cue.mod/module.cue", "nested/x.cue"}
RELATIVE_FILETYPE_SPECS = (
    ("reject-json-file", ["export", "json:", "somefile.cue"], False),
    ("export-cue-file", ["export", "cue:", "somefile.cue"], False),
    ("reject-json-extensionless", ["export", "json:", "somefile"], True),
    ("export-cue-extensionless", ["export", "cue:", "somefile"], True),
)


class AbsoluteFiletypeOperand(Enum):
    ABSOLUTE_PACKAGE = "somepkg"
    ABSOLUTE_PACKAGE_SLASH = "somepkg/"
    ABSOLUTE_EXTENSIONLESS = "somefile"

    @property
    def after_copy(self):
        return self is AbsoluteFiletypeOperand.ABSOLUTE_EXTENSIONLESS

    @property
    def script_operand(self):
        # Receipt notation only. Never passed to a process or expanded.
        return "${WORK}${/}" + self.value.replace("/", "${/}")


class NestedFiletypeOperand(Enum):
    RELATIVE = "./../somepkg"
    ABSOLUTE = "${WORK}${/}somepkg"


WORK_PREFIX = "${WORK}${/}"
FILETYPE_REPLAY_VALUE = runner.exact_json(b'{"a": 5}')


@dataclass(frozen=True)
class FiletypeAssertion:
    args: tuple[str, ...]
    after_copy: bool = False
    directory: bool = False
    go_stderr: str | None = None
    native_stderr: str | None = None
    script_stderr: str | None = None
    native_gap: str | None = None

    @property
    def argv(self):
        return ["export", *self.args]

    def assertion_block(self):
        # Original Linux assertions from the Apache-2.0 archives, as data.
        command = "exec cue export " + " ".join(arg or "''" for arg in self.args)
        if self.go_stderr is None:
            return [command.encode("ascii") + b"\n", b"cmp stdout export.golden\n"]
        return [("! " + command + "\n").encode("ascii"),
                f"stderr '{self.script_stderr or self.go_stderr}'\n".encode("ascii")]


class FiletypeReplayOperand(Enum):
    # Closed allowlist for the eleven previously untested v11 ledger rows.
    # Entries determine literal argv, fixture state and independent contracts.
    REJECT_EMPTY_FILE_NAME = FiletypeAssertion(
        ("",), go_stderr="empty file name", native_stderr="cuestacean: empty file name")
    REJECT_UNKNOWN_FILETYPE = FiletypeAssertion(
        ("cue+date:", "somefile.cue"), go_stderr="unknown filetype date",
        native_stderr="cuestacean: unsupported input filetype: cue+date")
    EXPORT_FILE = FiletypeAssertion(("somefile.cue",))
    EXPORT_DOT_FILE = FiletypeAssertion(("./somefile.cue",))
    EXPORT_ABSOLUTE_FILE = FiletypeAssertion((WORK_PREFIX + "somefile.cue",))
    EXPORT_PACKAGE = FiletypeAssertion(("./somepkg",), directory=True)
    EXPORT_PACKAGE_SLASH = FiletypeAssertion(("./somepkg/",), directory=True)
    EXPORT_CUE_DOT_EXTENSIONLESS = FiletypeAssertion(("cue:", "./somefile"), after_copy=True)
    EXPORT_CUE_ABSOLUTE_EXTENSIONLESS = FiletypeAssertion(("cue:", WORK_PREFIX + "somefile"), after_copy=True)
    REJECT_BARE_EXTENSIONLESS = FiletypeAssertion(
        ("somefile",), after_copy=True,
        go_stderr='standard library import path "somefile" cannot be imported as a CUE package',
        native_stderr="cuestacean: input must be an explicit .cue/.json file or - for stdin",
        native_gap="standard-library package lookup is not supported")
    REJECT_RELATIVE_FILE_AS_PACKAGE = FiletypeAssertion(
        ("./somefile",), after_copy=True, go_stderr="./somefile is a file and not a package directory",
        native_stderr="cuestacean: expected a directory and relative target: " + WORK_PREFIX + "somefile",
        script_stderr=r"\./somefile is a file and not a package directory")

    @property
    def case(self):
        return self.name.lower().replace("_", "-")


class DotfileOperand(Enum):
    DIRECTORY = "./.foo"


# resolve/023 from Go CUE v0.16.1 and v0.18.0 (Apache-2.0). The raw
# preamble and original in.cue are separate receipts; the candidate source
# hash includes the full multiline @test. The harness members are context only.
RESOLVE_ARCHIVE_SHA256 = {
    "reviewed": "7ee5c69f9b9ae877b117f67193f2096f014998d87b6edded999b09d1a8c4cb51",
    "candidate": "4885e8da97fbe90573c222a255a42bdc4b43dd61c86b58256524b6596687bfff",
}
RESOLVE_DIRECTIVE_SHA256 = {
    "reviewed": "f71dcda7b11dde3b5300bae5122c9e81f8be17e8bc06def40a805d6b8ea2d509",
    "candidate": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
}
RESOLVE_IN_CUE_SHA256 = {
    "reviewed": "d57bf84109ab789218b6ad666140b5597c81740b2a775a99e7d3ec23fb414f47",
    "candidate": "9bf27c668aac68d035f8e72a306ae680faedc3f624bc4144ac118d589fd338c4",
}


@dataclass(frozen=True)
class Archive:
    sha256: str
    members: dict[str, bytes]
    directive_sha256: str | None = None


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
    candidate_drift: runner.Rejection | None = None
    go_stdout_golden: str | None = None
    after_filetype_copy: bool = False

    def staged_members(self, role):
        return filetype_copy(self.archives[role].members, self.after_filetype_copy)


def filetype_copy(members, after_copy):
    if not after_copy:
        return members
    source, target = FILETYPES_COPY
    return {**members, target: members[source]}


@dataclass(frozen=True)
class AbsoluteFiletypeProbe:
    operand: AbsoluteFiletypeOperand
    archives: dict[str, Archive]

    def staged_members(self, role):
        return filetype_copy(self.archives[role].members, self.operand.after_copy)


@dataclass(frozen=True)
class NestedFiletypeProbe:
    operand: NestedFiletypeOperand
    archives: dict[str, Archive]

    def staged_members(self):
        # Both binaries observe exactly the candidate's post-copy state.
        return filetype_copy(self.archives["candidate"].members, True)


@dataclass(frozen=True)
class FiletypeReplayProbe:
    operand: FiletypeReplayOperand
    archives: dict[str, Archive]

    def staged_members(self, role):
        return filetype_copy(self.archives[role].members, self.operand.value.after_copy)


@dataclass(frozen=True)
class ResolveProbe:
    archives: dict[str, Archive]


@dataclass(frozen=True)
class ArchiveGapProbe:
    path: str
    archives: dict[str, Archive]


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


def json_syntax_cases():
    # Typed operands and the exact Go 1.26.10 diagnostics are authored here,
    # not parsed from the testscript or obtained from another executable.
    specs = (
        ("missing-object-comma", "x1.json", b"4:3",
         b"invalid character '\"' after object key:value pair",
         b"invalid JSON: expected `,` or `}` at line 4 column 3"),
        ("trailing-colon", "x2.json", b"1:6",
         b"invalid character ':' after top-level value",
         b"invalid JSON: trailing characters at line 1 column 6"),
        ("bare-key", "x3.json", b"1:1",
         b"invalid character 'b' looking for beginning of value",
         b"invalid JSON: expected value at line 1 column 1"),
        ("empty-input", "x4.json", b"1:1",
         b"unexpected end of JSON input",
         b"invalid JSON: EOF while parsing a value at line 1 column 0"),
        ("malformed-jsonl", "x5.jsonl", b"8:12",
         b"invalid character ']' looking for beginning of value",
         b"input must be an explicit .cue/.json file or - for stdin"),
    )
    archives = {}
    for role, root in ROOTS.items():
        archive_path = root / JSON_SYNTAX
        preamble, members = runner.archive(archive_path)
        directives = hashlib.sha256(preamble).hexdigest()
        if directives != JSON_SYNTAX_DIRECTIVE_SHA256[role]:
            raise ValueError(f"unexpected {role} JSON syntax directives: {JSON_SYNTAX}")
        if members.keys() != {operand for _, operand, *_ in specs}:
            raise ValueError(f"unexpected {role} JSON syntax members: {JSON_SYNTAX}")
        archives[role] = Archive(hashlib.sha256(archive_path.read_bytes()).hexdigest(), members, directives)
    if archives["reviewed"].members != archives["candidate"].members:
        raise ValueError(f"JSON syntax members are not byte-identical: {JSON_SYNTAX}")
    for role, archive in archives.items():
        if archive.sha256 != JSON_SYNTAX_ARCHIVE_SHA256[role]:
            raise ValueError(f"unexpected {role} JSON syntax archive digest: {JSON_SYNTAX}")
    archives["native"] = archives["reviewed"]

    cases = []
    for label, operand, location, go_message, native_message in specs:
        name = operand.encode()
        tail = go_message + b":\n    ./" + name + b":" + location + b"\n"
        reviewed = (rb'\Ainvalid JSON for file "[^"\r\n]+/conformance-[^/"\r\n]+/work/'
                    + re.escape(name + b'": ' + tail) + rb"\Z")
        candidate = rb"\A" + re.escape(b"invalid JSON: " + tail) + rb"\Z"
        gap = "native export does not infer JSON Lines from a .jsonl operand" if operand == "x5.jsonl" else None
        native = rb"\A" + re.escape(b"cuestacean: " + native_message + b"\n") + rb"\Z"
        contract = runner.Rejection(label, reviewed, native, gap)
        cases.append(Case(JSON_SYNTAX, f"reject-{label}", ["export", operand], archives, contract,
                          candidate_drift=replace(contract, oracle_pattern=candidate)))
    return cases


def encoding_jsonl_cases():
    expected_members = {
        "input-none.none", "input-jsonl.jsonl", "input-ndjson.ndjson", "input-ldjson.ldjson",
        "export.stdout", "input-one.json", "export-one.stdout", "input-many.json", "import.stderr",
    }
    archives = {}
    for role, root in ROOTS.items():
        archive_path = root / ENCODING_JSONL
        preamble, members = runner.archive(archive_path)
        directives = hashlib.sha256(preamble).hexdigest()
        if directives != ENCODING_JSONL_DIRECTIVE_SHA256[role]:
            raise ValueError(f"unexpected {role} encoding JSONL directives: {ENCODING_JSONL}")
        if members.keys() != expected_members:
            raise ValueError(f"unexpected {role} encoding JSONL members: {ENCODING_JSONL}")
        archives[role] = Archive(hashlib.sha256(archive_path.read_bytes()).hexdigest(), members, directives)
    if archives["reviewed"].members != archives["candidate"].members:
        raise ValueError(f"encoding JSONL members are not byte-identical: {ENCODING_JSONL}")
    for role, archive in archives.items():
        if archive.sha256 != ENCODING_JSONL_ARCHIVE_SHA256[role]:
            raise ValueError(f"unexpected {role} encoding JSONL archive digest: {ENCODING_JSONL}")
    archives["native"] = archives["reviewed"]

    # Only the three existing v11 cases. The preceding commands are read-only;
    # no JSONL export, import or rm is needed to prepare these argv or members.
    golden = "export-one.stdout"
    cases = [Case(ENCODING_JSONL, "export-input-one", ["export", "input-one.json"], archives, "json",
                  expected=runner.exact_json(archives["reviewed"].members[golden]), go_stdout_golden=golden)]
    for label, argv in (
        ("reject-input-many", ["export", "input-many.json"]),
        ("reject-json-input-none", ["export", "json:", "input-none.none"]),
    ):
        name = argv[-1].encode()
        tail = b"invalid character '{' after top-level value:\n    ./" + name + b":2:1\n"
        reviewed = (rb'\Ainvalid JSON for file "[^"\r\n]+/conformance-[^/"\r\n]+/work/'
                    + re.escape(name + b'": ' + tail) + rb"\Z")
        native = rb"\Acuestacean: invalid JSON: trailing characters at line 2 column 1\n\Z"
        candidate = rb"\A" + re.escape(b"invalid JSON: " + tail) + rb"\Z"
        contract = runner.Rejection("trailing top-level JSON", reviewed, native)
        cases.append(Case(ENCODING_JSONL, label, argv, archives, contract,
                          candidate_drift=replace(contract, oracle_pattern=candidate)))
    return cases


def guard_filetype_assertion(lines, block, copy_position, after_copy, role, label):
    positions = [i for i in range(len(lines)) if lines[i:i + len(block)] == block]
    if len(positions) != 1 or (positions[0] > copy_position) != after_copy:
        raise ValueError(f"unexpected {role} filetype assertion or copy position: {label}")
    return positions[0]


def guard_filetype_replays(lines, copy_position, role):
    previous = -1
    for operand in FiletypeReplayOperand:
        spec = operand.value
        block = spec.assertion_block()
        position = guard_filetype_assertion(lines, block, copy_position, spec.after_copy, role, operand.case)
        if position <= previous or lines.count(block[0]) != 1:
            raise ValueError(f"unexpected {role} filetype replay order or duplicate command: {operand.case}")
        previous = position


def guard_nested_filetypes(lines, copy_position, role):
    # Exact Linux assertion sequence from the candidate archive (Apache-2.0).
    # Check the cwd transitions without interpreting them or deriving argv.
    relative = b"! exec cue export ./../somepkg\n"
    absolute = b"! exec cue export ${WORK}${/}somepkg\n"
    enter, leave = b"cd nested\n", b"cd ${WORK}\n"
    transitions = [line for line in lines if line.startswith(b"cd ")]
    if role == "reviewed":
        if transitions or relative in lines:
            raise ValueError("reviewed filetypes must not have nested assertions")
        return
    assertion = rb"""stderr 'cannot determine import path for "\./\.\./somepkg" \(dir outside of root\)'""" + b"\n"
    block = [enter, relative, assertion, absolute, assertion, leave, b"\n"]
    start = len(lines) - len(block)
    if (start <= copy_position or lines[start:] != block or transitions != [enter, leave]
            or lines.count(relative) != 1 or lines.count(absolute) != 1):
        raise ValueError("unexpected candidate nested filetype assertions, cwd or copy position")


def prepare_filetypes():
    archives = {}
    for role, root in ROOTS.items():
        archive_path = root / FILETYPES
        preamble, members = runner.archive(archive_path)
        directives = hashlib.sha256(preamble).hexdigest()
        if directives != FILETYPES_DIRECTIVE_SHA256[role]:
            raise ValueError(f"unexpected {role} filetype directives: {FILETYPES}")
        extra = FILETYPES_NESTED_MEMBERS if role == "candidate" else set()
        if members.keys() != FILETYPES_SHARED_MEMBERS | extra:
            raise ValueError(f"unexpected {role} filetype members: {FILETYPES}")

        # Check exact assertion blocks and the literal file copy. Never execute
        # or derive argv from the script. Earlier exports do not change fixtures.
        lines = preamble.splitlines(keepends=True)
        copy = b"cp somefile.cue somefile\n"
        if lines.count(copy) != 1:
            raise ValueError(f"unexpected {role} filetype copy: {FILETYPES}")
        copy_position = lines.index(copy)
        json_assertion = b"invalid JSON for file" if role == "reviewed" else b"invalid JSON"
        for label, argv, after_copy in RELATIVE_FILETYPE_SPECS:
            command = b"exec cue " + " ".join(argv).encode("ascii") + b"\n"
            assertion = b"cmp stdout export.golden\n"
            if argv[1] == "json:":
                command = b"! " + command
                assertion = b"stderr '" + json_assertion + b"'\n"
            guard_filetype_assertion(lines, [command, assertion], copy_position, after_copy, role, label)
        for operand in AbsoluteFiletypeOperand:
            command = b"exec cue export " + operand.script_operand.encode("ascii") + b"\n"
            if role == "reviewed":
                suffix = operand.value.encode("ascii")
                windows = b"somefile" if operand.after_copy else b"somepkg.*"
                block = [b"! " + command,
                         b"[!windows] stderr 'cannot use absolute directory \".*" + suffix + b"\" as package path'\n",
                         b"[windows] stderr 'no encoding specified for file \".*" + windows + b"\"'\n"]
            elif operand.after_copy:
                block = [b"! " + command, rb"stderr '\./somefile is a file and not a package directory'" + b"\n"]
            else:
                block = [command, b"cmp stdout export.golden\n"]
            guard_filetype_assertion(lines, block, copy_position, operand.after_copy, role, operand.value)
        guard_nested_filetypes(lines, copy_position, role)
        guard_filetype_replays(lines, copy_position, role)
        archives[role] = Archive(hashlib.sha256(archive_path.read_bytes()).hexdigest(), members, directives)
    if any(archives["reviewed"].members[name] != archives["candidate"].members[name]
           for name in FILETYPES_SHARED_MEMBERS):
        raise ValueError(f"shared filetype members are not byte-identical: {FILETYPES}")
    for role, archive in archives.items():
        if archive.sha256 != FILETYPES_ARCHIVE_SHA256[role]:
            raise ValueError(f"unexpected {role} filetype archive digest: {FILETYPES}")
    archives["native"] = archives["reviewed"]
    return archives


def filetype_cases(archives=None):
    if archives is None:
        archives = prepare_filetypes()
    golden = FILETYPES_GOLDEN
    expected = runner.exact_json(archives["reviewed"].members[golden])
    cases = []
    for label, argv, after_copy in RELATIVE_FILETYPE_SPECS:
        if argv[1] == "cue:":
            cases.append(Case(FILETYPES, label, argv, archives, "json", expected=expected,
                              go_stdout_golden=golden, after_filetype_copy=after_copy))
            continue
        name = argv[-1].encode("ascii")
        tail = b"invalid character 'a' looking for beginning of value:\n    ./" + name + b":1:1\n"
        reviewed = (rb'\Ainvalid JSON for file "[^"\r\n]+/conformance-[^/"\r\n]+/work/'
                    + re.escape(name + b'": ' + tail) + rb"\Z")
        native = rb"\Acuestacean: invalid JSON: expected value at line 1 column 1\n\Z"
        candidate = rb"\A" + re.escape(b"invalid JSON: " + tail) + rb"\Z"
        contract = runner.Rejection("explicit JSON decoder", reviewed, native)
        cases.append(Case(FILETYPES, label, argv, archives, contract, after_filetype_copy=after_copy,
                          candidate_drift=replace(contract, oracle_pattern=candidate)))
    return cases


def prepare_resolve():
    archives = {}
    common = {"in.cue", "out/eval/stats"}
    for role, extra in (
        ("reviewed", {"out/compile", "out/evalalpha"}),
        ("candidate", {"out/errors.txt"}),
    ):
        path = ROOTS[role] / RESOLVE
        preamble, members = runner.archive(path)
        directives = hashlib.sha256(preamble).hexdigest()
        if directives != RESOLVE_DIRECTIVE_SHA256[role]:
            raise ValueError(f"unexpected {role} resolve directives: {RESOLVE}")
        if members.keys() != common | extra:
            raise ValueError(f"unexpected {role} resolve members: {RESOLVE}")
        if hashlib.sha256(members["in.cue"]).hexdigest() != RESOLVE_IN_CUE_SHA256[role]:
            raise ValueError(f"unexpected {role} resolve in.cue digest: {RESOLVE}")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != RESOLVE_ARCHIVE_SHA256[role]:
            raise ValueError(f"unexpected {role} resolve archive digest: {RESOLVE}")
        archives[role] = Archive(digest, members, directives)
    return ResolveProbe(archives)


def prepare_archive_gaps():
    probes = []
    for path, directives, names in (
        (DOTFILE, b"exec cue export ./.foo\ncmp stdout stdout.golden\n\n", {".foo/x.cue", "stdout.golden"}),
        (ISSUE425, b"exec cue vet list.cue list.json\n\ncmp stdout expect-stdout\n\n",
         {"list.cue", "list.json", "expect-stdout"}),
    ):
        archives = {}
        raw = {}
        for role, root in ROOTS.items():
            fixture = root / path
            preamble, members = runner.archive(fixture)
            if preamble != directives:
                raise ValueError(f"unexpected {role} gap directives: {path}")
            if members.keys() != names:
                raise ValueError(f"unexpected {role} gap members: {path}")
            if path == ISSUE425 and members["expect-stdout"] != b"":
                raise ValueError(f"nonempty {role} vet golden: {path}")
            raw[role] = fixture.read_bytes()  # Same verified immutable tree as runner.archive.
            archives[role] = Archive(hashlib.sha256(raw[role]).hexdigest(), members,
                                     hashlib.sha256(preamble).hexdigest())
        if raw["reviewed"] != raw["candidate"]:
            raise ValueError(f"gap archive is not byte-identical: {path}")
        for role, archive in archives.items():
            if archive.sha256 != GAP_ARCHIVE_SHA256[path]:
                raise ValueError(f"unexpected {role} gap archive digest: {path}")
        archives["native"] = archives["reviewed"]
        probes.append(ArchiveGapProbe(path, archives))

    # No harness module is staged for the explicit-file vet. Also fail closed
    # rather than letting CUE inherit an unrelated module from the temp root.
    temporary = Path(tempfile.gettempdir()).resolve(strict=True)
    if any(os.path.lexists(path / "cue.mod") for path in (temporary, *temporary.parents)):
        raise ValueError("issue425 temporary directory has an ambient cue.mod")
    return probes


def prepare_cases():
    # Preserve the strict whole-archive equality guard for the existing script cases.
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
    cases.extend(json_syntax_cases())
    cases.extend(encoding_jsonl_cases())
    filetypes = prepare_filetypes()
    cases.extend(filetype_cases(filetypes))
    cases.append(prepare_resolve())
    cases.extend(prepare_archive_gaps())
    cases.extend(AbsoluteFiletypeProbe(operand, filetypes) for operand in AbsoluteFiletypeOperand)
    cases.extend(NestedFiletypeProbe(operand, filetypes) for operand in NestedFiletypeOperand)
    cases.extend(FiletypeReplayProbe(operand, filetypes) for operand in FiletypeReplayOperand)
    return cases


def observe(role, case):
    drift = case.candidate_drift if role == "candidate" else None
    contract = drift or case.contract
    try:
        result = runner.invoke(TOOLS[role][0], case.argv, case.staged_members(role))
        verdict = runner.compare(result, case.expected, contract, role)
    except (OSError, ValueError, subprocess.SubprocessError):
        return "error", f"{role} fixture setup or execution failed"
    if verdict[0] != "pass":
        return verdict
    if case.go_stdout_golden is not None and role != "native":
        if result[1] != case.archives["reviewed"].members[case.go_stdout_golden]:
            return "mismatch", f"{role} stdout bytes differ from the original golden"
    if drift:
        return "known-diagnostic-drift", "omitted file wrapper; same JSON error and location"
    if case.bad_token is None or role == "native":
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


def resolve_row(probe):
    argv = ["vet", "-c", "in.cue"]
    # Independent CLI expectations. Do not read a golden from an evaluator
    # dump, interpret @test, or use the reviewed CLI output as the oracle.
    conflict = runner.Rejection(
        "string–integer conflict",
        rb'\Aa: conflicting values "a" and 1 \(mismatched types string and int\):\n'
        rb"    \./in\.cue:1:4\n    \./in\.cue:1:10\n\Z",
        rb"\Acuestacean: conflicting value types\n\Z",
    )
    unsupported = replace(
        conflict,
        category="inline field attribute refusal",
        native_pattern=rb"\Acuestacean: source byte 13: expected LF between file fields\n\Z",
        native_gap="native file parser stops at the inline @test attribute; the conflict was not evaluated",
    )

    def run(tool, source, contract):
        record = {"sourceRole": source}
        try:
            result = runner.invoke(TOOLS[tool][0], argv, probe.archives[source].members)
            outcome, reason = runner.compare(result, None, contract, tool)
        except (OSError, ValueError, subprocess.SubprocessError):
            outcome, reason = "error", f"{tool} fixture setup or execution failed"
        if outcome in ("pass", "unsupported"):
            # Publish only matched, path-stable live diagnostics, never raw
            # unexpected output (e.g. a setup message with a temporary path).
            record.update(exitCode=result[0], stdoutEmpty=not result[1], diagnostic=result[2].decode("ascii"))
        return dict(record, outcome=outcome, reason=reason)

    results = {
        "reviewed": run("reviewed", "reviewed", conflict),
        "native": run("native", "reviewed", conflict),
    }
    if all(record["outcome"] == "pass" for record in results.values()):
        results["candidate"] = run("candidate", "candidate", conflict)
        results["nativeOnCandidate"] = run("native", "candidate", unsupported)
    else:
        for role in ("candidate", "nativeOnCandidate"):
            results[role] = dict(sourceRole="candidate", outcome="not-run", reason="both reviewed controls must pass")
    return dict(
        path=RESOLVE, case="in.cue:vet-concrete", argv=argv, results=results,
        archiveSha256={role: archive.sha256 for role, archive in probe.archives.items()},
        directiveSha256={role: archive.directive_sha256 for role, archive in probe.archives.items()},
        inCueSha256={role: hashlib.sha256(archive.members["in.cue"]).hexdigest()
                     for role, archive in probe.archives.items()},
        evaluatorComparison="not-compared",
    )


def dotfile_results(probe):
    golden = probe.archives["reviewed"].members["stdout.golden"]
    refusal = b"cuestacean: no enclosing cue.mod/module.cue\n"

    def run(role):
        native = role == "native"
        record = dict(sourceRole="reviewed" if native else role)
        try:
            result = invoke_dotfile(role, probe)
        except (OSError, ValueError, subprocess.SubprocessError):
            return dict(record, outcome="error", reason=f"{role} fixture setup or execution failed")
        status, out, err = result
        if status is None:
            return dict(record, outcome="timeout", reason=f"{role} timed out")
        if status < 0 or status > 1:
            return dict(record, outcome="error", reason=f"{role} abnormal exit ({status})")
        if result != ((1, b"", refusal) if native else (0, golden, b"")):
            expected = ("the exact module admission refusal" if native
                        else "exit zero, exact archived golden and empty stderr")
            return dict(record, outcome="mismatch", reason=f"{role} did not match {expected}")
        outcome, reason = (("unsupported", "native package admission requires cue.mod/module.cue, not an empty marker")
                           if native else ("pass", "matched the independent archived golden byte-for-byte"))
        return dict(record, outcome=outcome, reason=reason, exitCode=status, stdoutEmpty=not out,
                    diagnostic=err.decode("ascii"))

    return {role: run(role) for role in ("reviewed", "native", "candidate")}


def dotfile_matched(results):
    return all(results[role]["outcome"] == expected for role, expected in
               (("reviewed", "pass"), ("native", "unsupported"), ("candidate", "pass")))


def archive_gap_row(probe):
    def source_role(role):
        return "reviewed" if role == "native" else role

    row = dict(
        path=probe.path,
        archiveSha256={role: archive.sha256 for role, archive in probe.archives.items()},
        directiveSha256={role: archive.directive_sha256 for role, archive in probe.archives.items()},
        memberSha256={role: {name: hashlib.sha256(data).hexdigest() for name, data in archive.members.items()}
                      for role, archive in probe.archives.items()},
    )
    if probe.path == DOTFILE:
        results = dotfile_results(probe)
        return dict(row, case="export-dot-directory", argv=["export", DotfileOperand.DIRECTORY.value],
                    cwd=".", parentModuleMarker="../cue.mod/",
                    goldenSha256=row["memberSha256"]["reviewed"]["stdout.golden"],
                    coverage="observational" if dotfile_matched(results) else "not-covered", results=results)
    if probe.path != ISSUE425:
        raise ValueError("unknown archive gap probe")

    argv = ["vet", "list.cue", "list.json"]
    # Require the original success assertion (empty stdout) and empty stderr
    # independently for both Go roles. The valid CUE list is outside native's
    # ordinary-fields schema profile; this exact refusal is not parser parity.
    refusal = b"cuestacean: invalid vet schema: source byte 0: ordinary file fields required\n"

    def run(role):
        record = dict(sourceRole=source_role(role))
        try:
            result = runner.invoke(TOOLS[role][0], argv, probe.archives[role].members)
        except (OSError, ValueError, subprocess.SubprocessError):
            return dict(record, outcome="error", reason=f"{role} fixture setup or execution failed")
        status, out, err = result
        if status is None:
            return dict(record, outcome="timeout", reason=f"{role} timed out")
        if status < 0 or status > 1:
            return dict(record, outcome="error", reason=f"{role} abnormal exit ({status})")
        native = role == "native"
        if result != ((1, b"", refusal) if native else (0, b"", b"")):
            expected = "the exact ordinary-fields refusal" if native else "silent vet success"
            return dict(record, outcome="mismatch", reason=f"{role} did not match {expected}")
        outcome, reason = (("unsupported", "top-level list refused at native schema admission; data not vetted")
                           if native else ("pass", "matched exit, stdout and stderr contract"))
        return dict(record, outcome=outcome, reason=reason, exitCode=status, stdoutEmpty=not out,
                    diagnostic=err.decode("ascii"))

    results = {role: run(role) for role in ("reviewed", "native")}
    if results["reviewed"]["outcome"] == "pass" and results["native"]["outcome"] == "unsupported":
        results["candidate"] = run("candidate")
    else:
        results["candidate"] = dict(sourceRole="candidate", outcome="not-run",
                                    reason="reviewed must pass and native must match the explicit unsupported diagnostic")
    return dict(row, case="vet-top-level-list", argv=argv, coverage="observational", results=results)


def invoke_absolute_filetype(role, probe):
    if not isinstance(probe.operand, AbsoluteFiletypeOperand):
        raise ValueError("unknown absolute filetype operand")
    return _invoke_export(role, probe.operand, probe.staged_members(role))


def invoke_nested_filetype(role, probe):
    if role not in ("candidate", "native") or not isinstance(probe.operand, NestedFiletypeOperand):
        raise ValueError("unknown nested filetype role or operand")
    return _invoke_export(role, probe.operand, probe.staged_members())


def invoke_filetype_replay(role, probe):
    if role not in TOOLS or not isinstance(probe.operand, FiletypeReplayOperand):
        raise ValueError("unknown filetype replay role or operand")
    archive_role = "reviewed" if role == "native" else role
    archive = probe.archives[role]
    if (archive.sha256 != FILETYPES_ARCHIVE_SHA256[archive_role]
            or archive.directive_sha256 != FILETYPES_DIRECTIVE_SHA256[archive_role]):
        raise ValueError("unexpected filetype replay archive role")
    return _invoke_export(role, probe.operand, probe.staged_members(role))


def invoke_dotfile(role, probe):
    if role not in TOOLS or probe.path != DOTFILE:
        raise ValueError("unknown dotfile role or archive")
    _, result = _invoke_export(role, DotfileOperand.DIRECTORY, probe.archives[role].members)
    return result


def guard_dotfile_stage(root, cwd, members):
    if cwd != root / "work" or not cwd.is_dir() or cwd.resolve(strict=True) != cwd:
        raise ValueError("dotfile fixture requires the physical WORK cwd")
    marker = root / "cue.mod"
    if (marker.is_symlink() or not marker.is_dir() or any(marker.iterdir())
            or any(os.path.lexists(parent / "cue.mod") for parent in root.parents)):
        raise ValueError("dotfile fixture requires only the empty parent cue.mod marker")
    package = cwd / ".foo"
    if (set(cwd.iterdir()) != {package, cwd / "stdout.golden"}
            or package.is_symlink() or not package.is_dir()
            or set(package.iterdir()) != {package / "x.cue"}):
        raise ValueError("dotfile fixture requires the exact WORK member tree")
    for name, content in members.items():
        member = cwd / name
        if member.is_symlink() or not member.is_file() or member.read_bytes() != content:
            raise ValueError(f"dotfile staged member differs: {name}")


def guard_filetype_replay_members(role, spec, members):
    names = FILETYPES_SHARED_MEMBERS | (FILETYPES_NESTED_MEMBERS if role == "candidate" else set())
    source, target = FILETYPES_COPY
    if spec.after_copy:
        names = names | {target}
    if members.keys() != names or (spec.after_copy and members[target] != members[source]):
        raise ValueError("filetype replay requires exact members and copy state")


def filetype_replay_args(root, work, spec, members):
    marker = root / "cue.mod"
    if (work != root / "work" or not work.is_dir() or work.resolve(strict=True) != work
            or marker.is_symlink() or not marker.is_dir() or any(marker.iterdir())):
        raise ValueError("filetype replay requires the physical WORK cwd and empty parent cue.mod marker")
    for name, content in members.items():
        member = work / name
        if member.resolve(strict=True) != member or not member.is_file() or member.read_bytes() != content:
            raise ValueError(f"filetype replay staged member differs: {name}")
    argv = spec.argv
    operand = argv[-1]
    if operand:  # The empty argument is literal and has no target.
        target = work / operand.removeprefix(WORK_PREFIX).removeprefix("./").rstrip("/")
        if not (target.is_dir() if spec.directory else target.is_file()):
            raise ValueError("filetype replay operand does not name its staged file or directory")
        if operand.startswith(WORK_PREFIX):
            argv[-1] = str(target)
    return argv


def _invoke_export(role, operand, members):
    # Bind only the pilot's enumerated export operands and cwd, never a
    # caller-supplied program, command or path.
    dotfile = operand is DotfileOperand.DIRECTORY
    nested = isinstance(operand, NestedFiletypeOperand)
    replay = isinstance(operand, FiletypeReplayOperand)
    if replay:
        guard_filetype_replay_members(role, operand.value, members)
    elif dotfile:
        if {name: hashlib.sha256(data).hexdigest() for name, data in members.items()} != DOTFILE_MEMBER_SHA256:
            raise ValueError("dotfile fixture requires exact archived members")
    elif not nested and not isinstance(operand, AbsoluteFiletypeOperand):
        raise ValueError("unknown pilot export operand")
    if nested:
        source, target = FILETYPES_COPY
        expected = FILETYPES_SHARED_MEMBERS | FILETYPES_NESTED_MEMBERS | {target}
        if members.keys() != expected or members[target] != members[source]:
            raise ValueError("nested filetype fixture requires exact post-copy members")
    with tempfile.TemporaryDirectory(prefix="conformance-") as temporary:
        root = Path(temporary).resolve(strict=True)
        work, home = root / "work", root / "home"
        work.mkdir()
        home.mkdir()
        (root / "cue.mod").mkdir()  # Both upstream harnesses create this parent marker.
        for name, content in members.items():
            dest = work / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
        if replay:
            cwd, path_receipt = work, str(work)
            argv = filetype_replay_args(root, work, operand.value, members)
        elif dotfile:
            cwd = work
            guard_dotfile_stage(root, cwd, members)
            path_receipt = None
            argument = operand.value
        elif nested:
            cwd = work / "nested"
            if not cwd.is_dir() or cwd.resolve(strict=True) != cwd:
                raise ValueError("nested filetype fixture requires the physical nested cwd")
            path_receipt = str(work / "somepkg")
            argument = operand.value if operand is NestedFiletypeOperand.RELATIVE else path_receipt
        else:
            cwd = work
            target = work / operand.value
            if not (target.is_file() if operand.after_copy else target.is_dir()):
                raise ValueError("absolute operand must name its staged file or directory")
            path_receipt = str(work) + "/" + operand.value  # Path would drop the deliberate trailing slash.
            argument = path_receipt
        env = {"HOME": str(home), "PATH": "", "LANG": "C", "CUE_REGISTRY": "none",
               "TMPDIR": str(root), "XDG_CACHE_HOME": str(home / "cache"),
               "XDG_CONFIG_HOME": str(home / "config")}
        if not replay:
            argv = ["export", argument]
        with tempfile.TemporaryFile(dir=root) as out, tempfile.TemporaryFile(dir=root) as err:
            with subprocess.Popen([TOOLS[role][0], *argv], cwd=cwd, env=env,
                                  stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                  start_new_session=True, preexec_fn=runner.limits) as process:
                try:
                    status = process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    return path_receipt, (None, b"", b"")
            out.seek(0)
            err.seek(0)
            return path_receipt, (status, out.read(runner.LIMIT), err.read(runner.LIMIT))


def absolute_filetype_row(probe):
    operand = probe.operand
    export = not operand.after_copy
    golden = probe.archives["reviewed"].members[FILETYPES_GOLDEN]

    def reviewed_stderr(arg):
        return b'cannot use absolute directory "' + os.fsencode(arg) + b'" as package path\n'

    def run(role):
        record = dict(sourceRole="reviewed" if role == "native" else role)
        try:
            absolute, result = invoke_absolute_filetype(role, probe)
        except (OSError, ValueError, subprocess.SubprocessError):
            return dict(record, outcome="error", reason=f"{role} fixture setup or execution failed")
        status, out, err = result
        if status is None:
            return dict(record, outcome="timeout", reason=f"{role} timed out")
        if status < 0 or status > 1:
            return dict(record, outcome="error", reason=f"{role} abnormal exit ({status})")
        expected_out, expected_err, expected_status = b"", b"", 1
        if role == "native":
            expected_err = b"cuestacean: input must be an explicit .cue/.json file or - for stdin\n"
        elif role == "reviewed":
            expected_err = reviewed_stderr(absolute)
        elif export:
            expected_status, expected_out = 0, golden
        else:
            expected_err = b"./somefile is a file and not a package directory\n"
        if result != (expected_status, expected_out, expected_err):
            return dict(record, outcome="mismatch", reason=f"{role} did not match the exact exit and stream contract")
        outcome, reason = (("unsupported", "native refused the absolute operand at input admission")
                           if role == "native" else ("pass", "matched exit, stdout and stderr contract"))
        # Only substitute the symbolic operand after matching the actual path byte for byte.
        diagnostic = reviewed_stderr(operand.script_operand) if role == "reviewed" else err
        return dict(record, outcome=outcome, reason=reason, exitCode=status, stdoutEmpty=not out,
                    diagnostic=diagnostic.decode("ascii"))

    results = {role: run(role) for role in ("reviewed", "native")}
    if results["reviewed"]["outcome"] == "pass" and results["native"]["outcome"] == "unsupported":
        results["candidate"] = run("candidate")
    else:
        results["candidate"] = dict(sourceRole="candidate", outcome="not-run",
                                    reason="reviewed must pass and native must match the explicit unsupported diagnostic")
    source, target = FILETYPES_COPY
    row = dict(path=FILETYPES, case=operand.name.lower().replace("_", "-"), argv=["export", operand.script_operand],
               coverage="observational", results=results,
               archiveSha256={role: archive.sha256 for role, archive in probe.archives.items()},
               directiveSha256={role: archive.directive_sha256 for role, archive in probe.archives.items()},
               memberSha256={role: {name: hashlib.sha256(data).hexdigest()
                                    for name, data in probe.staged_members(role).items()}
                             for role in probe.archives},
               fixtureCopy={"from": source, "to": target} if operand.after_copy else None)
    if export:
        row["goldenSha256"] = hashlib.sha256(golden).hexdigest()
    return row


def nested_filetype_row(probe, root_export_ok):
    operand = probe.operand
    candidate_stderr = b'cannot determine import path for "./../somepkg" (dir outside of root)\n'
    native_outside = b"cuestacean: target outside module: "
    native_absolute = b"cuestacean: input must be an explicit .cue/.json file or - for stdin\n"

    def run(role):
        record = dict(sourceRole="candidate")
        if not root_export_ok:
            return dict(record, outcome="not-run", reason="candidate root absolute package export must pass")
        try:
            absolute, result = invoke_nested_filetype(role, probe)
        except (OSError, ValueError, subprocess.SubprocessError):
            return dict(record, outcome="error", reason=f"{role} fixture setup or execution failed")
        status, out, err = result
        if status is None:
            return dict(record, outcome="timeout", reason=f"{role} timed out")
        if status < 0 or status > 1:
            return dict(record, outcome="error", reason=f"{role} abnormal exit ({status})")
        if role == "candidate":
            expected = diagnostic = candidate_stderr
        elif operand is NestedFiletypeOperand.RELATIVE:
            expected = native_outside + os.fsencode(absolute) + b"\n"
            diagnostic = native_outside + b"${WORK}${/}somepkg\n"
        else:
            expected = diagnostic = native_absolute
        if (status, out, err) != (1, b"", expected):
            return dict(record, outcome="mismatch", reason=f"{role} did not match the exact exit and stream contract")
        record.update(exitCode=status, stdoutEmpty=True, diagnostic=diagnostic.decode("ascii"))
        if role == "candidate":
            return dict(record, outcome="pass", reason="matched the candidate-only assertion")
        classification = ("outside-module" if operand is NestedFiletypeOperand.RELATIVE else "absolute-operand-unsupported")
        return dict(record, outcome="observed", classification=classification)

    source, target = FILETYPES_COPY
    archive_roles = ("reviewed", "candidate")
    return dict(
        path=FILETYPES, case=f"nested-module-{operand.name.lower()}", argv=["export", operand.value],
        cwd="nested", coverage="candidate-only", setupControl="absolute-package",
        fixtureCopy={"from": source, "to": target},
        archiveSha256={role: probe.archives[role].sha256 for role in archive_roles},
        directiveSha256={role: probe.archives[role].directive_sha256 for role in archive_roles},
        memberSha256={"candidate": {name: hashlib.sha256(data).hexdigest()
                                    for name, data in probe.staged_members().items()}},
        results={"reviewed": dict(sourceRole="reviewed", outcome="not-applicable",
                                  reason="reviewed archive has no nested module assertion"),
                 "candidate": run("candidate"), "native": run("native")},
    )


def filetype_replay_row(probe):
    operand = probe.operand
    spec = operand.value
    golden = probe.archives["reviewed"].members[FILETYPES_GOLDEN]

    def run(role):
        native = role == "native"
        record = dict(sourceRole="reviewed" if native else role)
        try:
            work, result = invoke_filetype_replay(role, probe)
        except (OSError, ValueError, subprocess.SubprocessError):
            return dict(record, outcome="error", reason=f"{role} fixture setup or execution failed")
        status, out, err = result
        if status is None:
            return dict(record, outcome="timeout", reason=f"{role} timed out")
        if status < 0 or status > 1:
            return dict(record, outcome="error", reason=f"{role} abnormal exit ({status})")
        outcome, reason = "pass", "matched exit, stdout and stderr contract"
        diagnostic = b""
        if spec.go_stderr is None:
            outcome, reason = runner.compare(result, FILETYPE_REPLAY_VALUE, "json", role)
            if outcome != "pass":
                return dict(record, outcome=outcome, reason=reason)
            if not native and out != golden:
                return dict(record, outcome="mismatch", reason=f"{role} stdout bytes differ from the original golden")
        else:
            diagnostic = ((spec.native_stderr if native else spec.go_stderr) + "\n").encode("ascii")
            expected = diagnostic.replace(WORK_PREFIX.encode("ascii"), os.fsencode(work) + b"/")
            if result != (1, b"", expected):
                return dict(record, outcome="mismatch", reason=f"{role} did not match the exact exit and stream contract")
            if native and spec.native_gap:
                outcome, reason = "unsupported", spec.native_gap
        # Record the symbolic path only after matching the actual WORK bytes.
        return dict(record, outcome=outcome, reason=reason, exitCode=status, stdoutEmpty=not out,
                    stdoutSha256=hashlib.sha256(out).hexdigest(), diagnostic=diagnostic.decode("ascii"))

    results = {role: run(role) for role in ("reviewed", "native")}
    native_expected = "unsupported" if spec.native_gap else "pass"
    if results["reviewed"]["outcome"] == "pass" and results["native"]["outcome"] == native_expected:
        results["candidate"] = run("candidate")
    else:
        results["candidate"] = dict(sourceRole="candidate", outcome="not-run",
                                    reason=f"reviewed must pass and native must match {native_expected}")
    source, target = FILETYPES_COPY
    row = dict(path=FILETYPES, case=operand.case, argv=spec.argv, cwd="work", parentModuleMarker="cue.mod",
               fixtureCopy={"from": source, "to": target} if spec.after_copy else None,
               archiveSha256={role: archive.sha256 for role, archive in probe.archives.items()},
               directiveSha256={role: archive.directive_sha256 for role, archive in probe.archives.items()},
               memberSha256={role: {name: hashlib.sha256(data).hexdigest()
                                    for name, data in probe.staged_members(role).items()}
                             for role in probe.archives},
               results=results)
    if spec.go_stderr is None:
        row["goldenSha256"] = hashlib.sha256(golden).hexdigest()
    if spec.native_gap:
        row["coverage"] = "observational"
    return row


def report():
    inputs = verify_inputs()
    rows = []
    root_export_ok = False
    for case in prepare_cases():
        if isinstance(case, FiletypeReplayProbe):
            rows.append(filetype_replay_row(case))
            continue
        if isinstance(case, AbsoluteFiletypeProbe):
            row = absolute_filetype_row(case)
            rows.append(row)
            if case.operand is AbsoluteFiletypeOperand.ABSOLUTE_PACKAGE:
                root_export_ok = row["results"]["candidate"]["outcome"] == "pass"
            continue
        if isinstance(case, NestedFiletypeProbe):
            rows.append(nested_filetype_row(case, root_export_ok))
            continue
        if isinstance(case, ResolveProbe):
            rows.append(resolve_row(case))
            continue
        if isinstance(case, ArchiveGapProbe):
            rows.append(archive_gap_row(case))
            continue
        reviewed = observe("reviewed", case)
        native = observe("native", case)
        native_expected = ("unsupported" if isinstance(case.contract, runner.Rejection) and case.contract.native_gap
                           else "pass")
        if reviewed[0] == "pass" and native[0] == native_expected:
            candidate = observe("candidate", case)
        else:
            candidate = ("not-run", "reviewed and native controls must both pass" if native_expected == "pass"
                         else "reviewed must pass and native must match the explicit unsupported diagnostic")
        results = {role: dict(outcome=outcome, reason=reason)
                   for role, (outcome, reason) in (("reviewed", reviewed), ("native", native), ("candidate", candidate))}
        row = dict(path=case.path, case=case.name, argv=case.argv, results=results,
                   archiveSha256={role: archive.sha256 for role, archive in case.archives.items()})
        if case.in_cue_sha256 is not None:
            row["inCueSha256"] = case.in_cue_sha256
        members = case.staged_members("reviewed")
        if case.path in (JSON_SYNTAX, ENCODING_JSONL, FILETYPES):
            row["directiveSha256"] = {role: archive.directive_sha256 for role, archive in case.archives.items()}
            row["operandSha256"] = hashlib.sha256(members[case.argv[-1]]).hexdigest()
        if case.path == FILETYPES:
            source, target = FILETYPES_COPY
            row["fixtureCopy"] = {"from": source, "to": target} if case.after_filetype_copy else None
        if case.go_stdout_golden is not None:
            row["goldenSha256"] = hashlib.sha256(members[case.go_stdout_golden]).hexdigest()
        rows.append(row)
    return dict(formatVersion=11, adapterVersion=runner.ADAPTER_VERSION, inputs=inputs, cases=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        current = report()
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"pilot preflight failed: {error}\n")
    print(json.dumps(current, indent=2, sort_keys=True))
    # Unmet live contracts fail here, including when a control blocks the candidate.
    for row in current["cases"]:
        results = row["results"]
        if row["path"] == DOTFILE:
            if not dotfile_matched(results):
                return 1
            continue
        if row.get("coverage") == "candidate-only":
            if results["candidate"]["outcome"] != "pass" or results["native"]["outcome"] != "observed":
                return 1
            continue
        if results["candidate"]["outcome"] not in ("pass", "known-diagnostic-drift"):
            return 1
        if "nativeOnCandidate" in results and results["nativeOnCandidate"]["outcome"] != "unsupported":
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
