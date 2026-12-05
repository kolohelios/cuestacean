#!/usr/bin/env python3
"""Run explicitly adapted cases from the verified upstream source inventory."""

import argparse
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
import importlib.util
import json
import os
from pathlib import Path
import re
import resource
import signal
import subprocess
import tempfile


CLI = "cmd/cue/cmd/testdata/script/"
LANG = "cue/testdata/export/"
# Authored against the quoted source, not evaluator debug dumps.
LITERAL_EXPORTS = {LANG + "000.txtar": "hello", LANG + "003.txtar": "hello\nworld"}
LIMIT = 1 << 20
ADAPTER_VERSION = 11
WORK_FILE_OPERANDS = {"${WORK}${/}somefile.cue": "somefile.cue", "${WORK}${/}somefile": "somefile"}
UNADAPTED = {"file": "harness-incompatible"}


def load_inventory(path):
    spec = importlib.util.spec_from_file_location("inventory", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def archive(path):
    data = path.read_bytes()
    if len(data) > LIMIT:
        raise ValueError("archive exceeds adapter limit")
    parts = re.split(rb"(?m)^-- ([^\r\n]+) --\r?\n", data)
    members = {}
    for raw, content in zip(parts[1::2], parts[2::2], strict=True):
        name = raw.decode("utf-8")
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*", name):
            raise ValueError("invalid archive member name")
        if name in members or any(part in (".", "..") for part in name.split("/")):
            raise ValueError("duplicate or escaping archive member")
        members[name] = content
    return parts[0], members


def object_pairs(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("duplicate JSON key")
    return out


def bad_constant(_):
    raise ValueError("nonfinite JSON number")


def typed(value):
    if isinstance(value, dict):
        return {key: typed(item) for key, item in value.items()}
    if isinstance(value, list):
        return [typed(item) for item in value]
    return (type(value), value)


def exact_json(data):
    return typed(json.loads(data.decode("utf-8"), parse_int=Decimal, parse_float=Decimal,
                            parse_constant=bad_constant, object_pairs_hook=object_pairs))


def limits():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (LIMIT, LIMIT))


def invoke(binary, operands, files, timeout=5):
    with tempfile.TemporaryDirectory(prefix="conformance-") as temporary:
        root = Path(temporary)
        work = root / "work"
        work.mkdir()
        home = root / "home"
        home.mkdir()
        for name, content in files.items():
            dest = work / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
        argv = []
        for operand in operands:
            if operand in WORK_FILE_OPERANDS:
                member = WORK_FILE_OPERANDS[operand]
                if member not in files:
                    raise ValueError("absolute operand must name a staged file")
                operand = str(work / member)
            argv.append(operand)
        env = {"HOME": str(home), "PATH": "", "LANG": "C", "CUE_REGISTRY": "none",
               "TMPDIR": str(root), "XDG_CACHE_HOME": str(home / "cache"),
               "XDG_CONFIG_HOME": str(home / "config")}
        with tempfile.TemporaryFile(dir=root) as out, tempfile.TemporaryFile(dir=root) as err:
            with subprocess.Popen([binary, *argv], cwd=work, env=env,
                                  stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                  start_new_session=True, preexec_fn=limits) as process:
                try:
                    status = process.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    return None, b"", b""
            out.seek(0)
            err.seek(0)
            return status, out.read(LIMIT), err.read(LIMIT)


@dataclass(frozen=True)
class Rejection:
    category: str
    oracle_pattern: bytes
    native_pattern: bytes
    native_gap: str | None = None


def compare(result, expected, contract, role):
    status, out, err = result
    if status is None:
        return "timeout", f"{role} timed out"
    if status < 0 or status > 1:
        return "error", f"{role} abnormal exit ({status})"
    if contract in ("empty-file-name", "unknown-filetype", "invalid-json-file",
                    "trailing-json", "vet-trailing-json", "type-conflict", "file-as-package"):
        patterns = {
            "empty-file-name": (rb"\Aempty file name\n\Z", rb"\Acuestacean: empty file name\n\Z"),
            "unknown-filetype": (rb"\Aunknown filetype date\n\Z",
                                 rb"\Acuestacean: unsupported input filetype: cue\+date\n\Z"),
            "invalid-json-file": (
                rb"invalid JSON for file .*invalid character 'a' looking for beginning of value",
                rb"\Acuestacean: invalid JSON: expected value at line 1 column 1\n\Z",
            ),
            "trailing-json": (
                rb"invalid JSON .* after top-level value",
                rb"\Acuestacean: invalid JSON: trailing characters at line 2 column 1\n\Z",
            ),
            "vet-trailing-json": (
                rb"invalid JSON.*after top-level value",
                rb"\Acuestacean: invalid JSON: trailing characters at line 4 column 1\n\Z",
            ),
            "file-as-package": (
                rb"\A\./somefile is a file and not a package directory\n\Z",
                rb"\Acuestacean: expected a directory and relative target: [^\n]+/work/somefile\n\Z",
            ),
            "type-conflict": (
                rb'\Aa: conflicting values "a" and 1 \(mismatched types string and int\):\n',
                rb"\Acuestacean: conflicting value types\n\Z",
            ),
        }
        contract = Rejection(contract, *patterns[contract])
    if isinstance(contract, Rejection):
        diagnostic = contract.native_pattern if role == "native" else contract.oracle_pattern
        if status != 1 or out or not re.search(diagnostic, err):
            return "mismatch", f"{role} did not reject with the expected {contract.category} diagnostic"
        if role == "native" and contract.native_gap:
            return "unsupported", contract.native_gap
    elif contract == "silent":
        if status or out or err:
            return "mismatch", f"{role} did not vet successfully and silently"
    elif contract == "json":
        if status or err:
            return "mismatch", f"{role} did not export successfully with empty stderr"
        try:
            if exact_json(out) != expected:
                return "mismatch", f"{role} JSON differs from independent expectation"
        except (ValueError, ArithmeticError, RecursionError):
            return "mismatch", f"{role} output is not strict JSON"
    else:
        raise ValueError("unknown result contract")
    return "pass", "matched exit, stdout and stderr contract"


def execute(native, oracle, operands, files, expected=None, contract="json", timeout=5):
    try:
        result = compare(invoke(oracle, operands, files, timeout), expected, contract, "oracle")
        if result[0] != "pass":
            return ("error", result[1]) if result[0] == "mismatch" else result
        return compare(invoke(native, operands, files, timeout), expected, contract, "native")
    except (OSError, ValueError, subprocess.SubprocessError):
        return "error", "fixture setup or execution failed"


def missing_package_case(path):
    # Go CUE v0.16.1 (Apache-2.0): one read-only package export assertion.
    script, members = archive(path)
    if script != b"! exec cue export ./issue174\ncmp stderr expect-stderr\n\n":
        raise ValueError("unexpected missing-package assertion")
    golden = members["expect-stderr"]
    if not golden or not {"cue.mod/module.cue", "issue174/issue174.cue"} <= members.keys():
        raise ValueError("missing expected diagnostic or package context")
    contract = Rejection(
        "missing package declaration",
        rb"\A" + re.escape(golden) + rb"\Z",
        rb"\Acuestacean: [^\r\n]+/work/issue174/issue174\.cue: "
        rb"package declaration at byte 0: expected package declaration\n\Z",
    )
    return ["export", "./issue174"], members, contract


def vet_trailing_case(path, label):
    operand = f"data-trailing-{label}.json"
    script, members = archive(path)
    directive = (f"! exec cue vet schema.cue {operand}\n"
                 "stderr 'invalid JSON.*after top-level value'\n").encode()
    if (b"\n" + script).count(b"\n" + directive) != 1:
        raise ValueError("expected script assertion not found")
    if "schema.cue" not in members or operand not in members:
        raise ValueError("missing staged operand")
    # The preceding blocks are read-only; stage the intact archive.
    return ["vet", "schema.cue", operand], members, "vet-trailing-json"


def cases(path, full_path, native, oracle):
    if path == CLI + "encoding_jsonl.txtar":
        specs = [
            ("export-input-one", b"exec cue export input-one.json\ncmp stdout export-one.stdout\n",
             ["input-one.json"], "export-one.stdout"),
            ("reject-input-many", b"! exec cue export input-many.json\nstderr 'invalid JSON .* after top-level value'\n",
             ["input-many.json"], None),
            ("reject-json-input-none", b"! exec cue export json: input-none.none\nstderr 'invalid JSON .* after top-level value'\n",
             ["json:", "input-none.none"], None),
        ]
        for case, directive, operand, golden in specs:
            try:
                script, members = archive(full_path)
                if len(re.findall(rb"(?=" + re.escape(b"\n" + directive) + rb")", b"\n" + script)) != 1:
                    raise ValueError("expected script assertion not found")
                expected = exact_json(members[golden]) if golden else None
                # Earlier blocks only read archive members; later import/rm blocks
                # have not run. Keep the full archive and the original argv.
                if operand[-1] not in members:
                    raise ValueError("missing staged operand")
                result = execute(native, oracle, ["export", *operand],
                                 members, expected, "json" if golden else "trailing-json")
            except (OSError, KeyError, ValueError, ArithmeticError, RecursionError):
                result = "error", "upstream fixture or golden could not be loaded"
            yield case, "upstream-assertion+live-oracle", result
        yield "remaining-script", None, ("harness-incompatible", "remaining script blocks are not adapted")
    elif path == CLI + "cmd_filetypes.txtar":
        for label, operands, copied in (
            ("file", ["somefile.cue"], False),
            ("dot-file", ["./somefile.cue"], False),
            ("package", ["./somepkg"], False),
            ("package-slash", ["./somepkg/"], False),
            ("cue-file", ["cue:", "somefile.cue"], False),
            ("cue-extensionless", ["cue:", "somefile"], True),
            ("cue-dot-extensionless", ["cue:", "./somefile"], True),
            ("absolute-file", ["${WORK}${/}somefile.cue"], False),
            ("cue-absolute-extensionless", ["cue:", "${WORK}${/}somefile"], True),
            ("empty-file-name", [""], False),
            ("unknown-filetype", ["cue+date:", "somefile.cue"], False),
            ("json-file", ["json:", "somefile.cue"], False),
            ("json-extensionless", ["json:", "somefile"], True),
        ):
            error_contract, diagnostic = {
                "json-file": ("invalid-json-file", "invalid JSON for file"),
                "json-extensionless": ("invalid-json-file", "invalid JSON for file"),
                "empty-file-name": ("empty-file-name", "empty file name"),
                "unknown-filetype": ("unknown-filetype", "unknown filetype date"),
            }.get(label, (None, None))
            try:
                script, members = archive(full_path)
                command = " ".join(operand or "''" for operand in operands)
                directive = (f"! exec cue export {command}\nstderr '{diagnostic}'\n" if error_contract
                             else f"exec cue export {command}\ncmp stdout export.golden\n").encode()
                blocks = (b"\n" + script).split(b"\n" + directive)
                if len(blocks) != 2:
                    raise ValueError("expected script assertion not found")
                # Only this upstream copy changes fixture state before these blocks.
                copy = b"cp somefile.cue somefile"
                if (blocks[0].splitlines().count(copy) != int(copied)
                        or "somefile" in members):
                    raise ValueError("unexpected filetype fixture setup")
                if copied:
                    members["somefile"] = members["somefile.cue"]
                if error_contract and len(operands) > 1 and operands[-1] not in members:
                    raise ValueError("missing staged operand")
                expected = None if error_contract else exact_json(members["export.golden"])
                result = execute(native, oracle, ["export", *operands], members, expected,
                                 error_contract or "json")
            except (OSError, KeyError, ValueError, ArithmeticError, RecursionError):
                result = "error", "upstream filetype fixture or golden could not be loaded"
            yield f"{'reject' if error_contract else 'export'}-{label}", "upstream-assertion+live-oracle", result
        yield from filetype_package_cases(full_path, native, oracle)
    elif path == CLI + "issue174.txtar":
        try:
            args, members, contract = missing_package_case(full_path)
            result = execute(native, oracle, args, members, contract=contract)
        except (OSError, KeyError, ValueError):
            result = "error", "upstream missing-package fixture could not be loaded"
        yield "reject-missing-package-declaration", "upstream-assertion+live-oracle", result
    elif path == CLI + "json_syntax_error.txtar":
        yield from json_syntax_cases(full_path, native, oracle)
    elif path == CLI + "vet_trailing.txtar":
        for label in ("garbage", "mismatch"):
            try:
                args, members, contract = vet_trailing_case(full_path, label)
                result = execute(native, oracle, args, members, contract=contract)
            except (OSError, KeyError, ValueError):
                result = "error", "upstream vet fixture could not be loaded"
            yield f"vet-trailing-{label}", "upstream-assertion+live-oracle", result
        yield "remaining-script", None, ("harness-incompatible", "remaining script blocks are not adapted")
    elif path in LITERAL_EXPORTS:
        try:
            preamble, members = archive(full_path)
            if preamble.strip() or {name for name in members if name.endswith(".cue")} != {"in.cue"}:
                raise ValueError("unexpected evaluator setup")
            expected = typed(LITERAL_EXPORTS[path])
            result = execute(native, oracle, ["export", "in.cue"], {"in.cue": members["in.cue"]}, expected)
        except (OSError, KeyError, ValueError):
            result = "error", "upstream evaluator source could not be loaded"
        yield "in.cue:export", "literal-expectation+live-oracle", result
        yield "in.cue:vet-concrete", "literal-expectation+live-oracle", concrete_vet(full_path, native, oracle, False)
    elif path == "cue/testdata/resolve/023_correct_error_messages.txtar":
        yield "in.cue:vet-concrete", "type-conflict-expectation+live-oracle", concrete_vet(full_path, native, oracle, True)
    elif path == CLI + "dotfile.txtar":
        yield "archive", None, ("unsupported", "directory export requires an enclosing cue.mod in Cuestacean")
    elif path == CLI + "issue425.txtar":
        yield "archive", None, ("unsupported", "top-level list schema and data are out of profile")
    else:
        yield "file", None, ("harness-incompatible", "no adapter for this inventory file")


def json_syntax_cases(path, native, oracle):
    # Read-only assertion pairs from Go CUE v0.16.1 (Apache-2.0). The x1 script
    # uses a loose regex; the live oracle must locate the error in x1.json.
    specs = (
        ("missing-object-comma", "x1.json", "x1*.json:4:3", "4:3",
         b"invalid character '\"' after object key:value pair",
         b"invalid JSON: expected `,` or `}` at line 4 column 3"),
        ("trailing-colon", "x2.json", "x2.json:1:6", "1:6",
         b"invalid character ':' after top-level value",
         b"invalid JSON: trailing characters at line 1 column 6"),
        ("bare-key", "x3.json", "x3.json:1:1", "1:1",
         b"invalid character 'b' looking for beginning of value",
         b"invalid JSON: expected value at line 1 column 1"),
        ("empty-input", "x4.json", "x4.json:1:1", "1:1",
         b"unexpected end of JSON input",
         b"invalid JSON: EOF while parsing a value at line 1 column 0"),
        ("malformed-jsonl", "x5.jsonl", "x5.jsonl:8:12", "8:12",
         b"invalid character ']' looking for beginning of value",
         b"input must be an explicit .cue/.json file or - for stdin"),
    )
    try:
        script, members = archive(path)
        directives = [line for line in script.splitlines() if line.strip() and not line.lstrip().startswith(b"#")]
        expected = [line.encode() for _, operand, assertion, _, _, _ in specs
                    for line in (f"! exec cue export {operand}", f"stderr '{assertion}'")]
        if directives != expected or any(spec[1] not in members for spec in specs):
            raise ValueError("unexpected JSON syntax fixture commands or members")
    except (OSError, ValueError):
        for label, *_ in specs:
            yield f"reject-{label}", None, ("error", "upstream JSON syntax fixture could not be loaded")
        return

    for label, operand, _, location, oracle_message, native_message in specs:
        name = operand.encode()
        # Ignore only the per-invocation work directory prefix. Keep the
        # filename, error category and source location; require empty stdout.
        oracle_suffix = name + b'": ' + oracle_message + b":\n    ./" + name + b":" + location.encode() + b"\n"
        gap = "native export does not infer JSON Lines from a .jsonl operand" if operand == "x5.jsonl" else None
        contract = Rejection(
            label,
            rb'\Ainvalid JSON for file "[^"\r\n]*/work/' + re.escape(oracle_suffix) + rb"\Z",
            rb"\A" + re.escape(b"cuestacean: " + native_message + b"\n") + rb"\Z",
            gap,
        )
        # These are constant argv lists, not commands parsed from the archive.
        yield f"reject-{label}", "upstream-assertion+live-oracle", execute(
            native, oracle, ["export", operand], members, contract=contract,
        )


def filetype_package_cases(path, native, oracle):
    # The upstream script tests both POSIX and Windows diagnostics for the
    # absolute operands. Neither branch is a native conformance claim.
    absolute = "absolute package rejection diagnostics are not implemented"
    for label, operand, copied, reason in (
        ("absolute-package", "${WORK}${/}somepkg", False, absolute),
        ("absolute-package-slash", "${WORK}${/}somepkg${/}", False, absolute),
        ("bare-extensionless", "somefile", True, "standard-library package lookup is not supported"),
        ("relative-file-as-package", "./somefile", True, None),
        ("absolute-extensionless", "${WORK}${/}somefile", True, absolute),
    ):
        try:
            script, members = archive(path)
            command = f"! exec cue export {operand}".encode()
            if reason is None:
                command += b"\nstderr '\\./somefile is a file and not a package directory'"
            blocks = (b"\n" + script).split(b"\n" + command + b"\n")
            if len(blocks) != 2 or blocks[0].splitlines().count(b"cp somefile.cue somefile") != int(copied):
                raise ValueError("unexpected package assertion or copy")
            if "somefile" in members or "cue.mod/module.cue" not in members:
                raise ValueError("unexpected package fixture layout")
            if copied:
                members["somefile"] = members["somefile.cue"]
            elif "somepkg/somefile.cue" not in members:
                raise ValueError("missing package fixture")
            result = (("unsupported", reason) if reason else
                      execute(native, oracle, ["export", operand], members, contract="file-as-package"))
        except (OSError, KeyError, ValueError):
            result = "error", "upstream package operand fixture could not be loaded"
        yield f"reject-{label}", None if reason else "upstream-assertion+live-oracle", result


def concrete_vet(path, native, oracle, conflict):
    try:
        preamble, members = archive(path)
        expected_preamble = b"#name: correct error messages\n#evalPartial\n" if conflict else b""
        if preamble.strip() != expected_preamble.strip() or {
            name for name in members if name.endswith(".cue")
        } != {"in.cue"}:
            raise ValueError("unexpected evaluator setup")
        return execute(native, oracle, ["vet", "-c", "in.cue"], {"in.cue": members["in.cue"]},
                       contract="type-conflict" if conflict else "silent")
    except (OSError, KeyError, ValueError):
        return "error", "upstream evaluator source could not be loaded"


def baseline_diff(path, rows, expected):
    observed = {case: outcome for case, _, (outcome, _) in rows}
    if len(observed) != len(rows):
        yield f"{path}: duplicate case result"
    for case in sorted(observed.keys() | expected.keys()):
        before = expected.get(case, "missing")
        after = observed.get(case, "missing")
        if before != after:
            yield f"{path}::{case}: expected {before}, observed {after}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("inventory_script", type=Path)
    parser.add_argument("native", type=Path)
    parser.add_argument("oracle", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--baseline", type=Path, required=True)
    args = parser.parse_args()
    inv = load_inventory(args.inventory_script)
    groups = inv.grouped_files(args.source)
    if inv.inventory(args.source, groups) != json.loads(args.manifest.read_text(encoding="utf-8")):
        parser.error("upstream corpus does not match the committed inventory")
    baseline = json.loads(args.baseline.read_text(encoding="utf-8"), object_pairs_hook=object_pairs)
    if baseline["revision"] != inv.PIN["revision"] or baseline["adapterVersion"] != ADAPTER_VERSION:
        parser.error("baseline revision or adapter version differs")
    overrides = baseline["cases"]
    if any(not cases or any(outcome not in {"pass", "unsupported", "harness-incompatible"}
                            for outcome in cases.values()) for cases in overrides.values()):
        parser.error("baseline contains an empty case map or a non-baselinable outcome")
    args.output.mkdir()
    counts = Counter()
    differences = []
    visited = set()
    with (args.output / "results.jsonl").open("w", encoding="utf-8") as output:
        for family, files in sorted(groups.items()):
            for path, full_path in files:
                key = path.as_posix()
                visited.add(key)
                rows = list(cases(key, full_path, args.native.resolve(), args.oracle.resolve()))
                differences.extend(baseline_diff(key, rows, overrides.get(key, UNADAPTED)))
                for case, evidence, (outcome, reason) in rows:
                    counts[outcome] += 1
                    record = dict(formatVersion=1, revision=inv.PIN["revision"], adapterVersion=ADAPTER_VERSION,
                                  family=family, path=path.as_posix(), case=case, evidence=evidence,
                                  outcome=outcome, reason=reason)
                    print(json.dumps(record, sort_keys=True), file=output)
    summary = json.dumps(dict(sorted(counts.items())), sort_keys=True)
    (args.output / "summary.json").write_text(summary + "\n", encoding="utf-8")
    print(summary)
    for key in sorted(overrides.keys() - visited):
        differences.append(f"{key}: baseline path missing from inventory")
    for difference in differences:
        print(f"conformance baseline: {difference}")
    return int(bool(differences) or any(counts[key] for key in ("error", "timeout", "mismatch")))


if __name__ == "__main__":
    raise SystemExit(main())
