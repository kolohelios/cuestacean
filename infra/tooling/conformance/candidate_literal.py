#!/usr/bin/env python3
"""Opt-in #537 literal CLI proof on the already-realized #532 Linux inputs."""

import argparse
from dataclasses import dataclass
import hashlib
import importlib.util
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("sandbox_pilot", HERE / "sandbox_pilot.py")
sandbox = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sandbox)
pilot, ledger = sandbox.pilot, sandbox.ledger

BASE = "0e3a25df660f4aaeaf6e812918acbef183a8f747"
RECEIPT_DIR = Path("/nix/store/d8yqipwz5cx8n02sbjiw0p51xd699s6s-cue-v018-sandbox-pilot")
RECEIPTS = {
    "candidate-inventory.json": "7ffafe0a0a31711ed819dc5f2d9537e375f9ad7afcda1704ca74324b00fcedf6",
    "pilot-v11.json": "d4fd78df7587d0d3ec6ebba5a154f1b2cafebe8e82fa460c00a037da04db1c6d",
    "reconciliation-v10.json": "70b83a928cf712b0d7810154c4489e4b45b83e3ade18172ff27a9d89dcc19bf9",
    "reconciliation-v11.json": "48df1c47c53a28346bf7e3a1364cfe54dfddb04d91570e9bfd7694de23b1967f",
}
DERIVATIONS = {  # Historical identities from #532; not evaluated or realized here.
    "reviewed": "cxgwbvkhgrz3jzy702jhqwm2ysxidi5b-cue-0.16.1.drv",
    "candidate": "7kcdn1rza8zrapmbq6n07yijcg37fja1-cue-v018-candidate-0.18.0.drv",
    "native": "xzz1amz1d47fs43w48fgw5m1bswxqv3j-cuestacean.drv",
}
EXPORT_000 = "cue/testdata/export/000.txtar"
EXPORT_003 = "cue/testdata/export/003.txtar"
RESOLVE = "cue/testdata/resolve/023_correct_error_messages.txtar"
EXPORT = "in.cue:export"
VET = "in.cue:vet-concrete"
ROLES = (  # Observation ID, executable role, original member-tree role, in control order.
    ("reviewed", "reviewed", "reviewed"),
    ("nativeOnReviewed", "native", "reviewed"),
    ("candidate", "candidate", "candidate"),
    ("nativeOnCandidate", "native", "candidate"),
)

# Authored from the #537 contracts, not from Go stdout, evaluator dumps, or
# copied pilot outcomes. Rejections are entire stderr streams, including LF.
GO_CONFLICT = (b'a: conflicting values "a" and 1 (mismatched types string and int):\n'
               b"    ./in.cue:1:4\n    ./in.cue:1:10\n")
NATIVE_CONFLICT = b"cuestacean: conflicting value types\n"
NATIVE_REFUSAL = b"cuestacean: source byte 13: expected LF between file fields\n"


@dataclass(frozen=True)
class Case:
    path: str
    name: str
    argv: tuple[str, ...]
    value: str | None = None
    stdout: bytes = b""

    @property
    def held(self):
        return self.path == RESOLVE


CASES = (
    Case(EXPORT_000, EXPORT, ("export", "in.cue"), "hello", b'"hello"\n'),
    Case(EXPORT_000, VET, ("vet", "-c", "in.cue")),
    Case(EXPORT_003, EXPORT, ("export", "in.cue"), "hello\nworld", b'"hello\\nworld"\n'),
    Case(EXPORT_003, VET, ("vet", "-c", "in.cue")),
    Case(RESOLVE, VET, ("vet", "-c", "in.cue")),
)


def read_history():
    data = {}
    for name, digest in RECEIPTS.items():
        data[name] = (RECEIPT_DIR / name).read_bytes()
        sandbox.verify_digest(name, data[name], digest)
    sandbox.verify_digest("required baseline", (HERE / "baseline.json").read_bytes(), ledger.BASELINE_SHA256)
    return ledger.load(data["pilot-v11.json"]), ledger.load(data["reconciliation-v11.json"])


