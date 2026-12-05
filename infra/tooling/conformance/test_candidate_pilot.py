"""Focused controls for the #401 pilot; no store inputs needed."""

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
            prepared = (["vet", "schema.cue", name], {}, "vet-trailing-json")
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
                    self.assertEqual(pilot.observe(role, prepared, token)[0], outcome)
                    invoke.assert_called_once_with(pilot.TOOLS[role][0], prepared[0], prepared[1])

    def test_candidate_skipped_when_either_control_failed(self):
        for controls in (("error", "pass"), ("pass", "timeout")):
            with (self.subTest(controls=controls), patch.object(pilot, "verify_inputs"),
                  patch.object(pilot, "prepare_cases", return_value=[("path", "case", "hash", (["vet"], {}, ""), b"h")]),
                  patch.object(pilot, "observe", side_effect=[(outcome, "") for outcome in controls]) as observe):
                outcomes = pilot.report()["cases"][0]["results"]
                self.assertEqual(outcomes["candidate"]["outcome"], "not-run")
                self.assertEqual([call.args[0] for call in observe.call_args_list], ["reviewed", "native"])


if __name__ == "__main__":
    unittest.main()
