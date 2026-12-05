#!/usr/bin/env python3
"""Focused contract and stage negatives for the opt-in #537 path evidence."""

from dataclasses import replace
import importlib.util
import io
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch


spec = importlib.util.spec_from_file_location("candidate_paths", Path(__file__).with_name("candidate_paths.py"))
paths = importlib.util.module_from_spec(spec)
spec.loader.exec_module(paths)
pilot = paths.pilot
GOLDEN = b'{\n    "a": 5\n}\n'
NATIVE_REFUSAL = b"cuestacean: input must be an explicit .cue/.json file or - for stdin\n"
GO_NESTED = b'cannot determine import path for "./../somepkg" (dir outside of root)\n'
WORK = Path("/tmp/example-${/}/work")
REVIEWED = {"cue.mod/module.cue": b'module: "mod.test/test"\n', "somefile.cue": b"a: 5\n",
            "somepkg/somefile.cue": b"package p\na: 5\n", "export.golden": GOLDEN}
CANDIDATE = {**REVIEWED, "nested/cue.mod/module.cue": b'module: "mod.test/nested"\n',
             "nested/x.cue": b"package x\n"}


def reviewed_rejection(operand):
    return 1, b"", b'cannot use absolute directory "' + os.fsencode(operand) + b'" as package path\n'


