"""Focused controls for the #401 pilot; no store inputs needed."""

import hashlib
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location("pilot", Path(__file__).with_name("candidate_pilot.py"))
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)


class PilotTests(unittest.TestCase):
    def test_changed_archive_stops_before_any_adapter_or_cli(self):
        with tempfile.TemporaryDirectory() as temporary:
            roots = {role: Path(temporary) / role for role in ("reviewed", "candidate")}
            for role, root in roots.items():
                for path in (pilot.ISSUE174, pilot.VET_TRAILING):
                    archive = root / path
                    archive.parent.mkdir(parents=True, exist_ok=True)
                    archive.write_text(role if path == pilot.VET_TRAILING else "same", encoding="utf-8")
            with (patch.object(pilot, "ROOTS", roots), patch.object(pilot, "verify_inputs"),
                  patch.object(pilot.runner, "missing_package_case") as prepare,
                  patch.object(pilot.runner, "invoke") as invoke):
                with self.assertRaisesRegex(ValueError, "not byte-identical.*vet_trailing"):
                    pilot.report()
                prepare.assert_not_called()
                invoke.assert_not_called()

    def test_only_candidate_can_have_the_exact_known_diagnostic_drift(self):
        for label, token in (("garbage", b"h"), ("mismatch", b"{")):
            name = f"data-trailing-{label}.json"
            argv = ["vet", "schema.cue", name]
            case = pilot.unchanged_case(pilot.VET_TRAILING, label, "hash", (argv, {}, "vet-trailing-json"), token)
            tail = (b"invalid character '" + token + b"' after top-level value:\n"
                    b"    ./" + name.encode() + b":4:1\n")
            reviewed = b'invalid JSON for file "/tmp/conformance-salt/work/' + name.encode() + b'": ' + tail
            drift = b"invalid JSON: " + tail
            native = b"cuestacean: invalid JSON: trailing characters at line 4 column 1\n"
            for role, result, outcome in (
                ("native", (1, b"", native), "pass"),
                ("reviewed", (1, b"", reviewed), "pass"),
                ("reviewed", (1, b"", drift), "mismatch"),
                ("candidate", (1, b"", reviewed), "pass"),
                ("candidate", (1, b"", drift), "known-diagnostic-drift"),
                ("candidate", (1, b"", drift.replace(b":4:1", b":4:2")), "mismatch"),
                ("candidate", (1, b"", drift + b"warning\n"), "mismatch"),
                ("candidate", (1, b"something", drift), "mismatch"),
                ("candidate", (0, b"", b""), "mismatch"),
                ("candidate", (1, b"", b"no such file or directory\n"), "mismatch"),
                ("candidate", (-9, b"", b""), "error"),
                ("candidate", (None, b"", b""), "timeout"),
                ("candidate", FileNotFoundError(), "error"),
                ("candidate", subprocess.SubprocessError(), "error"),
            ):
                with self.subTest(label=label, role=role, result=result), patch.object(pilot.runner, "invoke") as invoke:
                    if isinstance(result, Exception):
                        invoke.side_effect = result
                    else:
                        invoke.return_value = result
                    self.assertEqual(pilot.observe(role, case)[0], outcome)
                    invoke.assert_called_once_with(pilot.TOOLS[role][0], argv, {})

    def test_candidate_skipped_when_either_control_failed(self):
        case = pilot.unchanged_case(pilot.VET_TRAILING, "vet-trailing-garbage", "hash",
                                    (["vet"], {}, "vet-trailing-json"), b"h")
        for controls in (("error", "pass"), ("pass", "timeout")):
            with (self.subTest(controls=controls), patch.object(pilot, "verify_inputs"),
                  patch.object(pilot, "prepare_cases", return_value=[case]),
                  patch.object(pilot, "observe", side_effect=[(outcome, "") for outcome in controls]) as observe):
                outcomes = pilot.report()["cases"][0]["results"]
                self.assertEqual(outcomes["candidate"]["outcome"], "not-run")
                self.assertEqual([call.args[0] for call in observe.call_args_list], ["reviewed", "native"])