def verify_inputs(inputs, scratch):
    ledger.require_keys("input roles", inputs, DERIVATIONS)
    paths = (str(pilot.NIX), *(inputs[role]["sourceRoot"] for role in ("reviewed", "candidate")),
             *(inputs[role]["executable"] for role in ("native", "reviewed", "candidate")))
    sandbox.verify_paths(sys.executable, paths)
    for role, root in pilot.ROOTS.items():
        if root.resolve(strict=True) != root or not root.is_dir():
            raise ValueError(f"{role} source is not the fixed physical tree")
    for role, (path, expected) in pilot.TOOLS.items():
        binary = Path(path)
        if (binary.resolve(strict=True) != binary or not binary.is_file()
                or not os.access(binary, os.X_OK)):
            raise ValueError(f"{role} executable is not the fixed physical file")
        with binary.open("rb") as file:
            actual = hashlib.file_digest(file, "sha256").hexdigest()
        if actual != expected or actual != inputs[role]["executableSha256"]:
            raise ValueError(f"{role} executable digest mismatch")
    # Rechecks both source NARs and the reviewed manifest via offline local
    # hashing and compares the full inventory receipt. No fixture is run here.
    data = sandbox.run_report("candidate_inventory.py", scratch / "inventory", paths[:3],
                              phase="inventory setup", timeout=180)
    sandbox.verify_digest("recomputed inventory", data, RECEIPTS["candidate-inventory.json"])


def prepare_archives():
    # The pilot guards both raw preambles, exact member sets and archive bytes;
    # the literal guard also requires byte-identical in.cue across source roles.
    # Use only those guards, not the pilot's argv, expected values or native
    # staging choice. All original files, including context dumps, are staged.
    archives = {path: pilot.export_cases(path)[0].archives for path in (EXPORT_000, EXPORT_003)}
    archives[RESOLVE] = pilot.prepare_resolve().archives
    return {path: {role: roles[role] for role in ("reviewed", "candidate")} for path, roles in archives.items()}


def bind_history(fixed_pilot, fixed_ledger, archives):
    if ((fixed_pilot["adapterVersion"], fixed_pilot["formatVersion"]) != (11, 11)
            or fixed_ledger["pilot"] != {"inputs": fixed_pilot["inputs"], "formatVersion": 11,
                                        "sha256": RECEIPTS["pilot-v11.json"]}):
        raise ValueError("ledger does not identify the fixed v11 pilot")
    paths = set(archives)
    planned = {(case.path, case.name) for case in CASES}
    if len(planned) != len(CASES):
        raise ValueError("duplicate literal case descriptor")
    previous = ledger.index_pilot(row for row in fixed_pilot["cases"] if row["path"] in paths)
    mapped = ledger.index_pilot(dict(row, case=row["requiredCase"])
                                for row in fixed_ledger["rows"] if row["path"] in paths)
    ledger.require_keys("literal pilot rows", previous, planned)
    ledger.require_keys("literal ledger rows", mapped, planned)
    result = {}
    for case in CASES:
        key = case.path, case.name
        old, row = previous[key], mapped[key]
        archive_digests = {role: archive.sha256 for role, archive in archives[case.path].items()}
        if not case.held:
            archive_digests["native"] = archive_digests["reviewed"]
        source_roles = {"reviewed": "reviewed", "native": "reviewed", "candidate": "candidate"}
        outcomes = dict.fromkeys(source_roles, "pass")
        if case.held:
            source_roles["nativeOnCandidate"] = "candidate"
            outcomes["nativeOnCandidate"] = "unsupported"
        evidence = ledger.pilot_evidence(old)
        if (old["archiveSha256"] != archive_digests or old["argv"] != list(case.argv)
                or evidence["pilotOutcomes"] != outcomes
                or any(item.get("sourceRole", source_roles[role]) != source_roles[role]
                       for role, item in old["results"].items())
                or any(row[label] != value for label, value in evidence.items())
                or (row["relation"], row["requiredOutcome"]) != ("copied", "pass")
                or (row["assertion"], row["finding"]) != (
                    ("replaced-by-inline-test", "different-stage") if case.held else
                    ("literal-cli-adaptation", "matched-cli-contract"))):
            raise ValueError(f"{key!r}: fixed pilot/archive/ledger binding drift")
        result[key] = {"requiredOutcome": row["requiredOutcome"], "ledgerFinding": row["finding"],
                       "pilotSourceRoles": source_roles, "pilotOutcomes": outcomes}
    return result