class PathsTests(unittest.TestCase):
    def setUp(self):
        self.archives = {role: pilot.Archive(pilot.FILETYPES_ARCHIVE_SHA256[role], members,
                                            pilot.FILETYPES_DIRECTIVE_SHA256[role])
                         for role, members in (("reviewed", REVIEWED), ("candidate", CANDIDATE))}

    def test_fresh_processes_exact_argv_source_cwd_copy_and_contracts(self):
        # Independent launch matrix: source is deliberately not inferred from tool.
        root = [("native", REVIEWED), ("candidate", CANDIDATE), ("native", CANDIDATE)]
        launches = []
        for operand, copy in (("somepkg", False), ("somepkg/", False), ("somefile", True)):
            for tool, members in [("reviewed", REVIEWED), *root]:
                launches.append((tool, members, "work", "absolute", operand, copy))
        launches += [("native", CANDIDATE, "work", "relative", "./somepkg", True),
                     ("candidate", CANDIDATE, "nested", "relative", "./../somepkg", True),
                     ("native", CANDIDATE, "nested", "relative", "./../somepkg", True),
                     ("candidate", CANDIDATE, "nested", "absolute", "somepkg", True),
                     ("native", CANDIDATE, "nested", "absolute", "somepkg", True)]
        expected = iter(launches)
        roots = set()

        def popen(command, *, cwd, env, stdin, stdout, stderr, start_new_session, preexec_fn):
            tool, members, location, kind, operand, copy = next(expected)
            work = cwd if location == "work" else cwd.parent
            self.assertEqual(cwd, work if location == "work" else work / "nested")
            self.assertEqual(work.name, "work")
            self.assertEqual(cwd, cwd.resolve(strict=True))
            absolute = f"{work}/{operand}" if kind == "absolute" else operand
            self.assertEqual(command, [pilot.TOOLS[tool][0], "export", absolute])
            top = work.parent
            self.assertNotIn(top, roots)
            roots.add(top)
            self.assertEqual({p.name for p in top.iterdir()}, {"work", "home", "cue.mod"})
            self.assertEqual(list((top / "cue.mod").iterdir()), [])
            self.assertEqual(list((top / "home").iterdir()), [])
            self.assertEqual(env, {"HOME": str(top / "home"), "PATH": "", "LANG": "C", "CUE_REGISTRY": "none",
                                   "TMPDIR": str(top), "XDG_CACHE_HOME": str(top / "home/cache"),
                                   "XDG_CONFIG_HOME": str(top / "home/config")})
            self.assertEqual((stdin, start_new_session, preexec_fn), (subprocess.DEVNULL, True, paths.runner.limits))
            staged = dict(members, somefile=members["somefile.cue"]) if copy else members
            self.assertEqual({str(p.relative_to(work)): p.read_bytes() for p in work.rglob("*") if p.is_file()}, staged)
            if tool == "reviewed":
                status, out, err = reviewed_rejection(absolute)
            elif location == "nested" and tool == "candidate":
                status, out, err = 1, b"", GO_NESTED
            elif operand == "./../somepkg":
                status, out, err = 1, b"", b"cuestacean: target outside module: " + os.fsencode(work / "somepkg") + b"\n"
            elif operand == "./somepkg":
                status, out, err = 0, b'{"a":5}\n', b""
            elif tool == "native":
                status, out, err = 1, b"", NATIVE_REFUSAL
            elif operand == "somefile":
                status, out, err = 1, b"", b"./somefile is a file and not a package directory\n"
            else:
                status, out, err = 0, GOLDEN, b""
            stdout.write(out)
            stderr.write(err)
            process = MagicMock()
            process.__enter__.return_value.wait.return_value = status
            return process

        with (patch.object(paths, "preflight", return_value=({}, self.archives)),
              patch.object(paths.subprocess, "Popen", side_effect=popen) as process):
            report = paths.report()
        self.assertIsNone(next(expected, None))
        self.assertEqual(process.call_count, 17)
        self.assertTrue(paths.matched(report))
        self.assertEqual(report["parityCredit"], "none")
        first, slash, extensionless, setup, relative, absolute = report["cases"]
        for row, suffix, drift in ((first, "package", "behavior"), (slash, "package-slash", "behavior"),
                                   (extensionless, "extensionless", "diagnostic-classification")):
            self.assertEqual(row["reviewedCase"], f"reject-absolute-{suffix}")
            self.assertEqual(row["goDrift"], drift)
            self.assertEqual(row["results"]["native"]["sourceRole"], "reviewed")
            result = row["results"]["nativeOnCandidate"]
            self.assertEqual((result["sourceRole"], result["toolRole"], result["stage"], result["outcome"]),
                             ("candidate", "native", "input-admission", "unsupported"))
            self.assertNotIn("nested/x.cue", row["memberSha256"]["reviewed"])
            self.assertEqual(row["memberSha256"]["candidate"]["nested/x.cue"], paths.sha256(CANDIDATE["nested/x.cue"]))
        self.assertIn('somepkg${/}"', slash["results"]["reviewed"]["diagnostic"])
        self.assertEqual(list(setup["results"]), ["nativeOnCandidate"])
        self.assertEqual(setup["memberSha256"], relative["memberSha256"])
        for row, stage in ((relative, "module-admission"), (absolute, "input-admission")):
            self.assertEqual(row["setupControls"], ["absolute-package", "native-in-module-setup"])
            self.assertEqual(row["results"]["reviewed"]["outcome"], "not-applicable")
            self.assertEqual(row["results"]["candidate"]["stage"], "module-admission")
            self.assertEqual(row["results"]["nativeOnCandidate"]["stage"], stage)
        for cases in (report["cases"][:-1], [first, *report["cases"]], [*report["cases"][:-1], dict(absolute, case="x")]):
            self.assertFalse(paths.matched(dict(report, cases=cases)))

    def test_exact_results_reject_output_drift(self):
        first, slash, extensionless = paths.ROOT_CASES
        relative, absolute = paths.NESTED_CASES
        for case, lane, result, wanted in (
            (slash, "reviewed", reviewed_rejection(WORK / "somepkg"), "mismatch"),
            (first, "reviewed", reviewed_rejection("/other/work/somepkg"), "mismatch"),
            (slash, "reviewed", reviewed_rejection(f"{WORK}/somepkg/"), "pass"),
            (first, "candidate", (0, b'{"a":5}\n', b""), "mismatch"),
            (first, "candidate", (0, GOLDEN, b"warning\n"), "mismatch"),
            (extensionless, "candidate", (1, b"", b"file not found\n"), "mismatch"),
            (extensionless, "candidate", (1, b"noise", b"./somefile is a file and not a package directory\n"), "mismatch"),
            (extensionless, "nativeOnCandidate", (0, GOLDEN, b""), "mismatch"),
            (extensionless, "nativeOnCandidate", (1, b"", NATIVE_REFUSAL.rstrip(b"\n")), "mismatch"),
            (relative, "nativeOnCandidate", (1, b"", NATIVE_REFUSAL), "mismatch"),
            (relative, "nativeOnCandidate", (1, b"", b"cuestacean: target outside module: /other/work/somepkg\n"), "mismatch"),
            (absolute, "nativeOnCandidate", (1, b"", b"cuestacean: target outside module: " + os.fsencode(WORK / "somepkg") + b"\n"), "mismatch"),
            (absolute, "candidate", (1, b"", GO_NESTED.replace(b"./../somepkg", os.fsencode(WORK / "somepkg"))), "mismatch"),
            (paths.SETUP, "nativeOnCandidate", (0, b'{"a":5,"a":5}\n', b""), "mismatch"),
            (paths.SETUP, "nativeOnCandidate", (0, b'{"a":true}\n', b""), "mismatch"),
            (paths.SETUP, "nativeOnCandidate", (0, b'{"a":6}\n', b""), "mismatch"),
            (paths.SETUP, "nativeOnCandidate", (0, b'{"a":5\n', b""), "mismatch"),
            (paths.SETUP, "nativeOnCandidate", (None, b"", b""), "timeout"),
            (paths.SETUP, "nativeOnCandidate", (-9, b"", b""), "error"),
            (paths.SETUP, "nativeOnCandidate", (2, b"", b""), "error"),
        ):
            with (self.subTest(case=case.name, lane=lane, result=result),
                  patch.object(paths, "invoke", return_value=(WORK, result))):
                record = paths.observation(case, lane, self.archives)
                self.assertEqual(record["outcome"], wanted)
                if wanted != "pass":
                    self.assertNotIn("diagnostic", record)

    def test_failed_controls_block_downstream_without_a_pass(self):
        first = paths.ROOT_CASES[0]
        for bad_case, bad_lane, blocked in (
            (first, "reviewed", [(first, "candidate"), (first, "nativeOnCandidate")]),
            (first, "native", [(first, "candidate"), (first, "nativeOnCandidate")]),
            (first, "candidate", [(first, "nativeOnCandidate")]),
            (paths.SETUP, "nativeOnCandidate", []),
        ):
            with self.subTest(bad_case=bad_case.name, bad_lane=bad_lane):
                def invoke(case, lane, members):
                    if (case, lane) == (bad_case, bad_lane):
                        raise OSError("private path must not be reported")
                    if lane == "reviewed":
                        result = reviewed_rejection(case.argv[-1].replace("${/}", "/").replace("${WORK}", str(WORK)))
                    elif case == paths.SETUP:
                        result = 0, b'{"a":5}\n', b""
                    elif lane == "candidate" and case == paths.ROOT_CASES[2]:
                        result = 1, b"", b"./somefile is a file and not a package directory\n"
                    elif lane == "candidate":
                        result = 0, GOLDEN, b""
                    else:
                        result = 1, b"", NATIVE_REFUSAL
                    return WORK, result

                with (patch.object(paths, "preflight", return_value=({}, self.archives)),
                      patch.object(paths, "invoke", side_effect=invoke) as process,
                      patch.object(sys, "argv", ["candidate_paths.py"]), patch.object(sys, "stdout", io.StringIO()) as out):
                    self.assertEqual(paths.main(), 1)
                actual = [call.args[:2] for call in process.call_args_list]
                for case, lane in [*blocked, *((case, lane) for case in paths.NESTED_CASES
                                                for lane in ("candidate", "nativeOnCandidate"))]:
                    self.assertNotIn((case, lane), actual)
                self.assertIn('"not-run"', out.getvalue())
                self.assertNotIn("private path", out.getvalue())

    def test_nested_go_mismatch_blocks_only_its_native_observation(self):
        relative, absolute = paths.NESTED_CASES
        observe = paths.observation

        def observation(case, lane, archives, blocked=None):
            if (case, lane) == (relative, "candidate"):
                self.assertIsNone(blocked)
                return {"toolRole": "candidate", "sourceRole": "candidate", "outcome": "mismatch"}
            if blocked:
                return observe(case, lane, archives, blocked)
            outcome = ("setup-pass" if case == paths.SETUP else "observed" if case.nested and lane == "nativeOnCandidate"
                       else "pass" if lane in ("reviewed", "candidate") else "unsupported")
            tool, source = paths.LANES[lane]
            return {"toolRole": tool, "sourceRole": source, "outcome": outcome}

        with (patch.object(paths, "preflight", return_value=({}, self.archives)),
              patch.object(paths, "observation", side_effect=observation)):
            report = paths.report()
        rows = {row["case"]: row for row in report["cases"]}
        self.assertEqual(rows[relative.name]["results"]["nativeOnCandidate"]["outcome"], "not-run")
        self.assertEqual(rows[absolute.name]["results"]["nativeOnCandidate"]["outcome"], "observed")
        self.assertFalse(paths.matched(report))

    def test_rejects_wrong_case_lanes_archive_role_and_copy_before_launch(self):
        with patch.object(paths.subprocess, "Popen") as process:
            with self.assertRaisesRegex(ValueError, "archive role"):
                paths.members_for(paths.SETUP, "candidate", dict(self.archives, candidate=self.archives["reviewed"]))
            for case, lane, members in (
                (replace(paths.SETUP, operand=pilot.FiletypeReplayOperand.EXPORT_PACKAGE_SLASH), "nativeOnCandidate", CANDIDATE),
                (paths.SETUP, "candidate", CANDIDATE),
                (paths.NESTED_CASES[0], "reviewed", CANDIDATE),
                (paths.SETUP, "nativeOnCandidate", REVIEWED),
                (paths.SETUP, "nativeOnCandidate", CANDIDATE),
                (paths.SETUP, "nativeOnCandidate", dict(CANDIDATE, somefile=b"changed")),
                (paths.ROOT_CASES[0], "nativeOnCandidate", dict(CANDIDATE, somefile=CANDIDATE["somefile.cue"])),
            ):
                with self.subTest(case=case.name, lane=lane), self.assertRaises(ValueError):
                    paths.invoke(case, lane, members)
            process.assert_not_called()

    def test_stage_drift_fails_before_launch(self):
        case = paths.NESTED_CASES[0]
        members = dict(CANDIDATE, somefile=CANDIDATE["somefile.cue"])

        def symlink(path, target):
            path.unlink()
            path.symlink_to(target)

        for change in (
            lambda root, work: (root / "cue.mod").rmdir(),
            lambda root, work: (root / "cue.mod/module.cue").touch(),
            lambda root, work: (work / "somefile").unlink(),
            lambda root, work: (work / "extra").mkdir(),
            lambda root, work: (work / "nested/cue.mod/module.cue").write_bytes(REVIEWED["cue.mod/module.cue"]),
            lambda root, work: symlink(work / "somefile", work / "somefile.cue"),
            lambda root, work: symlink(work / "nested/x.cue", root / "outside.cue"),
            lambda root, work: (work / "nested").rename(work / "moved-nested"),
        ):
            guard = paths.guard_stage

            def tamper(root, cwd, case, members):
                change(root, cwd.parent)
                guard(root, cwd, case, members)

            with (patch.object(paths, "guard_stage", side_effect=tamper),
                  patch.object(paths.subprocess, "Popen") as process, self.assertRaises(ValueError)):
                paths.invoke(case, "nativeOnCandidate", members)
            process.assert_not_called()
        with tempfile.TemporaryDirectory() as root, self.assertRaisesRegex(ValueError, "cwd"):
            root = Path(root).resolve()
            paths.guard_stage(root, root / "work", case, members)

    def test_timeout_kills_process_group(self):
        with (patch.object(paths.subprocess, "Popen") as process, patch.object(paths.os, "killpg") as kill):
            child = process.return_value.__enter__.return_value
            child.pid = 1945
            child.wait.side_effect = subprocess.TimeoutExpired("test", 5)
            result = paths.observation(paths.ROOT_CASES[0], "nativeOnCandidate", self.archives)
        self.assertEqual(result["outcome"], "timeout")
        child.wait.assert_called_once_with(timeout=5)
        kill.assert_called_once_with(1945, signal.SIGKILL)

    def assert_preflight_failure(self, diagnostic):
        with (patch.object(paths, "invoke") as launch, patch.object(sys, "argv", ["candidate_paths.py"]),
              patch.object(sys, "stdout", io.StringIO()) as out, patch.object(sys, "stderr", io.StringIO()) as err,
              self.assertRaises(SystemExit) as exit):
            paths.main()
        self.assertEqual(exit.exception.code, 1)
        launch.assert_not_called()
        self.assertEqual(out.getvalue(), "")
        self.assertIn(diagnostic, err.getvalue())

    def test_platform_python_and_inventory_guards_precede_fixtures(self):
        with patch.object(paths.platform, "system", return_value="Windows"):
            self.assert_preflight_failure("requires x86_64-linux")
        with patch.object(sys, "executable", "/other/python3"):
            self.assert_preflight_failure("requires the fixed #532 Python")
        with (patch.object(sys, "executable", paths.PYTHON), patch.object(pilot, "verify_inputs", return_value={}),
              patch.object(pilot.sources, "report", return_value={}), patch.object(pilot, "prepare_filetypes") as prepare):
            self.assert_preflight_failure("fixed #532 inventory receipt differs")
            prepare.assert_not_called()

    @unittest.skipUnless(pilot.NIX.is_file() and all(root.is_dir() for root in pilot.ROOTS.values())
                         and all(Path(path).is_file() for path, _ in pilot.TOOLS.values()), "needs realized #532 assets")
    def test_fixed_source_tool_and_archive_guards_precede_fixtures(self):
        with (patch.object(sys, "executable", paths.PYTHON),
              patch.dict(pilot.ROOTS, reviewed=pilot.ROOTS["candidate"], candidate=pilot.ROOTS["reviewed"])):
            self.assert_preflight_failure("source NAR mismatch")
        reviewed, candidate = pilot.TOOLS["reviewed"], pilot.TOOLS["candidate"]
        with (patch.object(sys, "executable", paths.PYTHON),
              patch.dict(pilot.TOOLS, reviewed=(candidate[0], reviewed[1]), candidate=(reviewed[0], candidate[1]))):
            self.assert_preflight_failure("reviewed executable digest mismatch")

        original = {role: (root / pilot.FILETYPES).read_bytes() for role, root in pilot.ROOTS.items()}
        with tempfile.TemporaryDirectory() as root:
            roots = {role: Path(root) / role for role in original}
            for path in roots.values():
                (path / pilot.FILETYPES).parent.mkdir(parents=True)
            for data, diagnostic in (
                (dict(original, candidate=original["reviewed"]), "candidate filetype directives"),
                (dict(original, candidate=original["candidate"].replace(b"cd nested\n", b"cd ./nested\n")),
                 "candidate filetype directives"),
                (dict(original, candidate=original["candidate"].replace(b"cd nested\n", b"cd nested\ncd nested\n")),
                 "candidate filetype directives"),
                (dict(original, candidate=original["candidate"].replace(b"somepkg${/}\n", b"somepkg\n")),
                 "candidate filetype directives"),
                (dict(original, candidate=original["candidate"].replace(b'module: "mod.test/nested"', b'module: "mod.test/test"')),
                 "candidate filetype archive digest"),
                (dict(original, candidate=original["candidate"].replace(b"-- nested/x.cue --", b"-- nested/y.cue --")),
                 "candidate filetype members"),
            ):
                with self.subTest(diagnostic=diagnostic):
                    for role, contents in data.items():
                        (roots[role] / pilot.FILETYPES).write_bytes(contents)
                    receipt = {"fixed": "already checked in source/tool tests"}
                    with (patch.object(sys, "executable", paths.PYTHON), patch.object(pilot, "ROOTS", roots),
                          patch.object(pilot, "verify_inputs", return_value={}),
                          patch.object(pilot.sources, "report", return_value=receipt),
                          patch.object(paths, "INVENTORY_SHA256", paths.sha256(paths.json_receipt(receipt).encode()))):
                        self.assert_preflight_failure(diagnostic)


if __name__ == "__main__":
    unittest.main()
