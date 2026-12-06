"""Read-only controls using the fixed #532, #542, and #543 receipt bytes."""

import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import candidate_dispositions as review


class Dispositions(unittest.TestCase):
    paths = None

    @classmethod
    def setUpClass(cls):
        if cls.paths is None:
            raise unittest.SkipTest("pass the fixed, adapter, and diagnostic receipt locations")
        cls.authored_bytes = review.AUTHORING.read_bytes()
        cls.authored = review.load(cls.authored_bytes)
        cls.evidence = review.read_evidence(*cls.paths)
        cls.report = review.load(review.render(cls.authored, *cls.evidence))

    def row(self, path, case, section="required"):
        return self.report[section][path][case]

    def test_required_ids_and_outcomes_are_preserved(self):
        baseline = review.flatten(self.evidence[0]["cases"])
        rendered = review.flatten(self.report["required"])
        self.assertEqual({key: row["historical"]["requiredOutcome"] for key, row in rendered.items()}, baseline)
        self.assertEqual(len(self.report["required"]), 10)
        self.assertEqual(Counter(baseline.values()), {"pass": 29, "unsupported": 7, "harness-incompatible": 2})
        self.assertEqual(self.report["approval"], "not-granted")
        self.assertEqual(self.report["parityCredit"], "none")
        self.assertEqual(self.report["evidenceLanes"]["diagnostics"], "543-host-only")
        self.assertEqual(self.report["evidenceLanes"]["diagnosticSandbox"], "separate-not-consumed")

    def test_hold_conflict_and_absolute_changes(self):
        resolve = self.row("cue/testdata/resolve/023_correct_error_messages.txtar", "in.cue:vet-concrete")
        self.assertEqual(resolve["disposition"], "hold-resolve-conflict")
        proof = resolve["supplemental"]
        self.assertEqual(proof["evaluatorComparison"], "not-compared")
        self.assertEqual(proof["observed"]["candidate"]["phase"], "cli-conflict")
        native = proof["observed"]["nativeOnCandidate"]
        self.assertEqual((native["outcome"], native["phase"]), ("unsupported", "early-parse-refusal"))
        for case, stage, exit_code in (("absolute-package", "export", 0), ("absolute-package-slash", "export", 0),
                                       ("absolute-extensionless", "file-as-package", 1)):
            with self.subTest(case=case):
                row = self.row(review.FILETYPES, "reject-" + case)
                proof = row["supplemental"]
                self.assertEqual(proof["case"], case)
                self.assertEqual(proof["argv"][-1].endswith("${/}"), case.endswith("-slash"))
                observed = proof["observed"]
                self.assertEqual((observed["candidate"]["stage"], observed["candidate"]["exitCode"]),
                                 (stage, exit_code))
                self.assertEqual(observed["native"]["sourceRole"], "reviewed")
                self.assertEqual(observed["nativeOnCandidate"]["outcome"], "unsupported")

    def test_nested_and_setup_do_not_enter_required_rows(self):
        setup = self.row(*review.SETUP, section="setup")
        self.assertNotIn("historical", setup)
        self.assertEqual(setup["supplemental"]["observed"]["nativeOnCandidate"]["outcome"], "setup-pass")
        for form, stage in (("relative", "module-admission"), ("absolute", "input-admission")):
            case = "nested-module-" + form
            row = self.row(review.FILETYPES, case, "candidateOnly")
            proof = row["supplemental"]
            self.assertNotIn(case, self.report["required"][review.FILETYPES])
            self.assertNotIn("requiredOutcome", row["historical"])
            self.assertEqual(proof["setupControls"], review.CONTROLS)
            self.assertEqual(proof["observed"]["reviewed"]["outcome"], "not-applicable")
            self.assertEqual(proof["observed"]["nativeOnCandidate"]["stage"], stage)

    def test_diagnostic_refusal_and_harness_only_are_distinct(self):
        script = "cmd/cue/cmd/testdata/script/"
        jsonl = self.row(script + "json_syntax_error.txtar", "reject-malformed-jsonl")["supplemental"]["observed"]
        self.assertEqual(jsonl["candidate"]["stage"], "json-decode")
        self.assertEqual(jsonl["nativeOnCandidate"]["stage"], "input-admission")
        mismatch = self.row(script + "vet_trailing.txtar", "vet-trailing-mismatch")
        self.assertEqual(mismatch["historical"]["assertion"], "unchanged")
        self.assertEqual(mismatch["supplemental"]["observed"]["candidate"]["outcome"], "known-diagnostic-drift")
        for archive in ("encoding_jsonl", "vet_trailing"):
            row = self.row(script + archive + ".txtar", "remaining-script")
            self.assertEqual(row["disposition"], "leave-harness-only")
            self.assertIsNone(row["historical"]["pilotCase"])
            self.assertNotIn("supplemental", row)

    def test_fail_closed_on_unreviewed_edits(self):
        for mutation, message in (("missing", "missing"), ("extra", "unexpected"),
                                  ("nested-in-required", "unexpected"), ("approve", "unexpected"),
                                  ("promote", "incompatible"), ("wrong-proof", "incompatible")):
            with self.subTest(mutation=mutation):
                authored = deepcopy(self.authored)
                rows = authored["required"][review.FILETYPES]
                case = "reject-absolute-package"
                if mutation == "missing":
                    del rows[case]
                elif mutation == "extra":
                    rows["absolute-package"] = rows[case]
                elif mutation == "nested-in-required":
                    rows.update(authored["candidateOnly"][review.FILETYPES])
                elif mutation == "approve":
                    rows[case]["approval"] = "approved"
                elif mutation == "promote":
                    rows[case]["disposition"] = "retain-cli-contract"
                else:
                    rows[case]["proof"] = "diagnostics"
                with self.assertRaisesRegex(ValueError, message):
                    review.render(authored, *self.evidence)
        raw = self.authored_bytes.replace(b'"required": {', b'"required": {}, "required": {', 1)
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            review.load(raw)

    def test_wrong_supplement_alias_role_copy_or_control_fails_join(self):
        for field, value, message in (
            ("reviewedCase", "reject-absolute-package-slash", "wrong v11 alias"),
            ("fixtureCopy", {}, "copy state differs"),
            ("sourceRole", "reviewed", "missing native result on candidate source"),
            ("stage", "module-admission", "observation does not support"),
            ("setupControls", ["absolute-package"], "both root controls"),
        ):
            with self.subTest(field=field):
                evidence = deepcopy(self.evidence)
                cases = review.index_pilot(evidence[-1]["paths"]["cases"])
                case = "nested-module-absolute" if field == "setupControls" else "absolute-package"
                row = cases[review.FILETYPES, case]
                item = row["results"]["nativeOnCandidate"] if field in ("sourceRole", "stage") else row
                item[field] = value
                with self.assertRaisesRegex(ValueError, message):
                    review.render(self.authored, *evidence)

    def test_proof_rows_cannot_be_missing_duplicated_or_unused(self):
        for change, message in (("missing", "missing literal proof"), ("duplicate", "duplicate pilot row"),
                                ("extra", "unbound literal proof rows")):
            with self.subTest(change=change):
                evidence = deepcopy(self.evidence)
                literals = evidence[-1]["literal"]["cases"]
                if change == "missing":
                    literals.pop()
                else:
                    literals.append(dict(literals[0]))
                    if change == "extra":
                        literals[-1]["case"] = "unexpected-case"
                with self.assertRaisesRegex(ValueError, message):
                    review.render(self.authored, *evidence)

    def test_receipt_drift_and_deterministic_cli(self):
        script = review.HERE / "candidate_dispositions.py"
        cmd = [sys.executable, "-I", "-B", str(script), *map(str, self.paths)]
        with TemporaryDirectory() as a, TemporaryDirectory() as b:
            first, second = (subprocess.run(cmd, cwd=root, check=True, capture_output=True) for root in (a, b))
            self.assertEqual(first.stderr, second.stderr)
            self.assertEqual(first.stderr, b"")
            self.assertEqual(first.stdout, second.stdout)
            drift = Path(a) / "diagnostic-copy.json"
            drift.write_bytes(self.paths[-1].read_bytes() + b"\n")
            for replacement in (drift, self.paths[1] / "candidate-paths.json"):
                failure = subprocess.run(cmd[:-1] + [str(replacement)], cwd=b, capture_output=True)
                self.assertEqual(failure.returncode, 1)
                self.assertEqual(failure.stdout, b"")
                self.assertIn(b"candidate-diagnostics.json: SHA-256 differs", failure.stderr)
            for name in review.HASHES:
                with self.subTest(receipt=name), self.assertRaisesRegex(ValueError, "SHA-256 differs"):
                    review.verified_bytes(name, drift)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("fixed", "adapter", "diagnostics"):
        parser.add_argument(name, type=Path)
    args, options = parser.parse_known_args()
    Dispositions.paths = tuple(path.resolve() for path in (args.fixed, args.adapter, args.diagnostics))
    unittest.main(argv=[sys.argv[0], *options])
