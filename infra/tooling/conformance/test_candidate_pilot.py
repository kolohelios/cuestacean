"""Focused controls for the #401 pilot; no store inputs needed."""

from contextlib import redirect_stderr, redirect_stdout
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock, patch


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


class JsonSyntaxPilotTests(unittest.TestCase):
    def setUp(self):
        temporary = self.enterContext(tempfile.TemporaryDirectory())
        self.roots = {role: Path(temporary) / role for role in ("reviewed", "candidate")}
        self.enterContext(patch.object(pilot, "ROOTS", self.roots))
        # Synthetic bytes exercise custody only. Live diagnostics are checked
        # separately against the real, pinned archives and binaries.
        self.members = {f"x{i}.json": f"stub {i}\r\n".encode() for i in range(1, 4)}
        self.members.update({"x4.json": b"", "x5.jsonl": b"stub\nno final newline"})
        self.raw_members = b"".join(f"-- {name} --\n".encode() + data for name, data in self.members.items())
        self.preambles = {"reviewed": b"reviewed assertion\n\n", "candidate": b"# comment\ncandidate assertion\n\n"}
        self.directives = {role: self.digest(data) for role, data in self.preambles.items()}
        self.digests = {}
        for role, preamble in self.preambles.items():
            path = self.archive_path(role)
            path.parent.mkdir(parents=True)
            data = preamble + self.raw_members
            path.write_bytes(data)
            self.digests[role] = self.digest(data)
        self.enterContext(patch.object(pilot, "JSON_SYNTAX_ARCHIVE_SHA256", self.digests))
        self.enterContext(patch.object(pilot, "JSON_SYNTAX_DIRECTIVE_SHA256", self.directives))

    @staticmethod
    def digest(data):
        return hashlib.sha256(data).hexdigest()

    def archive_path(self, role):
        return self.roots[role] / pilot.JSON_SYNTAX

    def test_role_specific_bytes_typed_argv_and_exact_diagnostics(self):
        expectations = (
            ("reject-missing-object-comma", "x1.json", b"4:3", b"invalid character '\"' after object key:value pair",
             b"invalid JSON: expected `,` or `}` at line 4 column 3"),
            ("reject-trailing-colon", "x2.json", b"1:6", b"invalid character ':' after top-level value",
             b"invalid JSON: trailing characters at line 1 column 6"),
            ("reject-bare-key", "x3.json", b"1:1", b"invalid character 'b' looking for beginning of value",
             b"invalid JSON: expected value at line 1 column 1"),
            ("reject-empty-input", "x4.json", b"1:1", b"unexpected end of JSON input",
             b"invalid JSON: EOF while parsing a value at line 1 column 0"),
            ("reject-malformed-jsonl", "x5.jsonl", b"8:12", b"invalid character ']' looking for beginning of value",
             b"input must be an explicit .cue/.json file or - for stdin"),
        )
        cases = pilot.json_syntax_cases()
        results = []
        for _, operand, position, go, native in expectations:
            name = operand.encode()
            tail = go + b":\n    ./" + name + b":" + position + b"\n"
            results.extend(((1, b"", b'invalid JSON for file "/tmp/conformance-test/work/' + name + b'": ' + tail),
                            (1, b"", b"cuestacean: " + native + b"\n"), (1, b"", b"invalid JSON: " + tail)))
        output = io.StringIO()
        with (patch.object(pilot, "verify_inputs", return_value={}),
              patch.object(pilot, "prepare_cases", return_value=cases),
              patch.object(pilot.runner, "invoke", side_effect=results) as invoke,
              patch("sys.argv", ["candidate_pilot.py"]), redirect_stdout(output)):
            self.assertEqual(pilot.main(), 0)
        calls = []
        for row, (label, operand, *_) in zip(json.loads(output.getvalue())["cases"], expectations, strict=True):
            argv = ["export", operand]
            self.assertEqual((row["path"], row["case"], row["argv"]), (pilot.JSON_SYNTAX, label, argv))
            self.assertEqual(row["archiveSha256"], dict(self.digests, native=self.digests["reviewed"]))
            self.assertEqual(row["directiveSha256"], dict(self.directives, native=self.directives["reviewed"]))
            self.assertEqual(row["operandSha256"], self.digest(self.members[operand]))
            self.assertEqual({role: item["outcome"] for role, item in row["results"].items()}, {
                "reviewed": "pass", "native": "unsupported" if operand == "x5.jsonl" else "pass",
                "candidate": "known-diagnostic-drift",
            })
            calls.extend((pilot.TOOLS[role][0], argv, self.members) for role in ("reviewed", "native", "candidate"))
        self.assertEqual([call.args for call in invoke.call_args_list], calls)

    def test_rejects_directive_member_and_archive_changes_before_cli(self):
        for role, preamble, raw_members, diagnostic in (
            ("reviewed", self.preambles["candidate"], self.raw_members, "reviewed JSON syntax directives"),
            ("candidate", self.preambles["candidate"].rstrip() + b"\n", self.raw_members, "candidate JSON syntax directives"),
            ("candidate", self.preambles["candidate"], self.raw_members.replace(b"-- x4.json --\n", b""),
             "candidate JSON syntax members"),
            ("candidate", self.preambles["candidate"], self.raw_members.replace(b"stub 1\r\n", b"stub 1\n"),
             "members are not byte-identical"),
            ("candidate", self.preambles["candidate"], self.raw_members.replace(b"-- x1.json --\n", b"-- x1.json --\r\n"),
             "candidate JSON syntax archive digest"),
        ):
            with self.subTest(role=role, diagnostic=diagnostic):
                archive = self.archive_path(role)
                before = archive.read_bytes()
                archive.write_bytes(preamble + raw_members)
                try:
                    with (patch.object(pilot, "verify_inputs"),
                          patch.object(pilot, "prepare_cases", side_effect=pilot.json_syntax_cases),
                          patch.object(pilot.runner, "invoke") as invoke):
                        with self.assertRaisesRegex(ValueError, diagnostic):
                            pilot.report()
                        invoke.assert_not_called()
                finally:
                    archive.write_bytes(before)

    def test_equal_but_modified_members_fail_archive_digest(self):
        for role in self.roots:
            archive = self.archive_path(role)
            archive.write_bytes(archive.read_bytes().replace(b"stub 1", b"changed 1"))
        with self.assertRaisesRegex(ValueError, "reviewed JSON syntax archive digest"):
            pilot.json_syntax_cases()

    def test_upstream_alternative_offsets_do_not_match_pinned_candidate(self):
        for index, alternative in (
            (0, b"invalid JSON: invalid character '\"' after object key:value pair:\n    ./x1.json:4:2\n"),
            (1, b"invalid JSON: invalid character ':' after top-level value:\n    ./x2.json:1:5\n"),
            (4, b"invalid JSON: invalid character ']' looking for beginning of value:\n    ./x5.jsonl:8:11\n"),
        ):
            case = pilot.json_syntax_cases()[index]
            with (self.subTest(case=case.name),
                  patch.object(pilot.runner, "invoke", return_value=(1, b"", alternative))):
                self.assertEqual(pilot.observe("candidate", case)[0], "mismatch")

    def test_only_exact_candidate_drift_matches(self):
        case = pilot.json_syntax_cases()[-1]
        drift = b"invalid JSON: invalid character ']' looking for beginning of value:\n    ./x5.jsonl:8:12\n"
        old_form = b'invalid JSON for file "/tmp/conformance-test/work/x5.jsonl": ' + drift[len(b"invalid JSON: "):]
        for role, result, outcome in (
            ("candidate", (1, b"", drift.replace(b"x5.jsonl", b"x5.json")), "mismatch"),
            ("candidate", (1, b"", drift.replace(b"']' looking for beginning of value", b"']' after top-level value")),
             "mismatch"),
            ("candidate", (1, b"", drift[:-1]), "mismatch"),
            ("candidate", (1, b"", drift + b"warning\n"), "mismatch"),
            ("candidate", (1, b"{}\n", drift), "mismatch"),
            ("candidate", (1, b"", old_form), "mismatch"),
            ("candidate", (1, b"", b"no such file or directory\n"), "mismatch"),
            ("reviewed", (1, b"", drift), "mismatch"),
            ("native", (1, b"", drift), "mismatch"),
            ("native", (1, b"", b"cuestacean: input must be an explicit .cue/.json file or - for stdin\nwarning\n"),
             "mismatch"),
            ("candidate", (0, b"", drift), "mismatch"),
            ("candidate", (-9, b"", drift), "error"),
            ("candidate", (2, b"", drift), "error"),
            ("candidate", (None, b"", b""), "timeout"),
            ("candidate", FileNotFoundError(), "error"),
            ("candidate", subprocess.SubprocessError(), "error"),
        ):
            with self.subTest(role=role, result=result), patch.object(pilot.runner, "invoke") as invoke:
                if isinstance(result, Exception):
                    invoke.side_effect = result
                else:
                    invoke.return_value = result
                self.assertEqual(pilot.observe(role, case)[0], outcome)

    def test_jsonl_requires_the_named_native_gap_and_reviewed_pass(self):
        case = pilot.json_syntax_cases()[-1]
        for controls in (("error", "unsupported"), ("pass", "mismatch"), ("pass", "pass")):
            output = io.StringIO()
            with (self.subTest(controls=controls), patch.object(pilot, "verify_inputs", return_value={}),
                  patch.object(pilot, "prepare_cases", return_value=[case]),
                  patch.object(pilot, "observe", side_effect=[(outcome, "") for outcome in controls]) as observe,
                  patch("sys.argv", ["candidate_pilot.py"]), redirect_stdout(output)):
                self.assertEqual(pilot.main(), 1)
            self.assertEqual(json.loads(output.getvalue())["cases"][0]["results"]["candidate"]["outcome"], "not-run")
            self.assertEqual([call.args[0] for call in observe.call_args_list], ["reviewed", "native"])


