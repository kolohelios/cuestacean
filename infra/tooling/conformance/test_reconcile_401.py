"""Focused ledger controls against the fixed report, without launching any probes."""

import json
from pathlib import Path
import runpy
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "reconcile_401.py"
RECONCILE = runpy.run_path(str(SCRIPT))["reconcile"]
FILETYPES = "cmd/cue/cmd/testdata/script/cmd_filetypes.txtar"


def pack(value):
    return json.dumps(value).encode()


class LedgerTests(unittest.TestCase):
    pilot_path = None

    @classmethod
    def setUpClass(cls):
        if cls.pilot_path is None:
            raise unittest.SkipTest("pass the fixed v10 report to test_reconcile_401.py")
        cls.baseline_bytes = (HERE / "baseline.json").read_bytes()
        cls.pilot_bytes = cls.pilot_path.read_bytes()
        cls.review_bytes = (HERE / "reconciliation-401.json").read_bytes()

    def render(self, *, baseline=None, pilot=None, review=None):
        return RECONCILE(self.baseline_bytes if baseline is None else baseline,
                         self.pilot_bytes if pilot is None else pilot,
                         self.review_bytes if review is None else review)

    def test_completeness_by_path_case_and_outcome(self):
        report = json.loads(self.render())
        self.assertEqual(report["kind"], "conformance-reconciliation-only")
        rows = report["rows"]
        required = {(path, case, outcome) for path, cases in json.loads(self.baseline_bytes)["cases"].items()
                    for case, outcome in cases.items()}
        pilot = {(r["path"], r["case"]) for r in json.loads(self.pilot_bytes)["cases"]}
        self.assertCountEqual([(r["path"], r["requiredCase"], r["requiredOutcome"])
                               for r in rows if r["requiredCase"] is not None], required)
        self.assertCountEqual([(r["path"], r["pilotCase"]) for r in rows if r["pilotCase"] is not None], pilot)
        self.assertCountEqual([r["pilotCase"] for r in rows if r["relation"] == "candidate-only"],
                              ["nested-module-relative", "nested-module-absolute"])

    def test_no_parity_by_case_name_matching_pass_or_argv(self):
        rows = json.loads(self.render())["rows"]
        by_pilot = {(r["path"], r["pilotCase"]): r for r in rows if r["pilotCase"] is not None}
        stage = by_pilot[("cue/testdata/resolve/023_correct_error_messages.txtar", "in.cue:vet-concrete")]
        self.assertEqual((stage["relation"], stage["finding"], stage["pilotOutcomes"]["nativeOnCandidate"]),
                         ("copied", "different-stage", "unsupported"))
        absolute = by_pilot[(FILETYPES, "absolute-package")]
        nested = by_pilot[(FILETYPES, "nested-module-absolute")]
        self.assertEqual(absolute["pilotArgv"], nested["pilotArgv"])
        self.assertEqual((absolute["relation"], absolute["finding"], absolute["assertion"],
                          absolute["pilotOutcomes"]["candidate"]), ("renamed", "behavior-drift", "changed", "pass"))
        self.assertEqual((nested["pilotOutcomes"]["reviewed"], nested["pilotContext"]["cwd"], nested["finding"]),
                         ("not-applicable", "nested", "different-stage"))
        review = json.loads(self.review_bytes)
        review["required"][FILETYPES]["reject-absolute-package"]["finding"] = "matched-cli-contract"
        with self.assertRaisesRegex(ValueError, "finding incompatible"):
            self.render(review=pack(review))

    def test_baseline_rejects_extra_missing_duplicate_and_changed_outcome(self):
        baseline = json.loads(self.baseline_bytes)
        cases = baseline["cases"][FILETYPES]
        cases["extra"] = "pass"
        with self.assertRaisesRegex(ValueError, "unexpected .*extra"):
            self.render(baseline=pack(baseline))
        del cases["extra"]
        del cases["export-file"]
        with self.assertRaisesRegex(ValueError, "missing .*export-file"):
            self.render(baseline=pack(baseline))
        duplicate = self.baseline_bytes.replace(b'"export-file": "pass"', b'"export-file": "pass", "export-file": "pass"')
        with self.assertRaisesRegex(ValueError, "duplicate JSON key 'export-file'"):
            self.render(baseline=duplicate)
        cases["export-file"] = "unsupported"
        with self.assertRaisesRegex(ValueError, "baseline SHA-256"):
            self.render(baseline=pack(baseline))

    def test_pilot_rejects_extra_missing_duplicate_and_changed_content(self):
        pilot = json.loads(self.pilot_bytes)
        row = pilot["cases"].pop()  # candidate-only rows must also be present
        with self.assertRaisesRegex(ValueError, "missing .*nested-module-absolute"):
            self.render(pilot=pack(pilot))
        pilot["cases"].extend([row, row])
        with self.assertRaisesRegex(ValueError, "duplicate pilot row"):
            self.render(pilot=pack(pilot))
        pilot["cases"][-1] = dict(row, case="extra")
        with self.assertRaisesRegex(ValueError, "unexpected .*extra"):
            self.render(pilot=pack(pilot))
        with self.assertRaisesRegex(ValueError, "pilot SHA-256"):
            self.render(pilot=self.pilot_bytes + b"\n")

    def test_rejects_reused_pilot_alias(self):
        review = json.loads(self.review_bytes)
        review["required"][FILETYPES]["reject-absolute-extensionless"]["pilot"] = "absolute-package"
        with self.assertRaisesRegex(ValueError, "duplicate mapping .*absolute-package"):
            self.render(review=pack(review))

    def test_deterministic_render_and_cli_fails_without_partial_output(self):
        expected = self.render().encode()
        review = json.loads(self.review_bytes, object_pairs_hook=lambda pairs: dict(reversed(pairs)))
        self.assertEqual(self.render(review=pack(review)).encode(), expected)
        command = [sys.executable, "-I", "-B", str(SCRIPT)]
        good = subprocess.run([*command, str(self.pilot_path)], cwd=HERE, capture_output=True, check=True)
        self.assertEqual(good.stdout, expected)
        bad = subprocess.run([*command, str(HERE / "baseline.json")], capture_output=True)
        self.assertEqual(bad.returncode, 1)
        self.assertEqual(bad.stdout, b"")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: test_reconcile_401.py FIXED_V10_REPORT [unittest options]")
    LedgerTests.pilot_path = Path(sys.argv.pop(1)).resolve()
    unittest.main()
