#!/usr/bin/env python3
"""Verify and compare the two fixed upstream source trees without executing them."""

import argparse
import importlib.util
import json
from pathlib import Path
import subprocess


HERE = Path(__file__).resolve().parent
CANDIDATE_PIN = {
    "version": "v0.18.0",
    "revision": "81b90d2963ed1d60b99306e45507fe6d73f37bb5",
    "narHash": "sha256-PRnJ3xNrS7Pn1RmqgHFcQK1CVwrlAbdNCaUik5Vc53c=",
}


def load_inventory():
    # In isolated Python the script directory is not on sys.path.
    spec = importlib.util.spec_from_file_location("inventory", HERE / "inventory.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_source(nix, source, pin):
    source = source.resolve(strict=True)
    # Use immutable trees so the bytes hashed are also the bytes inventoried.
    if source.parent != Path("/nix/store") or not source.is_dir():
        raise ValueError(f"{pin['version']} source must be a top-level local Nix store directory")
    actual = subprocess.run(
        [str(nix), "--extra-experimental-features", "nix-command", "--offline",
         "hash", "path", "--sri", "--type", "sha256", str(source)],
        check=True, stdout=subprocess.PIPE, encoding="utf-8", timeout=60,
    ).stdout.strip()
    expected = pin["narHash"]
    if actual != expected:
        raise ValueError(f"{pin['version']} source NAR mismatch: expected {expected}, got {actual}")
    return source


def counts(rows):
    by_disposition = {}
    total = {"families": 0, "files": 0}
    for _, disposition, files, _, _ in rows:
        bucket = by_disposition.setdefault(disposition, {"families": 0, "files": 0})
        for count in (bucket, total):
            count["families"] += 1
            count["files"] += files
    return {"total": total, "byDisposition": by_disposition}


def compare(reviewed, candidate):
    before = {row[0]: row for row in reviewed["families"]}
    after = {row[0]: row for row in candidate["families"]}
    return {
        "reviewedPin": reviewed["pin"],
        "reviewedCounts": counts(reviewed["families"]),
        "candidateCounts": counts(candidate["families"]),
        "familyDelta": {
            "added": sorted(after.keys() - before.keys()),
            "removed": sorted(before.keys() - after.keys()),
            "changed": sorted(name for name in before.keys() & after.keys() if before[name] != after[name]),
        },
    }


def report(nix, reviewed_source, candidate_source):
    inv = load_inventory()
    reviewed_source = verify_source(nix, reviewed_source, inv.PIN)
    candidate_source = verify_source(nix, candidate_source, CANDIDATE_PIN)
    reviewed = inv.inventory(reviewed_source)
    receipt = HERE / "upstream-v0.16.1.json"
    if reviewed != json.loads(receipt.read_text(encoding="utf-8")):
        raise ValueError(f"reviewed inventory differs from {receipt.name}")
    # Reuse the required discovery and digest rules, not their v0.16.1 label.
    candidate = inv.inventory(candidate_source)
    candidate["pin"] = CANDIDATE_PIN
    return {"formatVersion": 1, "candidateInventory": candidate, "comparison": compare(reviewed, candidate)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nix", type=Path, help="absolute path to the locked Nix executable")
    parser.add_argument("reviewed_source", type=Path)
    parser.add_argument("candidate_source", type=Path)
    args = parser.parse_args()
    if not args.nix.is_absolute():
        parser.error("expected an absolute Nix executable path")
    try:
        current = report(args.nix, args.reviewed_source, args.candidate_source)
        print(json.dumps(current, indent=2, sort_keys=True))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
