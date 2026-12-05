"""Read-only coverage checks against the already-realized sources and receipts."""

from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "candidate_coverage.py"
HELPER = runpy.run_path(str(SCRIPT))
FILETYPES = "cmd/cue/cmd/testdata/script/cmd_filetypes.txtar"
RESOLVE = "cue/testdata/resolve/023_correct_error_messages.txtar"


def run(reviewed, candidate, receipts, cwd):
    return subprocess.run([sys.executable, "-I", "-B", SCRIPT, reviewed, candidate, receipts],
                          cwd=cwd, capture_output=True, timeout=210)


class CandidateCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if len(INPUTS) != 3:
            raise unittest.SkipTest("pass the two sources and fixed receipt directory")
        cls.reviewed, cls.candidate, cls.receipts = INPUTS
        cls.fixed = HELPER["read_receipts"](cls.receipts)
        cls.pilot = cls.fixed["pilot-v11.json"]
        cls.ledger = cls.fixed["reconciliation-v11.json"]
        scratch = tempfile.TemporaryDirectory(prefix="coverage-tests-")
        cls.addClassCleanup(scratch.cleanup)
        cls.scratch = Path(scratch.name)
        cls.first = run(*INPUTS, cls.scratch)
        if cls.first.returncode or cls.first.stderr:
            raise AssertionError(cls.first.stderr.decode("utf-8"))
        cls.report = json.loads(cls.first.stdout)
        cls.paths = cls.report["candidatePaths"]

    def test_byte_determinism_across_physical_directories(self):
        other = self.scratch / "different"
        other.mkdir()
        result = run(*INPUTS, other)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        self.assertTrue(result.stdout == self.first.stdout, "coverage bytes differ")
        self.assertEqual(hashlib.sha256(result.stdout).hexdigest(),
                         "9b5b280f02255ecf4b79b43fbf422e7172ab368a69e8b1d9b5be48ae78e44c67")

    def test_every_original_path_reconstructs_fixed_family_receipts(self):
        groups = defaultdict(dict)
        for path, row in self.paths.items():
            groups[row["family"]][Path(path)] = row
        manifest = self.fixed["candidate-inventory.json"]["candidateInventory"]
        self.assertEqual(set(groups), {family[0] for family in manifest["families"]})
        for name, disposition, count, formats, sha256 in manifest["families"]:
            with self.subTest(family=name):
                digest = hashlib.sha256()
                extensions = Counter()
                for path, row in sorted(groups[name].items()):
                    self.assertEqual(row["disposition"], disposition)
                    self.assertTrue((self.candidate / path).exists() or (self.candidate / path).is_symlink())
                    digest.update(path.as_posix().encode() + b"\0" + bytes.fromhex(row["sha256"]))
                    extensions["symlink" if row["kind"] == "symlink" else path.suffix or "none"] += 1
                self.assertEqual((len(groups[name]), extensions, digest.hexdigest()), (count, formats, sha256))

    def test_source_delta_is_not_a_test_result(self):
        self.assertEqual(len(self.paths), 3446)
        removed = self.report["reviewedOnlyPaths"]
        self.assertEqual(len(set(removed)), 73)
        self.assertTrue(set(removed).isdisjoint(self.paths))
        self.assertEqual(self.report["summary"]["total"], {
            "candidatePaths": 3446, "selected-literal-cli:unchanged": 4, "selected-literal-cli:changed": 6,
            "no-selected-pilot:unchanged": 875, "no-selected-pilot:changed": 1048, "no-selected-pilot:added": 1513,
            "selectedPilotCases": 36, "candidateOnlyObservations": 2, "harnessOnlyRemainders": 2,
        })
        for path, row in self.paths.items():
            with self.subTest(path=path):
                added = row["sourceDelta"] == "added"
                if added:
                    self.assertNotIn("reviewedSha256", row)
                else:
                    same = (row["reviewedSha256"], row["reviewedKind"]) == (row["sha256"], row["kind"])
                    self.assertEqual(row["sourceDelta"], "unchanged" if same else "changed")
                if row["selection"] == "no-selected-pilot":
                    self.assertTrue(set(row) <= {"sha256", "kind", "family", "disposition", "selection",
                                                 "sourceDelta", "reviewedSha256", "reviewedKind"})

    def test_case_evidence_matches_the_ledger_without_promoting_observations(self):
        live = []
        remainders = []
        for path, entry in self.paths.items():
            live.extend(dict(row, path=path) for row in entry.get("selectedPilotCases", []))
            live.extend(dict(row, path=path) for row in entry.get("candidateOnlyObservations", []))
            remainders.extend((path, row["requiredCase"], row["note"])
                              for row in entry.get("harnessOnlyRemainders", []))
        self.assertCountEqual(live, [row for row in self.ledger["rows"] if row["pilotCase"] is not None])
        self.assertCountEqual(remainders, [(row["path"], row["requiredCase"], row["note"])
                                           for row in self.ledger["rows"] if row["finding"] == "harness-only"])
        root_cases = {row["pilotCase"]: row for row in self.paths[FILETYPES]["selectedPilotCases"]}
        self.assertEqual(root_cases["absolute-package"]["finding"], "behavior-drift")
        self.assertEqual(root_cases["reject-bare-extensionless"]["pilotOutcomes"]["native"], "unsupported")
        nested = self.paths[FILETYPES]["candidateOnlyObservations"]
        self.assertEqual({row["pilotCase"] for row in nested}, {"nested-module-relative", "nested-module-absolute"})
        self.assertTrue(all(row["pilotOutcomes"]["reviewed"] == "not-applicable" for row in nested))
        resolve, = self.paths[RESOLVE]["selectedPilotCases"]
        self.assertEqual((resolve["finding"], resolve["pilotOutcomes"]["nativeOnCandidate"]),
                         ("different-stage", "unsupported"))

    def assert_cli_failure(self, inputs, diagnostic):
        result = run(*inputs, self.scratch)
        self.assertEqual((result.returncode, result.stdout), (1, b""))
        self.assertIn(diagnostic, result.stderr)

    def test_rejects_swapped_roles_subdirectory_and_source_alias(self):
        alias = self.scratch / "candidate-alias"
        alias.symlink_to(self.candidate, target_is_directory=True)
        for reviewed, candidate, role in ((self.candidate, self.reviewed, "reviewed"),
                                           (self.reviewed, self.reviewed, "candidate"),
                                           (self.reviewed, self.candidate / "cue", "candidate"),
                                           (self.reviewed, alias, "candidate")):
            with self.subTest(reviewed=reviewed, candidate=candidate):
                self.assert_cli_failure((reviewed, candidate, self.receipts),
                                        f"{role} source path does not match".encode())

    def test_rejects_byte_drift_in_each_fixed_receipt(self):
        copies = self.scratch / "receipt-copies"
        copies.mkdir()
        for name in HELPER["RECEIPTS"]:
            (copies / name).symlink_to(self.receipts / name)
        for name in HELPER["RECEIPTS"]:
            with self.subTest(receipt=name):
                copy = copies / name
                copy.unlink()
                copy.write_bytes((self.receipts / name).read_bytes() + b"\n")
                self.assert_cli_failure((self.reviewed, self.candidate, copies),
                                        f"{name}: fixed receipt SHA-256 mismatch".encode())
                copy.unlink()
                copy.symlink_to(self.receipts / name)

    def test_aborts_on_nar_failure_or_recomputed_inventory_drift(self):
        roots = {"reviewed": self.reviewed, "candidate": self.candidate}
        inventory = self.fixed["candidate-inventory.json"]
        for status, out, err, diagnostic in (
            (1, b"", b"v0.18.0 source NAR mismatch", "source NAR mismatch"),
            (0, b"{}\n", b"", "recomputed candidate inventory SHA-256 mismatch"),
        ):
            with self.subTest(diagnostic=diagnostic), patch.object(subprocess, "run") as child:
                child.return_value = subprocess.CompletedProcess([], status, out, err)
                with self.assertRaisesRegex(ValueError, diagnostic):
                    HELPER["verify_sources"](roots, self.pilot["inputs"], inventory)
                self.assertEqual(child.call_args.kwargs["env"]["NIX_REMOTE"], "dummy://")

    def test_rejects_missing_same_path_and_wrong_role_archive_digest(self):
        key = FILETYPES, "absolute-package"
        case = next(c for c in self.pilot["cases"] if (c["path"], c["case"]) == key)
        row = next(r for r in self.ledger["rows"] if (r["path"], r["pilotCase"]) == key)
        pilot = dict(self.pilot, cases=[case])
        ledger = dict(self.ledger, rows=[row])
        path = case["path"]
        entry = self.paths[path]
        candidate = {path: entry}
        reviewed = {path: {"kind": entry["reviewedKind"], "sha256": entry["reviewedSha256"]}}
        bind = HELPER["bind_cases"]
        bind(pilot, ledger, reviewed, candidate)
        with self.assertRaisesRegex(ValueError, "ledger path not in both inventories"):
            bind(pilot, ledger, reviewed, {path + ".moved": entry})
        with self.assertRaisesRegex(ValueError, "candidate archive digest mismatch"):
            bind(pilot, ledger, reviewed, {path: dict(entry, sha256=entry["reviewedSha256"])})
        with self.assertRaisesRegex(ValueError, "duplicate ledger binding"):
            bind(pilot, dict(ledger, rows=[row, row]), reviewed, candidate)


INPUTS = ()
if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(f"usage: {sys.argv[0]} REVIEWED_SOURCE CANDIDATE_SOURCE RECEIPT_DIRECTORY")
    INPUTS = tuple(Path(arg).absolute() for arg in sys.argv[1:])
    unittest.main(argv=sys.argv[:1], verbosity=2)
