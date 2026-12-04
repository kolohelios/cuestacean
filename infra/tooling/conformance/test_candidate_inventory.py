#!/usr/bin/env python3
"""Focused source-only integration checks; pass the same inputs as candidate_inventory.py."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest


HERE = Path(__file__).resolve().parent


def run(script, *args):
    return subprocess.run([sys.executable, "-I", "-B", HERE / script, *args],
                          capture_output=True, timeout=120)


class CandidateInventory(unittest.TestCase):
    def test_report(self):
        first = run("candidate_inventory.py", NIX, REVIEWED, CANDIDATE)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stderr, b"")
        repeat = run("candidate_inventory.py", NIX, REVIEWED, CANDIDATE)
        self.assertEqual((repeat.returncode, repeat.stdout, repeat.stderr), (0, first.stdout, b""))
        report = json.loads(first.stdout)
        candidate = report["candidateInventory"]
        comparison = report["comparison"]
        self.assertEqual(report["formatVersion"], 1)
        self.assertEqual(candidate["pin"], {
            "version": "v0.18.0",
            "revision": "81b90d2963ed1d60b99306e45507fe6d73f37bb5",
            "narHash": "sha256-PRnJ3xNrS7Pn1RmqgHFcQK1CVwrlAbdNCaUik5Vc53c=",
        })
        receipt = json.loads((HERE / "upstream-v0.16.1.json").read_bytes())
        self.assertEqual(comparison["reviewedPin"], receipt["pin"])
        self.assertEqual(candidate["formatVersion"], receipt["formatVersion"])
        self.assertEqual(candidate["columns"], receipt["columns"])
        self.assertEqual(comparison["reviewedCounts"]["total"], {"families": 194, "files": 2006})
        self.assertEqual(comparison["candidateCounts"], {
            "total": {"families": 208, "files": 3446},
            "byDisposition": {
                "cli-script": {"families": 1, "files": 519},
                "evaluator-archive": {"families": 20, "files": 538},
                "go-harness": {"families": 121, "files": 295},
                "subsystem-fixture": {"families": 66, "files": 2094},
            },
        })
        # This is the independent family-array receipt in the upgrade review.
        families = json.dumps(candidate["families"], sort_keys=True, ensure_ascii=False, indent=2) + "\n"
        self.assertEqual(hashlib.sha256(families.encode()).hexdigest(),
                         "5a1168158f37128929ed659183938ec8787765870b67a65faaf320c8f5113891")
        delta = comparison["familyDelta"]
        self.assertEqual({kind: len(names) for kind, names in delta.items()},
                         {"added": 32, "removed": 18, "changed": 136})
        for names in delta.values():
            self.assertEqual(names, sorted(set(names)))
        self.assertIn("cue/testdata/inlinetest", delta["added"])
        self.assertIn("upstream-ci", delta["removed"])
        # Digest-only change: the number and types of files here stayed the same.
        self.assertIn("cue/testdata/export", delta["changed"])
        self.assertNotIn("cmd/cue/cmd/testdata/module_ok", delta["changed"])

    def test_wrong_sources_never_emit_a_receipt(self):
        for reviewed, candidate, error in [
            (CANDIDATE, CANDIDATE, b"v0.16.1 source NAR mismatch"),
            (REVIEWED, REVIEWED, b"v0.18.0 source NAR mismatch"),
            (REVIEWED, Path(CANDIDATE) / "cue", b"v0.18.0 source must be a top-level local Nix store directory"),
        ]:
            with self.subTest(reviewed=reviewed, candidate=candidate):
                result = run("candidate_inventory.py", NIX, reviewed, candidate)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stdout, b"")
                self.assertIn(error, result.stderr)

    def test_required_manifest_is_byte_identical(self):
        receipt = HERE / "upstream-v0.16.1.json"
        result = run("inventory.py", REVIEWED)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        self.assertEqual(result.stdout, receipt.read_bytes())
        checked = run("inventory.py", REVIEWED, "--check", receipt)
        self.assertEqual((checked.returncode, checked.stdout, checked.stderr), (0, b"", b""))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(f"usage: {sys.argv[0]} NIX REVIEWED_SOURCE CANDIDATE_SOURCE")
    NIX, REVIEWED, CANDIDATE = sys.argv[1:]
    unittest.main(argv=sys.argv[:1], verbosity=2)
