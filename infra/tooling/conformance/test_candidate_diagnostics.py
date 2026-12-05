#!/usr/bin/env python3
"""Focused contract and fixed-asset negatives for the optional diagnostic replay."""

from copy import deepcopy
from dataclasses import replace
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location(
    "candidate_diagnostics", Path(__file__).with_name("candidate_diagnostics.py")
)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
WORK = Path("/physical/conformance-case/work")
CASES = {case.name: case for case in probe.CASES}
EXTENSIONLESS = CASES["reject-json-extensionless"]
JSONL = CASES["reject-malformed-jsonl"]


def matching_result(case, tool):
    return WORK, (1, b"", probe.contract(case, tool).replace(b"${WORK}${/}", b"/physical/conformance-case/work/"))


class DiagnosticReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archives = probe.prepare_archives()
        fixed = probe.read_history()
        cls.history = fixed["pilot-v11.json"]
        cls.ledger = fixed["reconciliation-v11.json"]

    def test_fixed_cohort_and_bindings(self):
        bound = probe.bind_history(self.history, self.ledger, self.archives)
        self.assertEqual(len(bound), 11)
        self.assertEqual({name for (_, name), row in bound.items() if row["scriptAssertion"] == "unchanged"},
                         {"vet-trailing-garbage", "vet-trailing-mismatch"})
        self.assertEqual({name for (_, name), row in bound.items() if row["pilotOutcomes"]["native"] == "unsupported"},
                         {"reject-malformed-jsonl"})
        self.assertNotIn((probe.pilot.FILETYPES, "absolute-extensionless"), bound)
        vet = self.archives[probe.pilot.VET_TRAILING]
        self.assertIsNot(vet["reviewed"], vet["candidate"])
        self.assertEqual(vet["reviewed"], vet["candidate"])
        self.assertEqual(bound[CASES["vet-trailing-garbage"].key]["pilotSourceRoles"]["candidate"], "reviewed")
        self.assertEqual(bound[EXTENSIONLESS.key]["pilotSourceRoles"]["candidate"], "candidate")

    def test_original_directive_drift_fails_guarded_preparation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in self.archives:
                source = probe.pilot.ROOTS["candidate"] / path
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.read_bytes())
            changed = root / probe.pilot.JSON_SYNTAX
            changed.write_bytes(b"# extra directive metadata\n" + changed.read_bytes())
            with patch.dict(probe.pilot.ROOTS, candidate=root):
                with self.assertRaisesRegex(ValueError, "unexpected candidate JSON syntax directives"):
                    probe.prepare_archives()

    def test_history_rejects_receipt_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            changed = Path(tmp)
            for name in probe.RECEIPTS:
                (changed / name).write_bytes((probe.RECEIPT_DIR / name).read_bytes())
            for name in probe.RECEIPTS:
                path = changed / name
                original = path.read_bytes()
                path.write_bytes(original + b"\n")
                with self.subTest(name=name), patch.object(probe, "RECEIPT_DIR", changed):
                    with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                        probe.read_history()
                path.write_bytes(original)

    def test_binding_rejects_role_directive_copy_and_ledger_drift(self):
        for field in ("archiveSha256", "directiveSha256", "fixtureCopy", "operandSha256", "argv", "sourceRole"):
            with self.subTest(field=field):
                history = deepcopy(self.history)
                row = next(row for row in history["cases"] if row["case"] == EXTENSIONLESS.name)
                if field in ("archiveSha256", "directiveSha256"):
                    row[field]["candidate"] = row[field]["reviewed"]
                elif field == "sourceRole":
                    row["results"]["native"][field] = "candidate"
                else:
                    row[field] = None
                with self.assertRaisesRegex(ValueError, "binding differs|digest differs"):
                    probe.bind_history(history, self.ledger, self.archives)
        ledger = deepcopy(self.ledger)
        next(row for row in ledger["rows"] if row["pilotCase"] == JSONL.name)["requiredOutcome"] = "pass"
        with self.assertRaisesRegex(ValueError, "binding differs"):
            probe.bind_history(self.history, ledger, self.archives)

    def test_tool_drift_blocks_preflight_before_source_or_fixture_runs(self):
        tools = dict(probe.pilot.TOOLS, candidate=probe.pilot.TOOLS["reviewed"])
        with (patch.object(probe.pilot, "TOOLS", tools), patch.object(probe, "verify_sources") as verify,
              patch.object(probe, "invoke") as invoke):
            with self.assertRaisesRegex(probe.ToolDrift, "candidate executable"):
                probe.report()
            verify.assert_not_called()
            invoke.assert_not_called()
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / "wrong"
            binary.write_bytes(b"wrong tool bytes")
            binary.chmod(0o700)
            inputs = deepcopy(self.history["inputs"])
            inputs["native"]["executable"] = str(binary)
            tools = dict(probe.pilot.TOOLS, native=(str(binary), inputs["native"]["executableSha256"]))
            with patch.object(probe.pilot, "TOOLS", tools):
                with self.assertRaisesRegex(probe.ToolDrift, "native executable.*digest"):
                    probe.verify_tools(inputs)

    def test_role_specific_go_streams(self):
        for name, before, after in (
            ("reject-missing-object-comma", b"4:3", b"4:2"),
            ("reject-trailing-colon", b"1:6", b"1:5"),
            (JSONL.name, b"8:12", b"8:11"),
            ("vet-trailing-garbage", b"'h'", b"'{'"),
            ("reject-json-input-none", b"./input-none.none", b"./input-many.json"),
        ):
            case = CASES[name]
            for tool in ("reviewed", "candidate"):
                err = matching_result(case, tool)[1][2]
                opposite = "candidate" if tool == "reviewed" else "reviewed"
                wrong = (err.replace(before, after), err[:-1], err + b"extra\n", matching_result(case, opposite)[1][2])
                if tool == "reviewed":
                    wrong += (err.replace(b"/physical/", b"/impostor/"),)
                for stream in wrong:
                    with self.subTest(name=name, tool=tool, stream=stream):
                        with patch.object(probe, "invoke", return_value=(WORK, (1, b"", stream))):
                            self.assertEqual(probe.observe(case, tool, tool, tool, {}, None)["outcome"], "mismatch")
                with patch.object(probe, "invoke", return_value=(WORK, (1, b"", err))):
                    record = probe.observe(case, tool, tool, tool, {}, None)
                    self.assertNotIn(str(WORK), record["diagnostic"])
                    self.assertEqual(record["outcome"], "pass" if tool == "reviewed" else "known-diagnostic-drift")

    def test_native_decoder_and_admission_are_not_interchangeable(self):
        for case, other, outcome, stage in (
            (JSONL, EXTENSIONLESS, "unsupported", "input-admission"),
            (EXTENSIONLESS, JSONL, "observed-rejection", "json-decode"),
            (CASES["reject-empty-input"], None, "observed-rejection", "json-decode"),
            (CASES["vet-trailing-mismatch"], None, "observed-rejection", "json-decode"),
        ):
            _, (_, _, err) = matching_result(case, "native")
            wrong = (probe.contract(other, "native") if other else
                     err.replace(b"column 0", b"column 1") if case.operand == "x4.json" else
                     b"cuestacean: conflicting value types\n")
            for result, expected in (((1, b"", err), outcome), ((1, b"unexpected", err), "mismatch"),
                                     ((0, b"", err), "mismatch"), ((1, b"", wrong), "mismatch")):
                with self.subTest(case=case.name, expected=expected):
                    with patch.object(probe, "invoke", return_value=(WORK, result)):
                        record = probe.observe(case, "nativeOnCandidate", "native", "candidate", {}, None)
                    self.assertEqual((record["outcome"], record["sourceRole"]), (expected, "candidate"))
                    if expected == outcome:
                        self.assertEqual(record["stage"], stage)

    def test_candidate_and_reviewed_gates_keep_failures_distinct(self):
        members = probe.stages(JSONL, self.archives)
        for fail, failure, expected in (
            (0, (None, b"", b""), "timeout"), (1, (-9, b"", b""), "abnormal-exit"),
            (2, OSError("private path"), "setup-error"), (2, (1, b"", b"unmatched private stderr"), "mismatch"),
        ):
            results = [matching_result(JSONL, tool) for _, tool, _ in probe.LANES[:fail]]
            results.append(failure if isinstance(failure, Exception) else (WORK, failure))
            with self.subTest(expected=expected), patch.object(probe, "invoke", side_effect=results) as invoke:
                observed = probe.replay(JSONL, members)
                outcomes = [item["outcome"] for item in observed.values()]
                self.assertEqual(outcomes[fail:], [expected] + ["not-run"] * (3 - fail))
                self.assertEqual(invoke.call_count, fail + 1)
                self.assertNotIn("private", repr(observed))

    def test_launch_intact_candidate_tree_and_literal_post_copy_argv(self):
        members = probe.stages(EXTENSIONLESS, self.archives)["candidate"]
        expected = dict(self.archives[probe.pilot.FILETYPES]["candidate"].members)
        expected["somefile"] = expected["somefile.cue"]

        def launch(argv, *, cwd, env, stdin, stdout, stderr, start_new_session, preexec_fn):
            self.assertEqual(argv, [probe.pilot.TOOLS["native"][0], "export", "json:", "somefile"])
            self.assertEqual(cwd.resolve(strict=True), cwd)
            self.assertEqual({p.relative_to(cwd).as_posix(): p.read_bytes()
                              for p in cwd.rglob("*") if p.is_file()}, expected)
            self.assertEqual(env["PATH"], "")
            self.assertEqual(env["CUE_REGISTRY"], "none")
            self.assertEqual(stdin, subprocess.DEVNULL)
            self.assertTrue(start_new_session)
            self.assertIs(preexec_fn, probe.runner.limits)
            stderr.write(b"cuestacean: invalid JSON: expected value at line 1 column 1\n")
            return popen.return_value

        with patch.object(probe.subprocess, "Popen") as popen:
            process = popen.return_value.__enter__.return_value
            process.wait.return_value = 1
            popen.side_effect = launch
            record = probe.observe(EXTENSIONLESS, "nativeOnCandidate", "native", "candidate", members, None)
            self.assertEqual(record["outcome"], "observed-rejection")
            process.wait.assert_called_once_with(timeout=5)
        pre_copy = probe.stages(CASES["reject-json-file"], self.archives)
        post_copy = probe.stages(EXTENSIONLESS, self.archives)
        with patch.object(probe.subprocess, "Popen") as popen:
            for changed in (post_copy["reviewed"], pre_copy["candidate"], dict(members, somefile=b"wrong")):
                with self.assertRaisesRegex(ValueError, "exact members and copy state"):
                    probe.invoke(EXTENSIONLESS, "native", "candidate", changed)
            with self.assertRaisesRegex(ValueError, "unlisted"):
                probe.invoke(replace(EXTENSIONLESS, argv=("export", "json: somefile")), "native", "candidate", members)
            popen.assert_not_called()

    def test_stage_tree_refuses_extra_changed_missing_or_symlinked_members(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            work = root / "work"
            work.mkdir()
            target = work / "x4.json"
            target.touch()
            expected = {target.name: b""}
            probe.guard_stage(work, expected)
            with self.assertRaisesRegex(ValueError, "physical work cwd"):
                probe.guard_stage(root, expected)
            extra = work / "extra"
            extra.mkdir()
            with self.assertRaisesRegex(ValueError, "unexpected"):
                probe.guard_stage(work, expected)
            extra.rmdir()
            target.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "changed staged member"):
                probe.guard_stage(work, expected)
            target.unlink()
            with self.assertRaisesRegex(ValueError, "missing staged member"):
                probe.guard_stage(work, expected)
            target.symlink_to(root / "missing")
            with self.assertRaisesRegex(ValueError, "symlink"):
                probe.guard_stage(work, expected)

    def test_timeout_kills_process_group(self):
        members = probe.stages(JSONL, self.archives)["candidate"]
        with patch.object(probe.subprocess, "Popen") as popen, patch.object(probe.os, "killpg") as kill:
            process = popen.return_value.__enter__.return_value
            process.pid = 12345
            process.wait.side_effect = subprocess.TimeoutExpired("fixture", 5)
            record = probe.observe(JSONL, "candidate", "candidate", "candidate", members, None)
            self.assertEqual(record["outcome"], "timeout")
            kill.assert_called_once_with(process.pid, probe.signal.SIGKILL)
            popen.return_value.__exit__.assert_called_once()


if __name__ == "__main__":
    unittest.main()