class EncodingJsonlPilotTests(unittest.TestCase):
    def setUp(self):
        temporary = self.enterContext(tempfile.TemporaryDirectory())
        roots = {role: Path(temporary) / role for role in ("reviewed", "candidate")}
        self.enterContext(patch.object(pilot, "ROOTS", roots))
        self.paths = {role: root / pilot.ENCODING_JSONL for role, root in roots.items()}
        self.preambles = {"reviewed": b"reviewed preamble\n\n", "candidate": b"candidate preamble\n\n"}
        # Deliberately different from input-one.json and export.stdout, so
        # using either of those or deriving the golden from a tool fails.
        self.golden = b'{\n    "golden": 9007199254740993\n}\n'
        self.members = {
            "input-one.json": b'{"input": "not the golden"}\n',
            "input-many.json": b'{}\n{"many": true}\n',
            "input-none.none": b'{}\n{"none": true}\n',
            "input-jsonl.jsonl": b'{}\n{"lines": true}\n',
            "input-ndjson.ndjson": b'{}\n{"record": true}\n',
            "input-ldjson.ldjson": b'{}\n{"ld": true}\n',
            "export.stdout": b'{"other": "not the golden"}\n',
            "export-one.stdout": self.golden,
            "import.stderr": b"unadapted\r\n",
        }
        self.contents = b"".join(f"-- {name} --\n".encode() + data for name, data in self.members.items())
        self.data = {role: preamble + self.contents for role, preamble in self.preambles.items()}
        self.archives = {role: self.digest(data) for role, data in self.data.items()}
        self.directives = {role: self.digest(data) for role, data in self.preambles.items()}
        for role, path in self.paths.items():
            path.parent.mkdir(parents=True)
            path.write_bytes(self.data[role])
        self.enterContext(patch.object(pilot, "ENCODING_JSONL_ARCHIVE_SHA256", self.archives))
        self.enterContext(patch.object(pilot, "ENCODING_JSONL_DIRECTIVE_SHA256", self.directives))

    @staticmethod
    def digest(data):
        return hashlib.sha256(data).hexdigest()

    def test_report_selects_only_v11_rows_with_original_context(self):
        def invoke(binary, argv, members):
            self.assertEqual(members, self.members)
            if argv[-1] == "input-one.json":
                stdout = b'{"golden":9007199254740993}\n' if binary == pilot.TOOLS["native"][0] else self.golden
                return 0, stdout, b""
            name = argv[-1].encode()
            tail = b"invalid character '{' after top-level value:\n    ./" + name + b":2:1\n"
            stderr = {
                pilot.TOOLS["reviewed"][0]: b'invalid JSON for file "/tmp/conformance-test/work/' + name + b'": ' + tail,
                pilot.TOOLS["candidate"][0]: b"invalid JSON: " + tail,
                pilot.TOOLS["native"][0]: b"cuestacean: invalid JSON: trailing characters at line 2 column 1\n",
            }[binary]
            return 1, b"", stderr

        with (patch.object(pilot, "verify_inputs", return_value={}),
              patch.object(pilot, "prepare_cases", side_effect=pilot.encoding_jsonl_cases),
              patch.object(pilot.runner, "invoke", side_effect=invoke) as process):
            report = pilot.report()
        self.assertEqual(report["formatVersion"], 11)
        self.assertEqual(report["adapterVersion"], 11)
        specs = (
            ("export-input-one", ["export", "input-one.json"], "pass"),
            ("reject-input-many", ["export", "input-many.json"], "known-diagnostic-drift"),
            ("reject-json-input-none", ["export", "json:", "input-none.none"], "known-diagnostic-drift"),
        )
        for row, (label, argv, outcome) in zip(report["cases"], specs, strict=True):
            self.assertEqual((row["path"], row["case"], row["argv"]), (pilot.ENCODING_JSONL, label, argv))
            self.assertEqual(row["archiveSha256"], dict(self.archives, native=self.archives["reviewed"]))
            self.assertEqual(row["directiveSha256"], dict(self.directives, native=self.directives["reviewed"]))
            self.assertEqual(row["operandSha256"], self.digest(self.members[argv[-1]]))
            self.assertEqual(row.get("goldenSha256"), self.digest(self.golden) if outcome == "pass" else None)
            self.assertEqual({role: result["outcome"] for role, result in row["results"].items()},
                             {"reviewed": "pass", "native": "pass", "candidate": outcome})
        self.assertEqual([call.args for call in process.call_args_list], [
            (pilot.TOOLS[role][0], argv, self.members) for _, argv, _ in specs
            for role in ("reviewed", "native", "candidate")
        ])

    def test_input_mutations_fail_before_launch_and_report(self):
        for roles, before, after, diagnostic in (
            (("reviewed",), self.preambles["reviewed"], self.preambles["candidate"], "reviewed .* directives"),
            (("candidate",), b"preamble\n\n", b"preamble \n\n", "candidate .* directives"),
            (("candidate",), b"-- export-one.stdout --\n" + self.golden, b"", "candidate .* members"),
            (("reviewed",), b"unadapted\r\n", b"unadapted\r\n-- unexpected --\n{}\n", "reviewed .* members"),
            (("candidate",), b'"lines": true', b'"lines": false', "members are not byte-identical"),
            (("candidate",), b"-- input-one.json --\n", b"-- input-one.json --\r\n", "candidate .* archive digest"),
            (("reviewed", "candidate"), b"9007199254740993", b"9007199254740992", "reviewed .* archive digest"),
        ):
            with self.subTest(roles=roles, diagnostic=diagnostic):
                for role in roles:
                    self.paths[role].write_bytes(self.data[role].replace(before, after, 1))
                out, err = io.StringIO(), io.StringIO()
                try:
                    with (patch.object(pilot, "verify_inputs"),
                          patch.object(pilot, "prepare_cases", side_effect=pilot.encoding_jsonl_cases),
                          patch.object(pilot.runner, "invoke") as invoke, patch("sys.argv", ["candidate_pilot.py"]),
                          redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as exit_status):
                        pilot.main()
                    self.assertEqual(exit_status.exception.code, 1)
                    self.assertEqual(out.getvalue(), "")
                    self.assertRegex(err.getvalue(), diagnostic)
                    invoke.assert_not_called()
                finally:
                    for role in roles:
                        self.paths[role].write_bytes(self.data[role])

    def test_positive_must_match_golden_and_go_bytes(self):
        case = pilot.encoding_jsonl_cases()[0]
        for role, stdout, stderr in (
            ("reviewed", b'{"golden":9007199254740993}\n', b""),
            ("candidate", b'{"golden":9007199254740993}\n', b""),
            ("candidate", self.golden.replace(b"993", b"992"), b""),
            ("native", self.members["input-one.json"], b""),
            ("native", b'{"golden":0,"golden":9007199254740993}\n', b""),
            ("candidate", self.golden, b"warning\n"),
        ):
            with (self.subTest(role=role, stdout=stdout, stderr=stderr),
                  patch.object(pilot.runner, "invoke", return_value=(0, stdout, stderr))):
                self.assertEqual(pilot.observe(role, case)[0], "mismatch")

    def test_rejections_do_not_accept_unrelated_diagnostics_or_process_failures(self):
        for case in pilot.encoding_jsonl_cases()[1:]:
            name = case.argv[-1].encode()
            tail = b"invalid character '{' after top-level value:\n    ./" + name + b":2:1\n"
            drift = b"invalid JSON: " + tail
            for role, result, outcome in (
                ("reviewed", (1, b"", drift), "mismatch"),
                ("candidate", (1, b"", b'invalid JSON for file "/tmp/conformance-test/work/' + name + b'": ' + tail),
                 "mismatch"),
                ("candidate", (1, b"", drift.replace(b"./" + name, b"./other.json")), "mismatch"),
                ("candidate", (1, b"", drift.replace(b":2:1", b":2:2")), "mismatch"),
                ("candidate", (1, b"", drift.replace(b"'{'", b"'['")), "mismatch"),
                ("candidate", (1, b"", drift + b"warning\n"), "mismatch"),
                ("candidate", (1, b"", drift[:-1]), "mismatch"),
                ("candidate", (1, b"{}\n", drift), "mismatch"),
                ("candidate", (0, b"", drift), "mismatch"),
                ("native", (1, b"", b"cuestacean: input must be an explicit .cue/.json file or - for stdin\n"),
                 "mismatch"),
                ("native", (1, b"", b"cuestacean: unsupported input filetype: jsonl\n"), "mismatch"),
                ("native", (1, b"", b"cuestacean: invalid JSON: expected value at line 1 column 1\n"), "mismatch"),
                ("candidate", (1, b"", b"unknown filetype json\n"), "mismatch"),
                ("candidate", (1, b"", b"no such file or directory\n"), "mismatch"),
                ("candidate", (-9, b"", drift), "error"),
                ("candidate", (2, b"", drift), "error"),
                ("candidate", (None, b"", b""), "timeout"),
                ("reviewed", FileNotFoundError(), "error"),
                ("native", subprocess.SubprocessError(), "error"),
            ):
                with self.subTest(case=case.name, role=role, result=result), patch.object(pilot.runner, "invoke") as call:
                    if isinstance(result, Exception):
                        call.side_effect = result
                    else:
                        call.return_value = result
                    self.assertEqual(pilot.observe(role, case)[0], outcome)

    def test_failed_controls_skip_candidate_and_fail_main(self):
        case = pilot.encoding_jsonl_cases()[-1]
        reviewed = (1, b"", b'invalid JSON for file "/tmp/conformance-test/work/input-none.none": '
                    b"invalid character '{' after top-level value:\n    ./input-none.none:2:1\n")
        native = (1, b"", b"cuestacean: invalid JSON: trailing characters at line 2 column 1\n")
        for controls, role, outcome in (
            ((FileNotFoundError(), native), "reviewed", "error"),
            ((reviewed, (None, b"", b"")), "native", "timeout"),
            ((reviewed, (1, b"", b"cuestacean: unsupported input filetype: jsonl\n")), "native", "mismatch"),
        ):
            out = io.StringIO()
            with (self.subTest(role=role, outcome=outcome), patch.object(pilot, "verify_inputs", return_value={}),
                  patch.object(pilot, "prepare_cases", return_value=[case]),
                  patch.object(pilot.runner, "invoke", side_effect=controls) as invoke,
                  patch("sys.argv", ["candidate_pilot.py"]), redirect_stdout(out)):
                self.assertEqual(pilot.main(), 1)
            results = json.loads(out.getvalue())["cases"][0]["results"]
            self.assertEqual(results[role]["outcome"], outcome)
            self.assertEqual(results["candidate"]["outcome"], "not-run")
            self.assertEqual([call.args[0] for call in invoke.call_args_list],
                             [pilot.TOOLS[role][0] for role in ("reviewed", "native")])


class FiletypePilotTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        roots = {role: root / role for role in ("reviewed", "candidate")}
        self.enterContext(patch.object(pilot, "ROOTS", roots))
        self.golden = b'{\n    "a": 5\n}\n'
        shared = {"cue.mod/module.cue": b'module: "example.org/root"\n', "somefile.cue": b"a: 5\n",
                  "somepkg/somefile.cue": b"package somepkg\n\na: 5\n", "export.golden": self.golden}
        self.members = {
            "reviewed": shared,
            "candidate": {**shared, "nested/cue.mod/module.cue": b'module: "example.org/nested"\n',
                          "nested/x.cue": b"package nested\n"},
        }
        template = (b"! exec cue export ''\nstderr 'empty file name'\n\n"
                    b"! exec cue export cue+date: somefile.cue\nstderr 'unknown filetype date'\n\n"
                    b"! exec cue export json: somefile.cue\nstderr '%s'\n\n"
                    b"exec cue export cue: somefile.cue\ncmp stdout export.golden\n\n"
                    b"exec cue export somefile.cue\ncmp stdout export.golden\n"
                    b"exec cue export ./somefile.cue\ncmp stdout export.golden\n"
                    b"exec cue export ${WORK}${/}somefile.cue\ncmp stdout export.golden\n"
                    b"exec cue export ./somepkg\ncmp stdout export.golden\n"
                    b"exec cue export ./somepkg/\ncmp stdout export.golden\n"
                    b"%s\ncp somefile.cue somefile\n\n"
                    b"! exec cue export json: somefile\nstderr '%s'\n\n"
                    b"exec cue export cue: somefile\ncmp stdout export.golden\n"
                    b"exec cue export cue: ./somefile\ncmp stdout export.golden\n"
                    b"exec cue export cue: ${WORK}${/}somefile\ncmp stdout export.golden\n"
                    b"! exec cue export somefile\n"
                    b"stderr 'standard library import path \"somefile\" cannot be imported as a CUE package'\n\n"
                    b"! exec cue export ./somefile\nstderr '\\./somefile is a file and not a package directory'\n"
                    b"%s\n")
        reviewed_dirs = (b'''! exec cue export ${WORK}${/}somepkg
[!windows] stderr 'cannot use absolute directory ".*somepkg" as package path'
[windows] stderr 'no encoding specified for file ".*somepkg.*"'
! exec cue export ${WORK}${/}somepkg${/}
[!windows] stderr 'cannot use absolute directory ".*somepkg/" as package path'
[windows] stderr 'no encoding specified for file ".*somepkg.*"'
''')
        reviewed_file = (b'''! exec cue export ${WORK}${/}somefile
[!windows] stderr 'cannot use absolute directory ".*somefile" as package path'
[windows] stderr 'no encoding specified for file ".*somefile"'
''')
        candidate_dirs = (b"exec cue export ${WORK}${/}somepkg\ncmp stdout export.golden\n"
                          b"exec cue export ${WORK}${/}somepkg${/}\ncmp stdout export.golden\n")
        candidate_file = (b"! exec cue export ${WORK}${/}somefile\n"
                          b"stderr '\\./somefile is a file and not a package directory'\n")
        assertion = rb"""stderr 'cannot determine import path for "\./\.\./somepkg" \(dir outside of root\)'""" + b"\n"
        self.nested = (b"cd nested\n! exec cue export ./../somepkg\n" + assertion
                       + b"! exec cue export ${WORK}${/}somepkg\n" + assertion + b"cd ${WORK}\n\n")
        self.preamble = {
            "reviewed": template % (b"invalid JSON for file", reviewed_dirs, b"invalid JSON for file", reviewed_file),
            "candidate": template % (b"invalid JSON", candidate_dirs, b"invalid JSON", candidate_file) + self.nested,
        }
        self.paths = {role: path / pilot.FILETYPES for role, path in roots.items()}
        self.data = {}
        for role, path in self.paths.items():
            members = b"".join(f"-- {name} --\n".encode() + data for name, data in self.members[role].items())
            self.data[role] = self.preamble[role] + members
            path.parent.mkdir(parents=True)
            path.write_bytes(self.data[role])
        self.archives = {role: self.digest(data) for role, data in self.data.items()}
        self.directives = {role: self.digest(preamble) for role, preamble in self.preamble.items()}
        self.enterContext(patch.object(pilot, "FILETYPES_ARCHIVE_SHA256", self.archives))
        self.enterContext(patch.object(pilot, "FILETYPES_DIRECTIVE_SHA256", self.directives))

    @staticmethod
    def digest(data):
        return hashlib.sha256(data).hexdigest()

    @staticmethod
    def stderr(operand):
        name = operand.encode()
        tail = b"invalid character 'a' looking for beginning of value:\n    ./" + name + b":1:1\n"
        return {
            "reviewed": b'invalid JSON for file "/tmp/conformance-test/work/' + name + b'": ' + tail,
            "candidate": b"invalid JSON: " + tail,
            "native": b"cuestacean: invalid JSON: expected value at line 1 column 1\n",
        }

    def test_four_literal_rows_with_role_and_copy_specific_context(self):
        def invoke(binary, argv, members):
            role = next(role for role, tool in pilot.TOOLS.items() if tool[0] == binary)
            if argv[1] == "json:":
                return 1, b"", self.stderr(argv[-1])[role]
            return 0, b'{"a":5}\n' if role == "native" else self.golden, b""

        with (patch.object(pilot, "verify_inputs", return_value={}),
              patch.object(pilot, "prepare_cases", side_effect=pilot.filetype_cases),
              patch.object(pilot.runner, "invoke", side_effect=invoke) as process):
            rows = pilot.report()["cases"]
        specs = (
            ("reject-json-file", ["export", "json:", "somefile.cue"], False),
            ("export-cue-file", ["export", "cue:", "somefile.cue"], False),
            ("reject-json-extensionless", ["export", "json:", "somefile"], True),
            ("export-cue-extensionless", ["export", "cue:", "somefile"], True),
        )
        calls = []
        for row, (label, argv, copied) in zip(rows, specs, strict=True):
            self.assertEqual((row["path"], row["case"], row["argv"]), (pilot.FILETYPES, label, argv))
            self.assertEqual(row["archiveSha256"], dict(self.archives, native=self.archives["reviewed"]))
            self.assertEqual(row["directiveSha256"], dict(self.directives, native=self.directives["reviewed"]))
            self.assertEqual(row["operandSha256"], self.digest(self.members["reviewed"]["somefile.cue"]))
            self.assertEqual(row["fixtureCopy"], {"from": "somefile.cue", "to": "somefile"} if copied else None)
            export = argv[1] == "cue:"
            self.assertEqual(row.get("goldenSha256"), self.digest(self.golden) if export else None)
            self.assertEqual({role: result["outcome"] for role, result in row["results"].items()}, {
                "reviewed": "pass", "native": "pass", "candidate": "pass" if export else "known-diagnostic-drift",
            })
            for role in ("reviewed", "native", "candidate"):
                members = dict(self.members["candidate" if role == "candidate" else "reviewed"])
                if copied:
                    members["somefile"] = members["somefile.cue"]
                calls.append((pilot.TOOLS[role][0], argv, members))
        self.assertEqual([call.args for call in process.call_args_list], calls)

    def test_input_and_copy_guard_fail_before_launch_or_json(self):
        copy = b"cp somefile.cue somefile\n"
        assertion = b"exec cue export cue: somefile\ncmp stdout export.golden\n"
        shared_source = b"-- somefile.cue --\na: 5\n"
        absolute_dir = b"exec cue export ${WORK}${/}somepkg${/}\ncmp stdout export.golden\n"
        absolute_file = (b"! exec cue export ${WORK}${/}somefile\n"
                         b"stderr '\\./somefile is a file and not a package directory'\n")
        dot_file = b"exec cue export ./somefile.cue\ncmp stdout export.golden\n"
        file = b"exec cue export somefile.cue\ncmp stdout export.golden\n"
        typed = b"exec cue export cue: ./somefile\ncmp stdout export.golden\n"
        for roles, before, after, repin, diagnostic in (
            (("reviewed",), b"export ''", b'export ""', True, "reviewed .* assertion .*: reject-empty-file-name"),
            (("candidate",), b"unknown filetype date", b"invalid CUE", True,
             "candidate .* assertion .*: reject-unknown-filetype"),
            (("reviewed",), file + dot_file, dot_file + file, True, "reviewed .* replay order"),
            (("candidate",), dot_file, dot_file + dot_file.splitlines(keepends=True)[0], True,
             "candidate .* duplicate command"),
            (("reviewed",), b"exec cue export ./somepkg/\n", b"exec cue export ./somepkg\n", True,
             "reviewed .* assertion .*: export-package"),
            (("candidate",), self.preamble["candidate"], typed + self.preamble["candidate"].replace(typed, b""),
             True, "candidate .* copy position: export-cue-dot-extensionless"),
            (("candidate",), b"cannot be imported as a CUE package", b"is missing", True,
             "candidate .* assertion .*: reject-bare-extensionless"),
            (("reviewed",), b"stderr '\\./somefile is a file", b"stderr './somefile is a file", True,
             "reviewed .* assertion .*: reject-relative-file-as-package"),
            (("reviewed",), self.preamble["reviewed"], self.preamble["candidate"], False, "reviewed .* directives"),
            (("candidate",), copy, copy + b"\n", False, "candidate .* directives"),
            (("reviewed",), copy, b"", True, "reviewed .* copy"),
            (("candidate",), self.preamble["candidate"], self.preamble["candidate"].replace(copy, b"") + copy,
             True, "candidate .* copy position: reject-json-extensionless"),
            (("candidate",), assertion, assertion * 2, True, "candidate .* assertion .*: export-cue-extensionless"),
            (("reviewed",), b"somepkg/\" as package path", b"somepkg\" as package path", True,
             "reviewed .* assertion .*: somepkg/"),
            (("candidate",), absolute_dir, absolute_dir * 2, True, "candidate .* assertion .*: somepkg/"),
            (("candidate",), absolute_file, b"", True, "candidate .* assertion .*: somefile"),
            (("candidate",), self.preamble["candidate"],
             absolute_file + self.preamble["candidate"].replace(absolute_file, b""), True,
             "candidate .* copy position: somefile"),
            (("candidate",), b"-- nested/x.cue --\npackage nested\n", b"", False, "candidate .* members"),
            (("reviewed",), shared_source, shared_source + b"-- somefile --\na: 5\n", False, "reviewed .* members"),
            (("candidate",), shared_source, shared_source.replace(b"5", b"6"), False, "shared .* not byte-identical"),
            (("reviewed", "candidate"), self.golden, self.golden.replace(b"5", b"6"), False,
             "reviewed .* archive digest"),
            (("candidate",), b"-- nested/x.cue --\n", b"-- nested/x.cue --\r\n", False, "candidate .* archive digest"),
            (("reviewed",), self.preamble["reviewed"], self.preamble["reviewed"] + self.nested,
             True, "reviewed .* must not have nested assertions"),
            (("candidate",), self.nested, b"", True, "candidate nested .* cwd or copy position"),
            (("candidate",), self.nested, self.nested * 2, True, "candidate nested .* cwd or copy position"),
            (("candidate",), b"cd nested\n", b"cd ./nested\n", True, "candidate nested .* cwd or copy position"),
            (("candidate",), b"cd ${WORK}\n", b"", True, "candidate nested .* cwd or copy position"),
            (("candidate",), b"exec cue export ./../somepkg\n", b"exec cue export ../somepkg\n",
             True, "candidate nested .* cwd or copy position"),
            (("candidate",), b"dir outside of root", b"no such directory", True, "candidate nested .* cwd or copy position"),
            (("candidate",), b'"example.org/nested"', b'"example.org/root"', False, "candidate .* archive digest"),
            (("reviewed", "candidate"), b'"example.org/root"', b'"example.org/other"', False, "reviewed .* archive digest"),
        ):
            with self.subTest(roles=roles, diagnostic=diagnostic):
                altered = {}
                for role in roles:
                    altered[role] = self.data[role].replace(before, after, 1)
                    self.paths[role].write_bytes(altered[role])
                archives = {role: self.digest(data) for role, data in altered.items()} if repin else {}
                directives = {role: self.digest(data.split(b"-- cue.mod/module.cue --\n", 1)[0])
                              for role, data in altered.items()} if repin else {}
                out, err = io.StringIO(), io.StringIO()
                try:
                    with (patch.dict(self.archives, archives), patch.dict(self.directives, directives),
                          patch.object(pilot, "verify_inputs"),
                          patch.object(pilot, "prepare_cases", side_effect=pilot.filetype_cases),
                          patch.object(pilot.runner, "invoke") as invoke,
                          patch.object(pilot, "invoke_absolute_filetype") as absolute_invoke,
                          patch.object(subprocess, "Popen") as process,
                          patch("sys.argv", ["candidate_pilot.py"]), redirect_stdout(out), redirect_stderr(err),
                          self.assertRaises(SystemExit) as exit_status):
                        pilot.main()
                    self.assertEqual(exit_status.exception.code, 1)
                    self.assertEqual(out.getvalue(), "")
                    self.assertRegex(err.getvalue(), diagnostic)
                    invoke.assert_not_called()
                    absolute_invoke.assert_not_called()
                    process.assert_not_called()
                finally:
                    for role in roles:
                        self.paths[role].write_bytes(self.data[role])

    def test_json_requires_exact_role_and_operand_diagnostic(self):
        cases = pilot.filetype_cases()
        for case in (cases[0], cases[2]):
            stderr = self.stderr(case.argv[-1])
            drift = stderr["candidate"]
            for role, result in (
                ("reviewed", (1, b"", drift)),
                ("candidate", (1, b"", stderr["reviewed"])),
                ("candidate", (1, b"", drift.replace(case.argv[-1].encode() + b":", b"wrong.cue:"))),
                ("candidate", (1, b"", drift.replace(b":1:1", b":1:2"))),
                ("candidate", (1, b"", drift.replace(b"'a'", b"'b'"))),
                ("candidate", (1, b"", drift[:-1])),
                ("candidate", (1, b"", drift + b"warning\n")),
                ("candidate", (1, b"{}\n", drift)),
                ("candidate", (0, b"", drift)),
                ("reviewed", (1, b"", b"no such file or directory\n")),
                ("native", (1, b"", b"cuestacean: input must be an explicit .cue/.json file or - for stdin\n")),
            ):
                with (self.subTest(case=case.name, role=role, result=result),
                      patch.object(pilot.runner, "invoke", return_value=result)):
                    self.assertEqual(pilot.observe(role, case)[0], "mismatch")

    def test_copy_launch_failure_and_missing_operand_do_not_unlock_candidate(self):
        case = pilot.filetype_cases()[2]
        reviewed = (1, b"", self.stderr("somefile")["reviewed"])
        native = (1, b"", self.stderr("somefile")["native"])
        for controls, role, expected in (
            ((OSError("copy failed"), native), "reviewed", "error"),
            ((reviewed, (1, b"", b"cuestacean: no such file or directory\n")), "native", "mismatch"),
        ):
            out = io.StringIO()
            with (self.subTest(role=role), patch.object(pilot, "verify_inputs", return_value={}),
                  patch.object(pilot, "prepare_cases", return_value=[case]),
                  patch.object(pilot.runner, "invoke", side_effect=controls) as invoke,
                  patch("sys.argv", ["candidate_pilot.py"]), redirect_stdout(out)):
                self.assertEqual(pilot.main(), 1)
            results = json.loads(out.getvalue())["cases"][0]["results"]
            self.assertEqual(results[role]["outcome"], expected)
            self.assertEqual(results["candidate"]["outcome"], "not-run")
            self.assertEqual([call.args[0] for call in invoke.call_args_list],
                             [pilot.TOOLS[role][0] for role in ("reviewed", "native")])

    def test_replays_use_literal_argv_and_exact_root_state_for_all_roles(self):
        work_prefix = "${WORK}${/}"
        specs = (
            ("reject-empty-file-name", [""], False),
            ("reject-unknown-filetype", ["cue+date:", "somefile.cue"], False),
            ("export-file", ["somefile.cue"], False),
            ("export-dot-file", ["./somefile.cue"], False),
            ("export-absolute-file", [work_prefix + "somefile.cue"], False),
            ("export-package", ["./somepkg"], False),
            ("export-package-slash", ["./somepkg/"], False),
            ("export-cue-dot-extensionless", ["cue:", "./somefile"], True),
            ("export-cue-absolute-extensionless", ["cue:", work_prefix + "somefile"], True),
            ("reject-bare-extensionless", ["somefile"], True),
            ("reject-relative-file-as-package", ["./somefile"], True),
        )
        diagnostics = {
            "reject-empty-file-name": ("empty file name", "cuestacean: empty file name"),
            "reject-unknown-filetype": ("unknown filetype date", "cuestacean: unsupported input filetype: cue+date"),
            "reject-bare-extensionless": ('standard library import path "somefile" cannot be imported as a CUE package',
                                          "cuestacean: input must be an explicit .cue/.json file or - for stdin"),
            "reject-relative-file-as-package": ("./somefile is a file and not a package directory",
                                               "cuestacean: expected a directory and relative target: "
                                               + work_prefix + "somefile"),
        }
        roles = ("reviewed", "native", "candidate")
        calls = iter((label, args, copied, role) for label, args, copied in specs for role in roles)
        roots = set()

        def input_members(role, copied):
            members = dict(self.members["reviewed" if role == "native" else role])
            if copied:
                members["somefile"] = members["somefile.cue"]
            return members

        def launch(argv, *, cwd, env, stdin, stdout, stderr, start_new_session, preexec_fn):
            label, args, copied, role = next(calls)
            root = cwd.parent
            self.assertEqual(cwd, root / "work")
            self.assertEqual(cwd.resolve(strict=True), cwd)
            self.assertNotIn(root, roots)
            roots.add(root)
            live = [arg.replace(work_prefix, str(cwd) + "/") for arg in args]
            self.assertEqual(argv, [pilot.TOOLS[role][0], "export", *live])
            self.assertEqual(env, {"HOME": str(root / "home"), "PATH": "", "LANG": "C", "CUE_REGISTRY": "none",
                                   "TMPDIR": str(root), "XDG_CACHE_HOME": str(root / "home/cache"),
                                   "XDG_CONFIG_HOME": str(root / "home/config")})
            self.assertEqual(stdin, subprocess.DEVNULL)
            self.assertTrue(start_new_session)
            self.assertIs(preexec_fn, pilot.runner.limits)
            self.assertEqual(list((root / "cue.mod").iterdir()), [])
            staged = {p.relative_to(cwd).as_posix(): p.read_bytes() for p in cwd.rglob("*") if p.is_file()}
            self.assertEqual(staged, input_members(role, copied))
            status = int(label in diagnostics)
            if status:
                diagnostic = diagnostics[label][role == "native"].replace(work_prefix, str(cwd) + "/")
                stderr.write((diagnostic + "\n").encode())
            else:
                stdout.write(b'{"a":5}\n' if role == "native" else self.golden)
            process = MagicMock()
            process.__enter__.return_value.wait.return_value = status
            return process

        archives = pilot.prepare_filetypes()
        probes = [pilot.FiletypeReplayProbe(operand, archives) for operand in pilot.FiletypeReplayOperand]
        with (patch.object(pilot, "verify_inputs", return_value={}),
              patch.object(pilot, "prepare_cases", return_value=probes), patch.object(subprocess, "Popen", launch)):
            report = pilot.report()
        self.assertEqual(list(calls), [])
        self.assertTrue(all(not root.exists() for root in roots))
        for row, (label, args, copied) in zip(report["cases"], specs, strict=True):
            self.assertEqual((row["path"], row["case"], row["argv"]), (pilot.FILETYPES, label, ["export", *args]))
            self.assertEqual((row["cwd"], row["parentModuleMarker"]), ("work", "cue.mod"))
            self.assertEqual(row["archiveSha256"], dict(self.archives, native=self.archives["reviewed"]))
            self.assertEqual(row["directiveSha256"], dict(self.directives, native=self.directives["reviewed"]))
            self.assertEqual(row["fixtureCopy"], {"from": "somefile.cue", "to": "somefile"} if copied else None)
            expected_gap = label == "reject-bare-extensionless"
            self.assertEqual(row.get("coverage"), "observational" if expected_gap else None)
            status = int(label in diagnostics)
            self.assertEqual(row.get("goldenSha256"), None if status else self.digest(self.golden))
            for role, result in row["results"].items():
                self.assertEqual(result["sourceRole"], "reviewed" if role == "native" else role)
                self.assertEqual(row["memberSha256"][role], {name: self.digest(data) for name, data in
                                                            input_members(role, copied).items()})
                self.assertEqual(result["outcome"], "unsupported" if expected_gap and role == "native" else "pass")
                self.assertEqual((result["exitCode"], result["stdoutEmpty"]), (status, bool(status)))
                self.assertEqual(result["diagnostic"], diagnostics[label][role == "native"] + "\n" if status else "")
                out = b"" if status else b'{"a":5}\n' if role == "native" else self.golden
                self.assertEqual(result["stdoutSha256"], self.digest(out))

    def test_filetype_replays_refuse_bad_bindings_before_launch(self):
        operands = pilot.FiletypeReplayOperand
        archives = pilot.prepare_filetypes()
        probe = pilot.FiletypeReplayProbe(operands.EXPORT_CUE_ABSOLUTE_EXTENSIONLESS, archives)
        swapped = {**archives, "candidate": archives["reviewed"]}
        with patch.object(subprocess, "Popen") as process:
            for role, bad_probe in (
                ("other", probe),
                ("reviewed", pilot.FiletypeReplayProbe("${WORK}${/}somefile", archives)),
                ("candidate", pilot.FiletypeReplayProbe(probe.operand, swapped)),
            ):
                with self.subTest(role=role), self.assertRaisesRegex(ValueError, "filetype replay (role|archive role)"):
                    pilot.invoke_filetype_replay(role, bad_probe)
            for operand, changes in (
                (operands.EXPORT_CUE_ABSOLUTE_EXTENSIONLESS, {"somefile": None}),
                (operands.EXPORT_CUE_ABSOLUTE_EXTENSIONLESS, {"somefile": b"a: 6\n"}),
                (operands.EXPORT_FILE, {"somefile": b"a: 5\n"}),
                (operands.EXPORT_PACKAGE, {"somepkg/somefile.cue": None}),
                (operands.EXPORT_PACKAGE_SLASH, {"cue.mod/module.cue": None}),
            ):
                members = {**pilot.FiletypeReplayProbe(operand, archives).staged_members("reviewed"), **changes}
                with self.subTest(operand=operand), self.assertRaisesRegex(ValueError, "exact members and copy state"):
                    pilot._invoke_export("reviewed", operand, {k: v for k, v in members.items() if v is not None})
            process.assert_not_called()

    def test_filetype_replay_stage_requires_physical_work_marker_and_original_bytes(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve(strict=True)
        work, marker = root / "work", root / "cue.mod"
        work.mkdir()
        members = self.members["reviewed"]
        for name, content in members.items():
            dest = work / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
        spec = pilot.FiletypeReplayOperand.EXPORT_ABSOLUTE_FILE.value
        with self.assertRaisesRegex(ValueError, "empty parent cue.mod marker"):
            pilot.filetype_replay_args(root, work, spec, members)
        marker.mkdir()
        (marker / "module.cue").touch()
        with self.assertRaisesRegex(ValueError, "empty parent cue.mod marker"):
            pilot.filetype_replay_args(root, work, spec, members)
        (marker / "module.cue").unlink()
        with self.assertRaisesRegex(ValueError, "physical WORK cwd"):
            pilot.filetype_replay_args(root, work / "somepkg", spec, members)
        self.assertEqual(pilot.filetype_replay_args(root, work, spec, members),
                         ["export", str(work / "somefile.cue")])
        (work / "somefile.cue").write_bytes(b"a: 6\n")
        with self.assertRaisesRegex(ValueError, "staged member differs: somefile.cue"):
            pilot.filetype_replay_args(root, work, spec, members)

    def test_filetype_replay_controls_and_candidate_contracts(self):
        operands = pilot.FiletypeReplayOperand
        work = "/fixed/work"
        go = b"./somefile is a file and not a package directory\n"
        native = b"cuestacean: expected a directory and relative target: /fixed/work/somefile\n"
        go_lookup = b'standard library import path "somefile" cannot be imported as a CUE package\n'
        native_refusal = b"cuestacean: input must be an explicit .cue/.json file or - for stdin\n"
        relative = {"reviewed": (1, b"", go), "candidate": (1, b"", go), "native": (1, b"", native)}
        bare = {"reviewed": (1, b"", go_lookup), "candidate": (1, b"", go_lookup), "native": (1, b"", native_refusal)}
        exports = {"reviewed": (0, self.golden, b""), "candidate": (0, self.golden, b""),
                   "native": (0, b'{"a":5}\n', b"")}
        archives = pilot.prepare_filetypes()
        for operand, valid, role, invalid, expected in (
            (operands.REJECT_RELATIVE_FILE_AS_PACKAGE, relative, "native", (1, b"", native.replace(b"/fixed", b"/else")), "mismatch"),
            (operands.REJECT_RELATIVE_FILE_AS_PACKAGE, relative, "reviewed", (1, b"", native), "mismatch"),
            (operands.REJECT_RELATIVE_FILE_AS_PACKAGE, relative, "candidate", (1, b"", go[:-1]), "mismatch"),
            (operands.REJECT_RELATIVE_FILE_AS_PACKAGE, relative, "candidate", (1, b"{}", go), "mismatch"),
            (operands.REJECT_BARE_EXTENSIONLESS, bare, "native", (0, b'{"a":5}\n', b""), "mismatch"),
            (operands.REJECT_BARE_EXTENSIONLESS, bare, "native", (1, b"", b"missing file\n"), "mismatch"),
            (operands.REJECT_BARE_EXTENSIONLESS, bare, "candidate", (1, b"", go), "mismatch"),
            (operands.EXPORT_PACKAGE, exports, "reviewed", (0, b'{"a":5}\n', b""), "mismatch"),
            (operands.EXPORT_PACKAGE, exports, "candidate", (0, self.golden + b"\n", b""), "mismatch"),
            (operands.EXPORT_ABSOLUTE_FILE, exports, "native", (0, b'{"a":5,"a":5}\n', b""), "mismatch"),
            (operands.EXPORT_ABSOLUTE_FILE, exports, "native", (0, b'{"a":6}\n', b""), "mismatch"),
            (operands.EXPORT_FILE, exports, "native", (0, b'{"a":5}\n', b"warning\n"), "mismatch"),
            (operands.EXPORT_FILE, exports, "reviewed", (None, b"", b""), "timeout"),
            (operands.EXPORT_FILE, exports, "native", (-9, b"", b""), "error"),
            (operands.EXPORT_FILE, exports, "candidate", OSError("setup failed"), "error"),
        ):
            def invoke(selected, _):
                if selected != role:
                    return work, valid[selected]
                if isinstance(invalid, OSError):
                    raise invalid
                return work, invalid

            probe = pilot.FiletypeReplayProbe(operand, archives)
            out = io.StringIO()
            with (self.subTest(operand=operand, role=role, invalid=invalid),
                  patch.object(pilot, "verify_inputs", return_value={}),
                  patch.object(pilot, "prepare_cases", return_value=[probe]),
                  patch.object(pilot, "invoke_filetype_replay", side_effect=invoke) as process,
                  patch("sys.argv", ["candidate_pilot.py"]), redirect_stdout(out)):
                self.assertEqual(pilot.main(), 1)
                results = json.loads(out.getvalue())["cases"][0]["results"]
                self.assertEqual(results[role]["outcome"], expected)
                invoked = [call.args[0] for call in process.call_args_list]
                if role == "candidate":
                    self.assertEqual(invoked, ["reviewed", "native", "candidate"])
                else:
                    self.assertEqual(invoked, ["reviewed", "native"])
                    self.assertEqual(results["candidate"]["outcome"], "not-run")

    def test_absolute_rows_use_fresh_roots_and_exact_role_staging(self):
        specs = [("absolute-package", "somepkg", "${WORK}${/}somepkg"),
                 ("absolute-package-slash", "somepkg/", "${WORK}${/}somepkg${/}"),
                 ("absolute-extensionless", "somefile", "${WORK}${/}somefile")]
        calls = []

        def launch(argv, *, cwd, env, stdin, stdout, stderr, start_new_session, preexec_fn):
            (label, suffix, _), role = expected_calls[len(calls)]
            binary = pilot.TOOLS[role][0]
            source = "reviewed" if role == "native" else role
            root = cwd.parent
            self.assertEqual(cwd, root / "work")
            self.assertEqual(cwd, cwd.resolve(strict=True))
            self.assertNotIn(root, calls)
            calls.append(root)
            self.assertEqual(argv, [binary, "export", str(cwd) + "/" + suffix])
            self.assertEqual(env, {"HOME": str(root / "home"), "LANG": "C", "PATH": "", "CUE_REGISTRY": "none",
                                   "TMPDIR": str(root), "XDG_CACHE_HOME": str(root / "home/cache"),
                                   "XDG_CONFIG_HOME": str(root / "home/config")})
            self.assertEqual(stdin, subprocess.DEVNULL)
            self.assertTrue(start_new_session)
            self.assertIs(preexec_fn, pilot.runner.limits)
            self.assertEqual(list((root / "cue.mod").iterdir()), [])
            staged = {p.relative_to(cwd).as_posix(): p.read_bytes() for p in cwd.rglob("*") if p.is_file()}
            members = dict(self.members[source])
            if label == "absolute-extensionless":
                members["somefile"] = members["somefile.cue"]
            self.assertEqual(staged, members)
            if role == "reviewed":
                status = 1
                stderr.write(f'cannot use absolute directory "{argv[-1]}" as package path\n'.encode())
            elif role == "native":
                status = 1
                stderr.write(b"cuestacean: input must be an explicit .cue/.json file or - for stdin\n")
            elif suffix == "somefile":
                status = 1
                stderr.write(b"./somefile is a file and not a package directory\n")
            else:
                status = 0
                stdout.write(self.golden)
            def wait(*, timeout):
                self.assertEqual(timeout, 5)
                return status

            process = MagicMock()
            process.__enter__.return_value.wait.side_effect = wait
            return process

        expected_calls = [(spec, role) for spec in specs for role in ("reviewed", "native", "candidate")]
        archives = pilot.prepare_filetypes()
        probes = [pilot.AbsoluteFiletypeProbe(operand, archives) for operand in pilot.AbsoluteFiletypeOperand]
        with (patch.object(pilot, "verify_inputs", return_value={}),
              patch.object(pilot, "prepare_cases", return_value=probes), patch.object(subprocess, "Popen", launch)):
            report = pilot.report()
        self.assertEqual(report["formatVersion"], 11)
        self.assertEqual(len(calls), len(expected_calls))
        self.assertTrue(all(not root.exists() for root in calls))
        for row, (label, suffix, token) in zip(report["cases"], specs, strict=True):
            self.assertEqual((row["path"], row["case"], row["argv"]), (pilot.FILETYPES, label, ["export", token]))
            self.assertEqual(row["coverage"], "observational")
            self.assertEqual(row["archiveSha256"], dict(self.archives, native=self.archives["reviewed"]))
            self.assertEqual(row["directiveSha256"], dict(self.directives, native=self.directives["reviewed"]))
            copied = suffix == "somefile"
            self.assertEqual(row["fixtureCopy"], {"from": "somefile.cue", "to": "somefile"} if copied else None)
            self.assertEqual(row.get("goldenSha256"), None if copied else self.digest(self.golden))
            for role, result in row["results"].items():
                source = "reviewed" if role == "native" else role
                self.assertEqual(result["sourceRole"], source)
                members = dict(self.members[source])
                if copied:
                    members["somefile"] = members["somefile.cue"]
                self.assertEqual(row["memberSha256"][role], {name: self.digest(data) for name, data in members.items()})
                self.assertEqual(result["outcome"], "unsupported" if role == "native" else "pass")
                self.assertEqual((result["exitCode"], result["stdoutEmpty"]),
                                 (0, False) if role == "candidate" and not copied else (1, True))
            self.assertEqual(row["results"]["reviewed"]["diagnostic"],
                             f'cannot use absolute directory "{token}" as package path\n')
            self.assertEqual(row["results"]["native"]["diagnostic"],
                             "cuestacean: input must be an explicit .cue/.json file or - for stdin\n")
            self.assertEqual(row["results"]["candidate"]["diagnostic"],
                             "./somefile is a file and not a package directory\n" if copied else "")

    def test_absolute_launcher_rejects_unlisted_operands_and_missing_targets(self):
        archives = pilot.prepare_filetypes()
        with patch.object(subprocess, "Popen") as popen:
            for operand in ("/tmp/somefile", "../somepkg", "${WORK}${/}somefile", "somepkg"):
                probe = pilot.AbsoluteFiletypeProbe(operand, archives)
                with self.subTest(operand=operand), self.assertRaisesRegex(ValueError, "unknown absolute"):
                    pilot.invoke_absolute_filetype("reviewed", probe)
            for operand, missing in ((pilot.AbsoluteFiletypeOperand.ABSOLUTE_PACKAGE, "somepkg/somefile.cue"),
                                     (pilot.AbsoluteFiletypeOperand.ABSOLUTE_EXTENSIONLESS, "somefile")):
                probe = pilot.AbsoluteFiletypeProbe(operand, archives)
                staged = dict(probe.staged_members("reviewed"))
                del staged[missing]
                with (self.subTest(missing=missing), patch.object(pilot.AbsoluteFiletypeProbe, "staged_members",
                                                                return_value=staged),
                      self.assertRaisesRegex(ValueError, "must name its staged")):
                    pilot.invoke_absolute_filetype("reviewed", probe)
            popen.assert_not_called()

    def test_absolute_launcher_times_out_and_kills_its_process_group(self):
        probe = pilot.AbsoluteFiletypeProbe(pilot.AbsoluteFiletypeOperand.ABSOLUTE_PACKAGE, pilot.prepare_filetypes())
        with (patch.object(subprocess, "Popen") as popen, patch.object(pilot.os, "killpg") as kill):
            process = popen.return_value.__enter__.return_value
            process.pid = 123
            process.wait.side_effect = subprocess.TimeoutExpired("cue", 5)
            _, result = pilot.invoke_absolute_filetype("reviewed", probe)
        self.assertEqual(result, (None, b"", b""))
        process.wait.assert_called_once_with(timeout=5)
        kill.assert_called_once_with(123, pilot.signal.SIGKILL)

    def test_absolute_contract_mismatches_and_failed_controls_are_nonzero(self):
        archives = pilot.prepare_filetypes()
        native = (1, b"", b"cuestacean: input must be an explicit .cue/.json file or - for stdin\n")
        candidate_file = (1, b"", b"./somefile is a file and not a package directory\n")
        for operand in (pilot.AbsoluteFiletypeOperand.ABSOLUTE_PACKAGE_SLASH,
                        pilot.AbsoluteFiletypeOperand.ABSOLUTE_EXTENSIONLESS):
            absolute = "/tmp/probe/work/" + operand.value
            reviewed = (1, b"", f'cannot use absolute directory "{absolute}" as package path\n'.encode())
            candidate = candidate_file if operand.after_copy else (0, self.golden, b"")
            defaults = {"reviewed": reviewed, "native": native, "candidate": candidate}
            alterations = [
                ("reviewed", (1, b"", reviewed[2].replace(b"/probe/", b"/other/")), "mismatch"),
                ("reviewed", (1, b"unexpected\n", reviewed[2]), "mismatch"),
                ("reviewed", (1, b"", b"no encoding specified for file\n"), "mismatch"),
                ("native", (1, b"", native[2][:-1]), "mismatch"),
                ("native", (1, b"", b"cuestacean: no such file or directory\n"), "mismatch"),
                ("native", (0, self.golden, b""), "mismatch"),
                ("native", (None, b"", b""), "timeout"),
                ("native", (-9, b"", b""), "error"),
                ("native", OSError("setup failed"), "error"),
                ("candidate", reviewed, "mismatch"),
            ]
            if operand.after_copy:
                alterations += [("candidate", (1, b"", candidate_file[2].replace(b"./somefile", b"somefile")),
                                 "mismatch"), ("candidate", (1, b"{}\n", candidate_file[2]), "mismatch")]
            else:
                alterations += [("reviewed", (1, b"", reviewed[2].replace(b'somepkg/"', b'somepkg"')), "mismatch"),
                                ("candidate", (0, b'{"a":5}\n', b""), "mismatch"),
                                ("candidate", (0, self.golden, b"warning\n"), "mismatch")]
            for role, altered, expected in alterations:
                def invoke(run_role, _):
                    result = altered if run_role == role else defaults[run_role]
                    if isinstance(result, Exception):
                        raise result
                    return absolute, result

                probe = pilot.AbsoluteFiletypeProbe(operand, archives)
                out = io.StringIO()
                with (self.subTest(operand=operand, role=role, result=altered),
                      patch.object(pilot, "verify_inputs", return_value={}),
                      patch.object(pilot, "prepare_cases", return_value=[probe]),
                      patch.object(pilot, "invoke_absolute_filetype", side_effect=invoke) as process,
                      patch("sys.argv", ["candidate_pilot.py"]), redirect_stdout(out)):
                    self.assertEqual(pilot.main(), 1)
                self.assertNotIn("/tmp/probe", out.getvalue())
                results = json.loads(out.getvalue())["cases"][0]["results"]
                self.assertEqual(results[role]["outcome"], expected)
                self.assertNotIn("diagnostic", results[role])
                if role != "candidate":
                    self.assertEqual(results["candidate"]["outcome"], "not-run")
                    self.assertEqual([call.args[0] for call in process.call_args_list], ["reviewed", "native"])


    @staticmethod
    def nested_diagnostic(role, target, relative):
        if role == "candidate":
            return b'cannot determine import path for "./../somepkg" (dir outside of root)\n'
        if relative:
            return f"cuestacean: target outside module: {target}\n".encode()
        return b"cuestacean: input must be an explicit .cue/.json file or - for stdin\n"

    def test_nested_rows_stage_candidate_post_copy_state_at_original_cwd(self):
        archives = pilot.prepare_filetypes()
        members = {**self.members["candidate"], "somefile": self.members["candidate"]["somefile.cue"]}
        roots = []

        def launch(argv, *, cwd, env, stdin, stdout, stderr, start_new_session, preexec_fn):
            relative = len(roots) < 2
            role = ("candidate", "native")[len(roots) % 2]
            work = cwd.parent
            root = work.parent
            self.assertEqual(cwd, root / "work/nested")
            self.assertEqual(cwd, cwd.resolve(strict=True))
            self.assertNotIn(root, roots)
            roots.append(root)
            operand = "./../somepkg" if relative else str(work / "somepkg")
            self.assertEqual(argv, [pilot.TOOLS[role][0], "export", operand])
            self.assertEqual({p.relative_to(work).as_posix(): p.read_bytes() for p in work.rglob("*") if p.is_file()},
                             members)
            self.assertEqual(list((root / "cue.mod").iterdir()), [])
            self.assertEqual((env["HOME"], env["PATH"], env["CUE_REGISTRY"]), (str(root / "home"), "", "none"))
            self.assertEqual(stdin, subprocess.DEVNULL)
            self.assertTrue(start_new_session)
            self.assertIs(preexec_fn, pilot.runner.limits)
            stderr.write(self.nested_diagnostic(role, str(work / "somepkg"), relative))
            process = MagicMock()
            process.__enter__.return_value.wait.return_value = 1
            return process

        specs = (("relative", "./../somepkg", "outside-module"),
                 ("absolute", "${WORK}${/}somepkg", "absolute-operand-unsupported"))
        with patch.object(subprocess, "Popen", launch):
            rows = [pilot.nested_filetype_row(pilot.NestedFiletypeProbe(op, archives), True)
                    for op in pilot.NestedFiletypeOperand]
        self.assertEqual(len(roots), 4)
        self.assertTrue(all(not root.exists() for root in roots))
        for row, (name, arg, classification) in zip(rows, specs, strict=True):
            self.assertEqual((row["case"], row["argv"], row["cwd"]), (f"nested-module-{name}", ["export", arg], "nested"))
            self.assertEqual((row["coverage"], row["setupControl"]), ("candidate-only", "absolute-package"))
            self.assertEqual(row["archiveSha256"], self.archives)
            self.assertEqual(row["directiveSha256"], self.directives)
            self.assertEqual(row["memberSha256"], {"candidate": {k: self.digest(v) for k, v in members.items()}})
            self.assertEqual(row["fixtureCopy"], {"from": "somefile.cue", "to": "somefile"})
            results = row["results"]
            self.assertEqual(results["reviewed"]["outcome"], "not-applicable")
            self.assertNotIn("exitCode", results["reviewed"])
            self.assertEqual(results["candidate"]["outcome"], "pass")
            self.assertEqual(results["native"]["outcome"], "observed")
            self.assertEqual(results["native"]["classification"], classification)
            for role in ("candidate", "native"):
                result = results[role]
                self.assertEqual((result["sourceRole"], result["exitCode"], result["stdoutEmpty"]), ("candidate", 1, True))
                self.assertEqual(result["diagnostic"],
                                 self.nested_diagnostic(role, "${WORK}${/}somepkg", name == "relative").decode())

    def test_nested_launcher_rejects_unlisted_role_operand_state_and_cwd(self):
        archives = pilot.prepare_filetypes()
        relative = pilot.NestedFiletypeOperand.RELATIVE
        probe = pilot.NestedFiletypeProbe(relative, archives)
        with patch.object(subprocess, "Popen") as popen:
            for role, operand in (("reviewed", relative), ("native", "./../somepkg"),
                                  ("candidate", pilot.AbsoluteFiletypeOperand.ABSOLUTE_PACKAGE)):
                with self.subTest(role=role, operand=operand), self.assertRaisesRegex(ValueError, "role or operand"):
                    pilot.invoke_nested_filetype(role, pilot.NestedFiletypeProbe(operand, archives))
            swapped = pilot.NestedFiletypeProbe(relative, {**archives, "candidate": archives["reviewed"]})
            with self.assertRaisesRegex(ValueError, "exact post-copy members"):
                pilot.invoke_nested_filetype("native", swapped)
            for missing in ("cue.mod/module.cue", "nested/cue.mod/module.cue", "nested/x.cue", "somepkg/somefile.cue",
                            "somefile"):
                staged = probe.staged_members()
                del staged[missing]
                with (self.subTest(missing=missing), patch.object(pilot.NestedFiletypeProbe, "staged_members",
                                                                return_value=staged),
                      self.assertRaisesRegex(ValueError, "nested filetype fixture")):
                    pilot.invoke_nested_filetype("candidate", probe)
            staged = {**probe.staged_members(), "somefile": b"wrong copy\n"}
            with (patch.object(pilot.NestedFiletypeProbe, "staged_members", return_value=staged),
                  self.assertRaisesRegex(ValueError, "post-copy members")):
                pilot.invoke_nested_filetype("native", probe)
            resolve = Path.resolve

            def wrong_cwd(path, *, strict):
                return path.parent if path.name == "nested" else resolve(path, strict=strict)

            with patch.object(Path, "resolve", wrong_cwd), self.assertRaisesRegex(ValueError, "physical nested cwd"):
                pilot.invoke_nested_filetype("candidate", probe)
            popen.assert_not_called()

    def test_nested_results_fail_on_unmet_control_or_nonmatching_live_result(self):
        archives = pilot.prepare_filetypes()
        control = pilot.AbsoluteFiletypeProbe(pilot.AbsoluteFiletypeOperand.ABSOLUTE_PACKAGE, archives)
        target = "/not-a-receipt/work/somepkg"
        for operand in pilot.NestedFiletypeOperand:
            probe = pilot.NestedFiletypeProbe(operand, archives)
            relative = operand is pilot.NestedFiletypeOperand.RELATIVE
            candidate, native = (self.nested_diagnostic(role, target, relative) for role in ("candidate", "native"))
            for role, replacement, outcome in (
                (None, None, "pass"),
                ("control", None, "not-run"),
                ("candidate", (1, b"", native), "mismatch"),
                ("native", (1, b"", candidate), "mismatch"),
                ("candidate", (1, b"", candidate.replace(b"./../", b"../")), "mismatch"),
                ("candidate", (1, b"", candidate.replace(b"somepkg", b"otherpkg")), "mismatch"),
                ("candidate", (1, b"", b"no such file or directory\n"), "mismatch"),
                ("candidate", (1, b"", candidate[:-1]), "mismatch"),
                ("candidate", (0, b"", candidate), "mismatch"),
                ("native", (1, b"", native + b"extra\n"), "mismatch"),
                ("native", (1, b"unexpected\n", native), "mismatch"),
                ("native", (0, self.golden, b""), "mismatch"),
                ("native", (1, b"", self.nested_diagnostic("native", target + "/other", True)
                            if relative else self.nested_diagnostic("native", target, True)), "mismatch"),
                ("native", (1, b"", b"cuestacean: no enclosing cue.mod/module.cue\n"), "mismatch"),
                ("native", OSError("bad cwd"), "error"),
                ("candidate", (None, b"", b""), "timeout"),
                ("native", (-9, b"", b""), "error"),
            ):
                def invoke(key, _):
                    result = replacement if key == role else (1, b"", candidate if key == "candidate" else native)
                    if isinstance(result, Exception):
                        raise result
                    return target, result

                root_row = {"path": pilot.FILETYPES, "results": {"candidate": {
                    "outcome": "mismatch" if role == "control" else "pass",
                }}}
                out = io.StringIO()
                with (self.subTest(operand=operand, role=role, outcome=outcome),
                      patch.object(pilot, "verify_inputs", return_value={}),
                      patch.object(pilot, "prepare_cases", return_value=[control, probe]),
                      patch.object(pilot, "absolute_filetype_row", return_value=root_row),
                      patch.object(pilot, "invoke_nested_filetype", side_effect=invoke) as process,
                      patch("sys.argv", ["candidate_pilot.py"]), redirect_stdout(out)):
                    self.assertEqual(pilot.main(), int(role is not None))
                results = json.loads(out.getvalue())["cases"][1]["results"]
                self.assertNotIn(target, out.getvalue())
                self.assertEqual(results["reviewed"]["outcome"], "not-applicable")
                self.assertEqual(results[role if role in ("candidate", "native") else "candidate"]["outcome"], outcome)
                if role == "control":
                    process.assert_not_called()
                    self.assertEqual(results["native"]["outcome"], "not-run")
                else:
                    self.assertEqual([call.args for call in process.call_args_list], [("candidate", probe), ("native", probe)])
                    if role:
                        self.assertNotIn("diagnostic", results[role])


class ResolvePilotTests(unittest.TestCase):
    go = b'a: conflicting values "a" and 1 (mismatched types string and int):\n    ./in.cue:1:4\n    ./in.cue:1:10\n'
    conflict = b"cuestacean: conflicting value types\n"
    attribute = b"cuestacean: source byte 13: expected LF between file fields\n"

    def setUp(self):
        temporary = self.enterContext(tempfile.TemporaryDirectory())
        roots = {role: Path(temporary) / role for role in ("reviewed", "candidate")}
        self.enterContext(patch.object(pilot, "ROOTS", roots))
        self.paths = {role: root / pilot.RESOLVE for role, root in roots.items()}
        self.preambles = {"reviewed": b"#name: correct error messages\n#evalPartial\n", "candidate": b""}
        # Mock the receipts for these synthetic inputs. Do not copy evaluator
        # goldens; deliberately use context that cannot pass the CLI contract.
        base = b'a: "b" & 2'
        self.members = {
            "reviewed": {"in.cue": base + b"\n", "out/compile": b"compile stub\n",
                         "out/eval/stats": b"old stats\n", "out/evalalpha": b"eval stub\n"},
            "candidate": {"in.cue": base + b'   @test(err,\n  contains="stub")\n',
                          "out/eval/stats": b"new stats\n", "out/errors.txt": b"harness stub\n"},
        }
        self.data = {}
        for role, path in self.paths.items():
            path.parent.mkdir(parents=True)
            self.data[role] = self.preambles[role] + b"".join(
                f"-- {name} --\n".encode() + data for name, data in self.members[role].items()
            )
            path.write_bytes(self.data[role])
        self.archives = {role: self.digest(data) for role, data in self.data.items()}
        self.directives = {role: self.digest(data) for role, data in self.preambles.items()}
        self.sources = {role: self.digest(members["in.cue"]) for role, members in self.members.items()}
        self.enterContext(patch.object(pilot, "RESOLVE_ARCHIVE_SHA256", self.archives))
        self.enterContext(patch.object(pilot, "RESOLVE_DIRECTIVE_SHA256", self.directives))
        self.enterContext(patch.object(pilot, "RESOLVE_IN_CUE_SHA256", self.sources))

    @staticmethod
    def digest(data):
        return hashlib.sha256(data).hexdigest()

    def run_report(self, results):
        out = io.StringIO()
        with (patch.object(pilot, "verify_inputs", return_value={}),
              patch.object(pilot, "prepare_cases", side_effect=lambda: [pilot.prepare_resolve()]),
              patch.object(pilot.runner, "invoke", side_effect=results) as invoke,
              patch("sys.argv", ["candidate_pilot.py"]), redirect_stdout(out)):
            status = pilot.main()
        return status, json.loads(out.getvalue())["cases"][0], [call.args for call in invoke.call_args_list]

    def test_separate_controls_and_candidate_observations_on_original_context(self):
        observations = (
            ("reviewed", "reviewed", "reviewed", "pass", self.go),
            ("native", "native", "reviewed", "pass", self.conflict),
            ("candidate", "candidate", "candidate", "pass", self.go),
            ("nativeOnCandidate", "native", "candidate", "unsupported", self.attribute),
        )
        status, row, calls = self.run_report([(1, b"", stderr) for *_, stderr in observations])
        argv = ["vet", "-c", "in.cue"]
        self.assertEqual(status, 0)
        self.assertEqual((row["path"], row["case"], row["argv"]), (pilot.RESOLVE, "in.cue:vet-concrete", argv))
        self.assertEqual(row["evaluatorComparison"], "not-compared")
        self.assertEqual(row["archiveSha256"], self.archives)
        self.assertEqual(row["directiveSha256"], self.directives)
        self.assertEqual(row["inCueSha256"], self.sources)
        self.assertEqual(calls, [(pilot.TOOLS[tool][0], argv, self.members[source])
                                 for _, tool, source, _, _ in observations])
        for label, _, source, outcome, stderr in observations:
            record = row["results"][label]
            self.assertEqual((record["sourceRole"], record["outcome"], record["diagnostic"]),
                             (source, outcome, stderr.decode("ascii")))
            self.assertEqual(record["exitCode"], 1)
            self.assertIs(record["stdoutEmpty"], True)

    def test_archive_directive_source_and_context_drift_stop_before_launch_or_json(self):
        for role, changed, repin, diagnostic in (
            ("reviewed", self.data["candidate"], True, "reviewed resolve directives"),
            ("candidate", self.data["reviewed"], True, "candidate resolve directives"),
            ("candidate", b"\n" + self.data["candidate"], True, "candidate resolve directives"),
            ("candidate", self.data["candidate"].replace(self.members["candidate"]["in.cue"],
                                                         self.members["reviewed"]["in.cue"]),
             True, "candidate resolve in.cue digest"),
            ("reviewed", self.data["reviewed"].replace(b'"b"', b'"c"'), True, "reviewed resolve in.cue digest"),
            ("candidate", self.data["candidate"].replace(b"-- out/errors.txt --\nharness stub\n", b""),
             True, "candidate resolve members"),
            ("reviewed", self.data["reviewed"] + b"-- unexpected.cue --\n", True, "reviewed resolve members"),
            ("candidate", self.data["candidate"].replace(b"harness stub", b"altered"),
             False, "candidate resolve archive digest"),
        ):
            with self.subTest(role=role, diagnostic=diagnostic):
                self.paths[role].write_bytes(changed)
                updated = {role: self.digest(changed)} if repin else {}
                out, err = io.StringIO(), io.StringIO()
                try:
                    with (patch.dict(self.archives, updated), patch.object(pilot, "verify_inputs"),
                          patch.object(pilot, "prepare_cases", side_effect=lambda: [pilot.prepare_resolve()]),
                          patch.object(pilot.runner, "invoke") as invoke, patch("sys.argv", ["candidate_pilot.py"]),
                          redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as exit_status):
                        pilot.main()
                    self.assertEqual(exit_status.exception.code, 1)
                    self.assertEqual(out.getvalue(), "")
                    self.assertRegex(err.getvalue(), diagnostic)
                    invoke.assert_not_called()
                finally:
                    self.paths[role].write_bytes(self.data[role])

    def test_failed_reviewed_control_skips_both_candidate_source_runs(self):
        for controls, role, outcome in (
            ((OSError("no such file"), (1, b"", self.conflict)), "reviewed", "error"),
            (((1, b"", self.go), (1, b"", self.attribute)), "native", "mismatch"),
        ):
            with self.subTest(role=role):
                status, row, calls = self.run_report(controls)
                self.assertEqual(status, 1)
                self.assertEqual(len(calls), 2)
                self.assertEqual(row["results"][role]["outcome"], outcome)
                for label in ("candidate", "nativeOnCandidate"):
                    self.assertEqual(row["results"][label]["outcome"], "not-run")

    def test_candidate_needs_exact_live_diagnostics_not_any_rejection(self):
        for role, result, outcome in (
            ("candidate", (1, b"", self.attribute), "mismatch"),
            ("candidate", (1, b"", b"[eval] " + self.go), "mismatch"),
            ("candidate", (1, b"", self.go.replace(b":1:10", b":1:11")), "mismatch"),
            ("candidate", (1, b"", self.go[:-1]), "mismatch"),
            ("candidate", (1, b"unexpected\n", self.go), "mismatch"),
            ("candidate", (0, b"", self.go), "mismatch"),
            ("nativeOnCandidate", (1, b"", self.conflict), "mismatch"),
            ("nativeOnCandidate", (1, b"", self.attribute.replace(b"13", b"12")), "mismatch"),
            ("nativeOnCandidate", (1, b"", self.attribute + b"warning\n"), "mismatch"),
            ("nativeOnCandidate", (1, b"", b"no such file or directory\n"), "mismatch"),
            ("nativeOnCandidate", (None, b"", b""), "timeout"),
            ("nativeOnCandidate", (-9, b"", b""), "error"),
            ("nativeOnCandidate", OSError("fixture setup failed"), "error"),
        ):
            with self.subTest(role=role, result=result):
                results = [(1, b"", self.go), (1, b"", self.conflict), (1, b"", self.go), (1, b"", self.attribute)]
                results[2 if role == "candidate" else 3] = result
                status, row, calls = self.run_report(results)
                self.assertEqual(len(calls), 4)
                self.assertEqual(status, 1)
                self.assertEqual(row["results"][role]["outcome"], outcome)
                self.assertNotIn("diagnostic", row["results"][role])

    def test_required_runner_still_rejects_candidate_preamble_before_launch(self):
        with patch.object(pilot.runner, "invoke") as invoke:
            rows = list(pilot.runner.cases(pilot.RESOLVE, self.paths["candidate"], "native", "oracle"))
        self.assertEqual([(case, result[0]) for case, _, result in rows], [("in.cue:vet-concrete", "error")])
        invoke.assert_not_called()


class ArchiveGapPilotTests(unittest.TestCase):
    # Exact small archive bytes from the pinned Go CUE sources (Apache-2.0).
    # CLI calls are mocked; a mutated archive is never staged for a CLI.
    dotfile = (
        b'exec cue export ./.foo\ncmp stdout stdout.golden\n\n'
        b'-- .foo/x.cue --\npackage foo\n\nx: 1\n\n-- stdout.golden --\n{\n    "x": 1\n}\n'
    )
    issue425 = (
        b"exec cue vet list.cue list.json\n\ncmp stdout expect-stdout\n\n"
        b"-- list.cue --\n[]\n\n-- list.json --\n[]\n\n-- expect-stdout --\n"
    )
    dot_source = b"package foo\n\nx: 1\n\n"
    dot_golden = b'{\n    "x": 1\n}\n'
    dot_success = (0, dot_golden, b"")
    dot_refusal = (1, b"", b"cuestacean: no enclosing cue.mod/module.cue\n")
    roles = ("reviewed", "native", "candidate")
    members = {"list.cue": b"[]\n\n", "list.json": b"[]\n\n", "expect-stdout": b""}
    silence = (0, b"", b"")
    refusal = (1, b"", b"cuestacean: invalid vet schema: source byte 0: ordinary file fields required\n")

    def setUp(self):
        temporary = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.roots = {role: temporary / role for role in ("reviewed", "candidate")}
        self.enterContext(patch.object(pilot, "ROOTS", self.roots))
        for root in self.roots.values():
            for path, data in ((pilot.DOTFILE, self.dotfile), (pilot.ISSUE425, self.issue425)):
                fixture = root / path
                fixture.parent.mkdir(parents=True, exist_ok=True)
                fixture.write_bytes(data)
        self.enterContext(patch.object(pilot, "verify_inputs", return_value={}))
        self.enterContext(patch.object(pilot, "prepare_cases", side_effect=pilot.prepare_archive_gaps))
        self.enterContext(patch("sys.argv", ["candidate_pilot.py"]))

    def run_report(self, results, dot_results=None):
        out = io.StringIO()
        if dot_results is None:
            dot_results = [self.dot_success, self.dot_refusal, self.dot_success]
        with (patch.object(pilot.runner, "invoke", side_effect=results) as invoke,
              patch.object(pilot, "invoke_dotfile", side_effect=dot_results) as dot, redirect_stdout(out)):
            status = pilot.main()
        self.assertEqual([call.args[0] for call in dot.call_args_list], list(self.roles))
        return status, json.loads(out.getvalue())["cases"], [call.args for call in invoke.call_args_list]

    def assert_preflight_rejection(self, diagnostic):
        out, err = io.StringIO(), io.StringIO()
        with (patch.object(pilot.runner, "invoke") as invoke, patch.object(pilot, "invoke_dotfile") as dot,
              redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as exit_status):
            pilot.main()
        self.assertEqual(exit_status.exception.code, 1)
        self.assertEqual(out.getvalue(), "")
        self.assertRegex(err.getvalue(), diagnostic)
        invoke.assert_not_called()
        dot.assert_not_called()

    def test_dotfile_and_original_list_vet_have_separate_observations(self):
        status, (dotfile, vet), calls = self.run_report([self.silence, self.refusal, self.silence])
        self.assertEqual(status, 0)
        self.assertEqual((dotfile["path"], dotfile["case"], dotfile["argv"], dotfile["coverage"]),
                         (pilot.DOTFILE, "export-dot-directory", ["export", "./.foo"], "observational"))
        self.assertEqual((dotfile["cwd"], dotfile["parentModuleMarker"]), (".", "../cue.mod/"))
        self.assertEqual(dotfile["goldenSha256"], hashlib.sha256(self.dot_golden).hexdigest())
        for role, result in dotfile["results"].items():
            native = role == "native"
            self.assertEqual(result["sourceRole"], "reviewed" if native else role)
            self.assertEqual(result["outcome"], "unsupported" if native else "pass")
            self.assertEqual((result["exitCode"], result["stdoutEmpty"]), (int(native), native))
            self.assertEqual(result["diagnostic"], self.dot_refusal[2].decode("ascii") if native else "")
        argv = ["vet", "list.cue", "list.json"]
        self.assertEqual((vet["path"], vet["argv"], vet["coverage"]), (pilot.ISSUE425, argv, "observational"))
        self.assertEqual(calls, [(pilot.TOOLS[role][0], argv, self.members)
                                 for role in ("reviewed", "native", "candidate")])
        for row, raw, members in (
            (dotfile, self.dotfile, {".foo/x.cue": self.dot_source, "stdout.golden": self.dot_golden}),
            (vet, self.issue425, self.members),
        ):
            self.assertEqual(row["archiveSha256"], dict.fromkeys(pilot.TOOLS, hashlib.sha256(raw).hexdigest()))
            directives = hashlib.sha256(raw.split(b"-- ", 1)[0]).hexdigest()
            self.assertEqual(row["directiveSha256"], dict.fromkeys(pilot.TOOLS, directives))
            self.assertEqual(row["memberSha256"], dict.fromkeys(pilot.TOOLS, {
                name: hashlib.sha256(data).hexdigest() for name, data in members.items()
            }))
        for role in pilot.TOOLS:
            result = vet["results"][role]
            native = role == "native"
            self.assertEqual(result["sourceRole"], "reviewed" if native else role)
            self.assertEqual(result["outcome"], "unsupported" if native else "pass")
            self.assertEqual(result["exitCode"], int(native))
            self.assertIs(result["stdoutEmpty"], True)
            self.assertEqual(result["diagnostic"], self.refusal[2].decode("ascii") if native else "")

    def test_dotfile_launches_bounded_argv_from_physical_work_with_parent_marker(self):
        dotfile, _ = pilot.prepare_archive_gaps()
        seen = []

        def launch(argv, *, cwd, env, stdin, stdout, stderr, start_new_session, preexec_fn):
            role = self.roles[len(seen)]
            root = cwd.parent
            self.assertNotIn(root, seen)
            seen.append(root)
            self.assertEqual(argv, [pilot.TOOLS[role][0], "export", "./.foo"])
            self.assertEqual(cwd, root / "work")
            self.assertEqual(cwd.resolve(strict=True), cwd)
            self.assertEqual({p.name for p in root.iterdir()}, {"work", "home", "cue.mod"})
            self.assertEqual(list((root / "cue.mod").iterdir()), [])
            self.assertEqual({p.relative_to(cwd).as_posix() for p in cwd.rglob("*")},
                             {".foo", ".foo/x.cue", "stdout.golden"})
            self.assertEqual((cwd / ".foo/x.cue").read_bytes(), self.dot_source)
            self.assertEqual((cwd / "stdout.golden").read_bytes(), self.dot_golden)
            self.assertEqual((env["HOME"], env["PATH"], env["CUE_REGISTRY"]), (str(root / "home"), "", "none"))
            self.assertEqual(stdin, subprocess.DEVNULL)
            self.assertTrue(start_new_session)
            self.assertIs(preexec_fn, pilot.runner.limits)
            status, out, err = self.dot_refusal if role == "native" else self.dot_success
            stdout.write(out)
            stderr.write(err)
            process = MagicMock()
            process.__enter__.return_value.wait.return_value = status
            return process

        with patch.object(subprocess, "Popen", launch):
            self.assertEqual(pilot.archive_gap_row(dotfile)["coverage"], "observational")
        self.assertEqual(len(seen), 3)
        self.assertTrue(all(not root.exists() for root in seen))

    def test_dotfile_rejects_member_and_operand_drift_before_launch(self):
        dotfile, vet = pilot.prepare_archive_gaps()
        members = dotfile.archives["reviewed"].members
        with patch.object(subprocess, "Popen") as launch:
            for changed in ({"stdout.golden": self.dot_golden}, {**members, ".foo/x.cue": b"x: 1\n"},
                            {**members, "stdout.golden": b'{"x":1}\n'}, {**members, "cue.mod/module.cue": b""}):
                with (self.subTest(changed=changed), patch.dict(members, changed, clear=True),
                      self.assertRaisesRegex(ValueError, "exact archived members")):
                    pilot.invoke_dotfile("reviewed", dotfile)
            for operand in ("./.foo", "./.foo/x.cue", "/tmp/.foo"):
                with self.subTest(operand=operand), self.assertRaisesRegex(ValueError, "unknown pilot export operand"):
                    pilot._invoke_export("reviewed", operand, members)
            for role, probe in (("other", dotfile), ("reviewed", vet)):
                with self.assertRaisesRegex(ValueError, "unknown dotfile role or archive"):
                    pilot.invoke_dotfile(role, probe)
            launch.assert_not_called()

    def test_dotfile_rejects_wrong_cwd_missing_or_populated_marker_and_staged_drift(self):
        dotfile, _ = pilot.prepare_archive_gaps()
        resolve, mkdir, write_bytes = Path.resolve, Path.mkdir, Path.write_bytes

        def wrong_cwd(path, *, strict):
            return path.parent if path.name == "work" else resolve(path, strict=strict)

        def marker_drift(path, *args, **kwargs):
            if path.name != "cue.mod":
                return mkdir(path, *args, **kwargs)
            if populated:
                mkdir(path, *args, **kwargs)
                write_bytes(path / "unexpected", b"")

        def staged_drift(path, data):
            if path.name != "x.cue":
                return write_bytes(path, data)
            if not omit_source:
                return write_bytes(path, data.rstrip())
            return 0

        with patch.object(subprocess, "Popen") as launch:
            with (patch.object(Path, "resolve", wrong_cwd), self.assertRaisesRegex(ValueError, "physical WORK")):
                pilot.invoke_dotfile("reviewed", dotfile)
            for populated in (False, True):
                with (self.subTest(populated=populated), patch.object(Path, "mkdir", marker_drift),
                      self.assertRaisesRegex(ValueError, "only the empty parent cue.mod")):
                    pilot.invoke_dotfile("candidate", dotfile)
            for omit_source, diagnostic in ((True, "exact WORK member tree"),
                                            (False, r"staged member differs: \.foo/x\.cue")):
                with (self.subTest(omit_source=omit_source), patch.object(Path, "write_bytes", staged_drift),
                      self.assertRaisesRegex(ValueError, diagnostic)):
                    pilot.invoke_dotfile("native", dotfile)
            launch.assert_not_called()

    def test_dotfile_only_exact_both_go_success_and_native_refusal_count(self):
        for role, result, outcome in (
            ("reviewed", (1, b"", b"no CUE files in ./.foo\n"), "mismatch"),
            ("reviewed", (0, b'{"x":1}\n', b""), "mismatch"),
            ("reviewed", (None, b"", b""), "timeout"),
            ("candidate", (0, self.dot_golden, b"warning\n"), "mismatch"),
            ("candidate", (0, self.dot_golden[:-1], b""), "mismatch"),
            ("candidate", self.dot_refusal, "mismatch"),
            ("candidate", (-9, b"", b""), "error"),
            ("native", OSError("setup failed"), "error"),
            ("native", ValueError("invalid staging"), "error"),
            ("native", (1, b"", b"cuestacean: no CUE sources\n"), "mismatch"),
            ("native", (1, b"", self.dot_refusal[2][:-1]), "mismatch"),
            ("native", (1, b"unexpected\n", self.dot_refusal[2]), "mismatch"),
            ("native", (2, b"", self.dot_refusal[2]), "error"),
            ("native", self.dot_success, "mismatch"),
        ):
            with self.subTest(role=role, result=result):
                responses = [self.dot_success, self.dot_refusal, self.dot_success]
                responses[self.roles.index(role)] = result
                status, (row, _), _ = self.run_report([self.silence, self.refusal, self.silence], responses)
                self.assertEqual(status, 1)
                self.assertEqual(row["coverage"], "not-covered")
                self.assertEqual(row["results"][role]["outcome"], outcome)
                self.assertNotIn("diagnostic", row["results"][role])

    def test_archive_drift_is_fatal_before_report_or_launch(self):
        for path, raw, roles, before, after, diagnostic in (
            (pilot.DOTFILE, self.dotfile, ("candidate",), b"./.foo\n", b"./.foo \n", "candidate gap directives"),
            (pilot.DOTFILE, self.dotfile, ("reviewed",), b"-- stdout.golden --", b"-- other --", "reviewed gap members"),
            (pilot.DOTFILE, self.dotfile, ("candidate",), b"-- .foo/x.cue --\n", b"-- .foo/x.cue --\r\n",
             "gap archive is not byte-identical"),
            (pilot.DOTFILE, self.dotfile, ("reviewed", "candidate"), b"package foo", b"package other",
             "reviewed gap archive digest"),
            (pilot.DOTFILE, self.dotfile, ("reviewed", "candidate"), b'"x": 1', b'"x": 2',
             "reviewed gap archive digest"),
            (pilot.ISSUE425, self.issue425, ("candidate",), b"-- list.json --", b"-- list.data --", "candidate gap members"),
            (pilot.ISSUE425, self.issue425, ("reviewed",), b"-- expect-stdout --\n", b"-- expect-stdout --\n\n",
             "nonempty reviewed vet golden"),
            (pilot.ISSUE425, self.issue425, ("reviewed", "candidate"), b"[]", b"value: []", "reviewed gap archive digest"),
        ):
            with self.subTest(path=path, diagnostic=diagnostic):
                for role in roles:
                    (self.roots[role] / path).write_bytes(raw.replace(before, after, 1))
                try:
                    self.assert_preflight_rejection(diagnostic)
                finally:
                    for role in roles:
                        (self.roots[role] / path).write_bytes(raw)

    def test_ambient_module_is_not_allowed(self):
        # Simulate detection without creating a cue.mod anywhere.
        with patch.object(pilot.os.path, "lexists", return_value=True):
            self.assert_preflight_rejection("ambient cue.mod")

    def test_refusals_never_substitute_for_go_success_or_native_admission_check(self):
        for role, result, outcome in (
            ("reviewed", self.refusal, "mismatch"),
            ("native", self.silence, "mismatch"),
            ("native", (1, b"", b"cuestacean: invalid vet schema: source byte 0: unexpected token\n"), "mismatch"),
            ("native", (1, b"", b"cuestacean: vet setup: cannot read schema\n"), "mismatch"),
            ("native", (1, b"", b"cuestacean: unsupported vet data: object root required\n"), "mismatch"),
            ("native", (1, b"", self.refusal[2][:-1]), "mismatch"),
            ("native", (1, b"", self.refusal[2] + b"warning\n"), "mismatch"),
            ("native", (1, b"unexpected output", self.refusal[2]), "mismatch"),
            ("native", (2, b"", self.refusal[2]), "error"),
            ("native", OSError("fixture setup failed"), "error"),
            ("reviewed", (None, b"", b""), "timeout"),
            ("candidate", self.refusal, "mismatch"),
            ("candidate", (0, b"\n", b""), "mismatch"),
            ("candidate", (0, b"", b"unexpected warning\n"), "mismatch"),
            ("candidate", (-9, b"", b""), "error"),
        ):
            with self.subTest(role=role, result=result):
                roles = ("reviewed", "native", "candidate")
                responses = [self.silence, self.refusal, self.silence]
                responses[roles.index(role)] = result
                status, (_, row), calls = self.run_report(responses)
                self.assertEqual(status, 1)
                self.assertEqual(row["results"][role]["outcome"], outcome)
                self.assertNotIn("diagnostic", row["results"][role])
                self.assertEqual([args[0] for args in calls], [pilot.TOOLS[key][0]
                                 for key in (roles if role == "candidate" else roles[:2])])
                if role != "candidate":
                    self.assertEqual(row["results"]["candidate"]["outcome"], "not-run")

    def test_required_runner_retains_archive_level_unsupported_without_cli(self):
        with patch.object(pilot.runner, "invoke") as invoke:
            for path in (pilot.DOTFILE, pilot.ISSUE425):
                for root in self.roots.values():
                    rows = list(pilot.runner.cases(path, root / path, "native", "oracle"))
                    self.assertEqual([(case, result[0]) for case, _, result in rows], [("archive", "unsupported")])
        invoke.assert_not_called()


if __name__ == "__main__":
    unittest.main()