class ExportPilotTests(unittest.TestCase):
    def setUp(self):
        temporary = self.enterContext(tempfile.TemporaryDirectory())
        self.roots = {role: Path(temporary) / role for role in ("reviewed", "candidate")}
        self.enterContext(patch.object(pilot, "ROOTS", self.roots))
        self.path = "cue/testdata/export/003.txtar"
        self.source = b'"hello\\nworld"\n'
        self.preambles = {
            "reviewed": b"",
            "candidate": "#inlinetest:exclude skip — tests export format, not evaluator semantics\n".encode(),
        }
        self.members = {
            "reviewed": {"in.cue": self.source, "out/compile": b"not JSON\n",
                         "out/eval/stats": b"reviewed stats\n", "out/evalalpha": b"not an expectation\n"},
            "candidate": {"in.cue": self.source, "out/eval/stats": b"candidate stats\n",
                          "out/evalalpha": b"nor is this\n"},
        }
        self.sha256 = {}
        for role in self.roots:
            data = self.preambles[role] + b"".join(
                f"-- {name} --\n".encode() + content for name, content in self.members[role].items()
            )
            archive = self.archive_path(role)
            archive.parent.mkdir(parents=True)
            archive.write_bytes(data)
            self.sha256[role] = hashlib.sha256(data).hexdigest()
        self.enterContext(patch.dict(pilot.EXPORT_ARCHIVE_SHA256, {self.path: self.sha256}))

    def archive_path(self, role):
        return self.roots[role] / self.path

    def test_full_role_specific_context_and_independent_expectations(self):
        cases = pilot.export_cases(self.path)
        with (patch.object(pilot, "verify_inputs", return_value={}),
              patch.object(pilot, "prepare_cases", return_value=cases),
              patch.object(pilot.runner, "invoke", side_effect=[
                  (0, b'"hello\\nworld"\n', b""), (0, b'"hello\\u000aworld"\n', b""), (0, b'"hello\\nworld"', b""),
                  (0, b"", b""), (0, b"", b""), (0, b"", b""),
              ]) as invoke):
            rows = pilot.report()["cases"]
        calls = []
        for row, label, argv in zip(rows, ("in.cue:export", "in.cue:vet-concrete"),
                                    (["export", "in.cue"], ["vet", "-c", "in.cue"]), strict=True):
            self.assertEqual((row["path"], row["case"], row["argv"]), (self.path, label, argv))
            self.assertEqual(row["archiveSha256"], dict(self.sha256, native=self.sha256["reviewed"]))
            self.assertEqual(row["inCueSha256"], hashlib.sha256(self.source).hexdigest())
            self.assertEqual({role: item["outcome"] for role, item in row["results"].items()},
                             dict.fromkeys(pilot.TOOLS, "pass"))
            for role in ("reviewed", "native", "candidate"):
                calls.append((pilot.TOOLS[role][0], argv, self.members["reviewed" if role == "native" else role]))
        self.assertEqual([call.args for call in invoke.call_args_list], calls)

    def test_positive_case_deviations_are_not_known_drift(self):
        export, vet = pilot.export_cases(self.path)
        for case, result, outcome in (
            (export, (0, b'"hello"\n', b""), "mismatch"),
            (export, (0, b'"hello\\nworld"\n', b"warning\n"), "mismatch"),
            (vet, (0, b"success\n", b""), "mismatch"),
            (vet, (0, b"", b"warning\n"), "mismatch"),
            (vet, (1, b"", b"rejected\n"), "mismatch"),
            (vet, (None, b"", b""), "timeout"),
            (vet, (-9, b"", b""), "error"),
        ):
            with (self.subTest(case=case.name, result=result),
                  patch.object(pilot.runner, "invoke", return_value=result)):
                self.assertEqual(pilot.observe("candidate", case)[0], outcome)

    def test_rejects_preamble_source_and_context_drift(self):
        for role, before, after, diagnostic in (
            ("reviewed", b"", b"\n", "reviewed evaluator preamble"),
            ("candidate", self.preambles["candidate"], b"", "candidate evaluator preamble"),
            ("candidate", b"skip", b"skip ", "candidate evaluator preamble"),
            ("candidate", self.source, self.source.rstrip() + b"\r\n", "in.cue is not byte-identical"),
            ("reviewed", b"-- out/compile --\nnot JSON\n", b"", "reviewed evaluator context"),
            ("candidate", b"nor is this\n", b'nor is this\n-- cue.mod/module.cue --\nmodule: "example.com/test"\n',
             "candidate evaluator context"),
            ("candidate", b"nor is this", b"different dump bytes", "candidate evaluator archive digest"),
        ):
            with self.subTest(role=role, diagnostic=diagnostic):
                archive = self.archive_path(role)
                data = archive.read_bytes()
                archive.write_bytes(data.replace(before, after, 1))
                try:
                    with self.assertRaisesRegex(ValueError, diagnostic):
                        pilot.export_cases(self.path)
                finally:
                    archive.write_bytes(data)

    def test_rejects_equal_but_non_original_source(self):
        for role in self.roots:
            archive = self.archive_path(role)
            archive.write_bytes(archive.read_bytes().replace(self.source, b'"hello"\n'))
        with self.assertRaisesRegex(ValueError, "reviewed evaluator archive digest"):
            pilot.export_cases(self.path)

    def test_required_runner_still_guards_candidate_preamble(self):
        with patch.object(pilot.runner, "invoke") as invoke:
            rows = list(pilot.runner.cases(self.path, self.archive_path("candidate"), "native", "oracle"))
        self.assertEqual([(case, result[0]) for case, _, result in rows],
                         [("in.cue:export", "error"), ("in.cue:vet-concrete", "error")])
        invoke.assert_not_called()


if __name__ == "__main__":
    unittest.main()
