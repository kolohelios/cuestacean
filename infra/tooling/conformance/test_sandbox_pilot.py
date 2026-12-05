"""Focused fail-closed controls for the optional #401 verifier."""

import hashlib
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("sandbox_pilot", Path(__file__).with_name("sandbox_pilot.py"))
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)


class SandboxPilotTests(unittest.TestCase):
    def setUp(self):
        self.paths = (str(pilot.pilot.NIX), *(str(pilot.pilot.ROOTS[r]) for r in ("reviewed", "candidate")),
                      *(pilot.pilot.TOOLS[r][0] for r in ("native", "reviewed", "candidate")))

    def test_inputs_are_closed_and_role_specific(self):
        pilot.verify_paths(pilot.PYTHON, self.paths)
        for python, paths in (
            ("/usr/bin/python3", self.paths),
            (pilot.PYTHON, self.paths + ("extra",)),
            (pilot.PYTHON, self.paths[:-1]),
            (pilot.PYTHON, (self.paths[0], self.paths[2], self.paths[1], *self.paths[3:])),
            (pilot.PYTHON, (*self.paths[:4], self.paths[5], self.paths[4])),
            (pilot.PYTHON, (*self.paths[:3], "/usr/bin/cuestacean", *self.paths[4:])),
            (pilot.PYTHON, ("/usr/bin/nix", *self.paths[1:])),
        ):
            with self.subTest(python=python, paths=paths), self.assertRaisesRegex(ValueError, "setup failed"):
                pilot.verify_paths(python, paths)

    def test_source_hash_failure_is_setup_failure_before_fixture_launch(self):
        for result in (
            subprocess.CompletedProcess([], 1, b"", b"v0.16.1 source NAR mismatch\n"),
            subprocess.CompletedProcess([], 0, b"{}\n", b"unexpected Nix warning\n"),
            subprocess.TimeoutExpired([], 60),
        ):
            with (self.subTest(result=result), tempfile.TemporaryDirectory() as directory,
                  patch.object(pilot.sys, "executable", pilot.PYTHON),
                  patch.dict(os.environ, {"NIX_CONFIG": "store = daemon"}),
                  patch.object(pilot.subprocess, "run", side_effect=[result]) as run):
                with self.assertRaisesRegex(ValueError, "inventory setup failed"):
                    pilot.replay(self.paths, Path(directory))
                run.assert_called_once()
                self.assertEqual(run.call_args.args[0][3].name, "candidate_inventory.py")
                self.assertEqual(run.call_args.args[0][4:], list(self.paths[:3]))
                self.assertEqual(run.call_args.kwargs["env"]["NIX_REMOTE"], "dummy://")
                self.assertNotIn("NIX_CONFIG", run.call_args.kwargs["env"])

    def test_second_report_must_preserve_exact_bytes(self):
        for drift_index, label in ((2, "candidate inventory"), (3, "v11 pilot")):
            responses = [b"inventory\n", b"pilot\n"] * 2
            responses[drift_index] += b"\n"
            with (self.subTest(drift_index=drift_index), tempfile.TemporaryDirectory() as directory,
                  patch.object(pilot.sys, "executable", pilot.PYTHON),
                  patch.object(pilot, "INVENTORY_SHA256", hashlib.sha256(responses[0]).hexdigest()),
                  patch.object(pilot.ledger, "PILOT_V11_SHA256", hashlib.sha256(responses[1]).hexdigest()),
                  patch.object(pilot, "render_ledgers", return_value={}),
                  patch.object(pilot, "run_report", side_effect=responses) as run):
                with self.assertRaisesRegex(ValueError, f"{label} SHA-256 mismatch"):
                    pilot.replay(self.paths, Path(directory))
                self.assertEqual(run.call_count, drift_index + 1)
                cwds = [call.args[1] for call in run.call_args_list]
                self.assertEqual(len(set(cwds)), len(cwds))


if __name__ == "__main__":
    unittest.main()