def verify_temp_parent():
    temporary = Path(tempfile.gettempdir())
    if not temporary.is_dir() or temporary.resolve(strict=True) != temporary:
        raise ValueError("a physical temporary parent is required")
    if any(os.path.lexists(path / "cue.mod") for path in (temporary, *temporary.parents)):
        raise ValueError("temporary parent has an ambient cue.mod")
    return temporary


def check(case, tool, source, result):
    status, out, err = result
    if status is None:
        raise ValueError("timeout")
    if status not in (0, 1):
        raise ValueError(f"abnormal exit ({status})")
    if case.held:
        refused = tool == "native" and source == "candidate"
        diagnostic = NATIVE_REFUSAL if refused else (NATIVE_CONFLICT if tool == "native" else GO_CONFLICT)
        phase = "early-parse-refusal" if refused else "cli-conflict"
        if result != (1, b"", diagnostic):
            raise ValueError(f"expected exit 1, empty stdout and exact {phase} diagnostic")
        outcome = "unsupported" if refused else "pass"
    else:
        diagnostic, outcome = b"", "pass"
        phase = "quiet-vet" if case.value is None else "literal-export"
        if status != 0 or err:
            raise ValueError(f"expected exit 0 and empty stderr for {phase}")
        if case.value is not None:
            try:
                value = pilot.runner.exact_json(out)
            except (ValueError, ArithmeticError, RecursionError) as error:
                raise ValueError("export stdout is not strict JSON") from error
            if value != (str, case.value):
                raise ValueError("export JSON differs from the independent typed literal")
        if out != case.stdout:
            raise ValueError(f"unexpected stdout bytes for {phase}")
    return {"toolRole": tool, "sourceRole": source, "outcome": outcome, "phase": phase,
            "exitCode": status, "stdout": out.decode("ascii"), "stderr": diagnostic.decode("ascii")}


def observe(case, archives):
    results = {}
    for label, tool, source in ROLES:
        prefix = f"{case.path} {case.name} {label}"
        try:
            # The guarded member map is the sole staging input. invoke writes
            # it to an empty private work tree, without links, copies or a module.
            result = pilot.runner.invoke(pilot.TOOLS[tool][0], case.argv, archives[source].members)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            raise ValueError(f"{prefix}: fixture setup or launch failed") from error
        try:
            results[label] = check(case, tool, source, result)
        except ValueError as error:
            raise ValueError(f"{prefix}: {error}") from error
    return results


def report():
    if (platform.system(), platform.machine()) != ("Linux", "x86_64"):
        raise ValueError("only x86_64-linux #532 inputs are supported")
    fixed_pilot, fixed_ledger = read_history()
    with tempfile.TemporaryDirectory(prefix="candidate-literal-", dir=verify_temp_parent()) as scratch:
        inputs = fixed_pilot["inputs"]
        verify_inputs(inputs, Path(scratch))
        archives = prepare_archives()
        history = bind_history(fixed_pilot, fixed_ledger, archives)
        rows = [{"path": case.path, "case": case.name, "argv": list(case.argv), "cwd": "work/",
                 "disposition": "held" if case.held else "matched-literal-cli-contract",
                 "evaluatorComparison": "not-compared", "historical": history[case.path, case.name],
                 "results": observe(case, archives[case.path])} for case in CASES]
    return {"kind": "candidate-literal-cli-proof-only", "formatVersion": 1, "baseCommit": BASE,
            "platform": "x86_64-linux", "validation": "host-only", "receiptSha256": RECEIPTS,
            "inputs": {role: {**data, "derivation": DERIVATIONS[role]} for role, data in inputs.items()},
            "archives": {path: {role: {"archiveSha256": archive.sha256,
                                        "memberSha256": {name: hashlib.sha256(data).hexdigest()
                                                         for name, data in archive.members.items()}}
                                for role, archive in roles.items()} for path, roles in archives.items()},
            "cases": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.parse_args()
    try:
        sys.stdout.write(ledger.json_receipt(report()))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        parser.exit(1, f"candidate literal: {error}\n")


if __name__ == "__main__":
    main()
