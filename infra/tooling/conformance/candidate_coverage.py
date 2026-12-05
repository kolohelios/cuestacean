#!/usr/bin/env python3
"""Account for the fixed #401 candidate inventory without running conformance cases."""

import argparse
from collections import Counter
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
BASE = "322fa3faf0355306da6653c6a9b8d4c0504ee48d"
NIX = "/nix/store/yhr7fyambqxzwvr8z3scq302vdc2dyzp-nix-2.34.9/bin/nix"
RECEIPTS = {
    "candidate-inventory.json": "7ffafe0a0a31711ed819dc5f2d9537e375f9ad7afcda1704ca74324b00fcedf6",
    "pilot-v11.json": "d4fd78df7587d0d3ec6ebba5a154f1b2cafebe8e82fa460c00a037da04db1c6d",
    "reconciliation-v11.json": "48df1c47c53a28346bf7e3a1364cfe54dfddb04d91570e9bfd7694de23b1967f",
}


def load_local(name):
    # The script directory is intentionally absent from sys.path under -I.
    spec = spec_from_file_location(name, HERE / f"{name}.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sources = load_local("candidate_inventory")
ledger = load_local("reconcile_401")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_receipts(directory):
    receipts = {}
    for name, expected in RECEIPTS.items():
        data = (directory / name).read_bytes()
        if sha256(data) != expected:
            raise ValueError(f"{name}: fixed receipt SHA-256 mismatch")
        receipts[name] = ledger.load(data)
    return receipts


def verify_sources(roots, inputs, inventory):
    pins = {
        "reviewed": inventory["comparison"]["reviewedPin"],
        "candidate": inventory["candidateInventory"]["pin"],
    }
    for role, root in roots.items():
        if str(root) != inputs[role]["sourceRoot"] or root.resolve(strict=True) != root:
            raise ValueError(f"{role} source path does not match the fixed pilot role")
        if inputs[role]["sourcePin"] != pins[role]:
            raise ValueError(f"{role} source pin disagrees between receipts")

    # The inventory helper used by #532 verifies both NARs and the reviewed manifest before
    # emitting inventory. Restrict Nix to local hashing, even in a configured shell.
    result = subprocess.run(
        [sys.executable, "-I", "-B", HERE / "candidate_inventory.py", NIX,
         roots["reviewed"], roots["candidate"]],
        env={"HOME": "/nonexistent", "LC_ALL": "C", "PATH": "/nonexistent",
             "NIX_REMOTE": "dummy://", "NIX_CONF_DIR": "/nonexistent",
             "NIX_USER_CONF_FILES": "/dev/null"},
        stdin=subprocess.DEVNULL, capture_output=True, timeout=180,
    )
    if result.returncode or result.stderr:
        diagnostic = result.stderr.decode(errors="replace").strip()
        raise ValueError(f"source inventory verification failed (exit {result.returncode}): {diagnostic}")
    if sha256(result.stdout) != RECEIPTS["candidate-inventory.json"]:
        raise ValueError("recomputed candidate inventory SHA-256 mismatch")


def index_files(inv, root, inventory):
    groups = inv.grouped_files(root)
    ledger.require_keys("inventory families", groups, inventory)
    paths = {}
    for family, files in groups.items():
        disposition, count = inventory[family]
        if len(files) != count or inv.disposition(family) != disposition:
            raise ValueError(f"{family}: path count or inventory disposition mismatch")
        for relative, file in files:
            path = relative.as_posix()
            if path in paths:
                raise ValueError(f"duplicate inventory path: {path}")
            symlink = file.is_symlink()
            paths[path] = {
                "family": family,
                "disposition": disposition,
                "kind": "symlink" if symlink else "file",
                # Same content identity as the inventory; never follow a symlink.
                "sha256": sha256(str(file.readlink()).encode() if symlink else file.read_bytes()),
            }
    return paths


def family_counts(manifest):
    return {name: (disposition, count) for name, disposition, count, _, _ in manifest["families"]}


def bind_cases(pilot, reconciliation, reviewed, candidate):
    if (reconciliation["pilot"]["inputs"] != pilot["inputs"]
            or reconciliation["pilot"]["sha256"] != RECEIPTS["pilot-v11.json"]
            or reconciliation["pilot"]["formatVersion"] != pilot["formatVersion"]):
        raise ValueError("ledger does not identify the fixed v11 pilot")
    live = ledger.index_pilot(pilot["cases"])
    remaining = set(live)
    by_path = {}
    for row in reconciliation["rows"]:
        path = row["path"]
        if path not in candidate or path not in reviewed:
            raise ValueError(f"ledger path not in both inventories: {path}")
        group = by_path.setdefault(path, {})
        key = path, row["pilotCase"]
        if key[1] is None:
            if (row["relation"], row["finding"], row["requiredOutcome"]) != (
                "unmapped", "harness-only", "harness-incompatible",
            ):
                raise ValueError(f"unmapped row is not a harness-only remainder: {path}")
            group.setdefault("harnessOnlyRemainders", []).append({
                "requiredCase": row["requiredCase"], "note": row["note"],
            })
            continue
        if key not in remaining:
            raise ValueError(f"missing or duplicate ledger binding: {key!r}")
        case = live[key]
        remaining.remove(key)
        for role, files in (("reviewed", reviewed), ("candidate", candidate)):
            if files[path]["kind"] != "file" or case["archiveSha256"].get(role) != files[path]["sha256"]:
                raise ValueError(f"{role} archive digest mismatch for {key!r}")
        native = case["archiveSha256"].get("native")
        if native is not None and native != reviewed[path]["sha256"]:
            raise ValueError(f"native archive digest mismatch for {key!r}")
        evidence = ledger.pilot_evidence(case)
        candidate_only = row["relation"] == "candidate-only"
        if (any(row[label] != value for label, value in evidence.items())
                or candidate_only != (case.get("coverage") == "candidate-only")):
            raise ValueError(f"pilot and ledger evidence disagree for {key!r}")
        label = "candidateOnlyObservations" if candidate_only else "selectedPilotCases"
        group.setdefault(label, []).append({k: v for k, v in row.items() if k != "path"})
    if remaining:
        raise ValueError(f"unaccounted pilot rows: {sorted(remaining)!r}")
    return by_path


def account(reviewed, candidate, by_path):
    paths = {}
    totals = Counter()
    by_disposition = {}
    for name, entry in sorted(candidate.items()):
        previous = reviewed.get(name)
        if previous is None:
            delta = "added"
        else:
            same_bytes = (entry["kind"], entry["sha256"]) == (previous["kind"], previous["sha256"])
            delta = "unchanged" if same_bytes else "changed"
        evidence = by_path.get(name, {})
        selected = bool(evidence.get("selectedPilotCases"))
        selection = "selected-literal-cli" if selected else "no-selected-pilot"
        paths[name] = dict(entry, sourceDelta=delta, selection=selection, **evidence)
        if previous is not None:
            paths[name].update(reviewedSha256=previous["sha256"], reviewedKind=previous["kind"])
        disposition = by_disposition.setdefault(entry["disposition"], Counter())
        for counter in (totals, disposition):
            counter["candidatePaths"] += 1
            counter[selection + ":" + delta] += 1
            for field, cases in evidence.items():
                counter[field] += len(cases)
    return paths, {"total": totals, "byDisposition": by_disposition}


def report(roots, receipt_dir):
    receipts = read_receipts(receipt_dir)
    inventory = receipts["candidate-inventory.json"]
    pilot = receipts["pilot-v11.json"]
    reconciliation = receipts["reconciliation-v11.json"]
    verify_sources(roots, pilot["inputs"], inventory)
    inv = sources.load_inventory()
    reviewed_manifest = ledger.load((HERE / "upstream-v0.16.1.json").read_bytes())
    reviewed = index_files(inv, roots["reviewed"], family_counts(reviewed_manifest))
    candidate = index_files(inv, roots["candidate"], family_counts(inventory["candidateInventory"]))
    paths, summary = account(reviewed, candidate, bind_cases(pilot, reconciliation, reviewed, candidate))
    return {
        "kind": "candidate-corpus-coverage-report-only",
        "formatVersion": 1,
        "baseCommit": BASE,
        "receiptSha256": RECEIPTS,
        "pilotInputs": pilot["inputs"],
        "summary": summary,
        "reviewedOnlyPaths": sorted(reviewed.keys() - candidate.keys()),
        "candidatePaths": paths,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("reviewed_source", type=Path)
    parser.add_argument("candidate_source", type=Path)
    parser.add_argument("receipts", type=Path, help="directory with the fixed verifier JSON receipts")
    args = parser.parse_args()
    try:
        result = report({"reviewed": args.reviewed_source, "candidate": args.candidate_source}, args.receipts)
        sys.stdout.buffer.write(ledger.json_receipt(result).encode("utf-8"))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        parser.exit(1, f"candidate coverage: {error}\n")


if __name__ == "__main__":
    main()
