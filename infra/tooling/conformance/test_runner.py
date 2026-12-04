"""Negative controls for the conformance runner, using synthetic subprocesses."""

import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location("runner", sys.argv.pop(1))
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class RunnerTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def binary(self, name, source):
        path = self.directory / name
        path.write_text(f"#!{sys.executable}\n{source}\n", encoding="utf-8")
        path.chmod(0o700)
        return path

    def test_process_controls(self):
        good = self.binary("oracle", "print('9223372036854775807')")
        expected = runner.exact_json(b"9223372036854775807")
        for source, outcome in (
            ("print('9223372036854775807')", "pass"),
            ("print('9223372036854775806')", "mismatch"),
            ("raise SystemExit(1)", "mismatch"),
            ("import os, signal; os.kill(os.getpid(), signal.SIGKILL)", "error"),
            ("import time; time.sleep(30)", "timeout"),
        ):
            with self.subTest(source=source):
                native = self.binary("native", source)
                timeout = 0.3 if outcome == "timeout" else 5
                self.assertEqual(runner.execute(native, good, [], {}, expected, timeout=timeout)[0], outcome)
        self.assertEqual(runner.execute(good, good, [], {"a": b"", "a/b": b""}, expected)[0], "error")
        self.assertEqual(runner.execute(good, good, [], {}, runner.exact_json(b"1"))[0], "error")

    def test_negative_contract(self):
        correct = b"cuestacean: invalid JSON: trailing characters at line 2 column 1\n"
        self.assertEqual(runner.compare((1, b"", correct), None, "trailing-json", "native")[0], "pass")
        for result in ((0, b"{}", b""), (1, b"", b"missing file"), (1, b"{}", correct)):
            self.assertEqual(runner.compare(result, None, "trailing-json", "native")[0], "mismatch")

    def test_explicit_json_negative_contracts(self):
        for contract, oracle, native in (
            ("invalid-json-file", b'invalid JSON for file "somefile": invalid character \'a\' looking for beginning of value:\n',
             b"cuestacean: invalid JSON: expected value at line 1 column 1\n"),
            ("trailing-json", b'invalid JSON for file "input-none.none": invalid character \'{\' after top-level value:\n',
             b"cuestacean: invalid JSON: trailing characters at line 2 column 1\n"),
        ):
            for role, diagnostic in (("oracle", oracle), ("native", native)):
                with self.subTest(contract=contract, role=role):
                    self.assertEqual(runner.compare((1, b"", diagnostic), None, contract, role)[0], "pass")
                    for result in (
                        (0, b"", diagnostic), (1, b"{}", diagnostic),
                        (1, b"", b"missing file"), (1, b"", b"unsupported JSON: input"),
                        (1, b"", b"unsupported input format"),
                        (1, b"", b"cuestacean: invalid JSON: trailing characters at line 2 column 1\n"
                         if contract == "invalid-json-file" else
                         b"cuestacean: invalid JSON: expected value at line 1 column 1\n"),
                    ):
                        self.assertEqual(runner.compare(result, None, contract, role)[0], "mismatch")

    def test_explicit_json_archive_state(self):
        path = self.directory / "fixture.txtar"
        filetypes = (
            b"! exec cue export json: somefile.cue\nstderr 'invalid JSON for file'\n"
            b"cp somefile.cue somefile\n\n"
            b"! exec cue export json: somefile\nstderr 'invalid JSON for file'\n"
            b"-- somefile.cue --\na: 5\n-- untouched --\nretain me\n"
        )
        path.write_bytes(filetypes)
        with patch.object(runner, "execute", return_value=("pass", "matched")) as execute:
            rows = list(runner.cases(runner.CLI + "cmd_filetypes.txtar", path, None, None))
            outcomes = {row[0]: row[2][0] for row in rows}
            self.assertEqual(outcomes["reject-json-file"], "pass")
            self.assertEqual(outcomes["reject-json-extensionless"], "pass")
            self.assertEqual(execute.call_count, 2)
            first, second = execute.call_args_list
            self.assertEqual(first.args[2], ["export", "json:", "somefile.cue"])
            self.assertEqual(second.args[2], ["export", "json:", "somefile"])
            self.assertEqual(first.args[3], {"somefile.cue": b"a: 5\n", "untouched": b"retain me\n"})
            self.assertEqual(second.args[3], {**first.args[3], "somefile": b"a: 5\n"})
            self.assertEqual(first.args[5], "invalid-json-file")
        # Missing/duplicate copy or a pre-existing destination is a setup error.
        for malformed in (
            filetypes.replace(b"cp somefile.cue somefile\n", b""),
            filetypes.replace(b"cp somefile.cue somefile\n", b"cp somefile.cue somefile\n" * 2),
            filetypes + b"-- somefile --\na: 5\n",
            filetypes.replace(b"-- somefile.cue --", b"-- missing --"),
        ):
            path.write_bytes(malformed)
            with patch.object(runner, "execute", return_value=("pass", "matched")):
                rows = list(runner.cases(runner.CLI + "cmd_filetypes.txtar", path, None, None))
                outcomes = {row[0]: row[2][0] for row in rows}
                self.assertEqual(outcomes["reject-json-extensionless"], "error")
        encoding = (
            b"! exec cue export json: input-none.none\nstderr 'invalid JSON .* after top-level value'\n"
            b"-- input-none.none --\n{}\n{}\n-- untouched --\nretain me\n"
        )
        path.write_bytes(encoding)
        with patch.object(runner, "execute", return_value=("pass", "matched")) as execute:
            rows = list(runner.cases(runner.CLI + "encoding_jsonl.txtar", path, None, None))
            self.assertEqual(rows[-2][2][0], "pass")
            self.assertEqual(execute.call_args.args[2], ["export", "json:", "input-none.none"])
            self.assertEqual(execute.call_args.args[3], {"input-none.none": b"{}\n{}\n", "untouched": b"retain me\n"})
            self.assertEqual(execute.call_args.args[5], "trailing-json")
        for malformed in (
            encoding.replace(b"-- input-none.none --", b"-- missing --"),
            encoding.replace(b"json: input-none.none", b"input-none.none"),
            encoding.split(b"-- input-none.none --")[0] + encoding,
        ):
            path.write_bytes(malformed)
            with patch.object(runner, "execute") as execute:
                rows = list(runner.cases(runner.CLI + "encoding_jsonl.txtar", path, None, None))
                self.assertEqual(rows[-2][2][0], "error")
                execute.assert_not_called()

    def json_syntax_fixture(self):
        path = self.directory / "fixture.txtar"
        directives = (
            b"! exec cue export x1.json\nstderr 'x1*.json:4:3'\n\n"
            b"! exec cue export x2.json\nstderr 'x2.json:1:6'\n\n"
            b"! exec cue export x3.json\nstderr 'x3.json:1:1'\n\n"
            b"! exec cue export x4.json\nstderr 'x4.json:1:1'\n\n"
            b"! exec cue export x5.jsonl\nstderr 'x5.jsonl:8:12'\n"
        )
        members = {"x1.json": b"{,}\n", "x2.json": b'"key": 2\n', "x3.json": b"key: 3\n",
                   "x4.json": b"", "x5.jsonl": b"{}\n[]\n]\n", "nested/extra": b"retained\n"}
        data = directives + b"".join(f"-- {name} --\n".encode() + content for name, content in members.items())
        path.write_bytes(data)
        return path, data, members

    def test_json_syntax_archive_context_and_typed_argv(self):
        path, data, members = self.json_syntax_fixture()
        key = runner.CLI + "json_syntax_error.txtar"
        with patch.object(runner, "execute", return_value=("pass", "matched")) as execute:
            rows = list(runner.cases(key, path, "native", "oracle"))
            self.assertEqual([case for case, _, _ in rows], [
                "reject-missing-object-comma", "reject-trailing-colon", "reject-bare-key",
                "reject-empty-input", "reject-malformed-jsonl",
            ])
            self.assertEqual(execute.call_count, len(rows))
            for index, call in enumerate(execute.call_args_list, start=1):
                name = f"x{index}.json" + ("l" if index == 5 else "")
                self.assertEqual(call.args, ("native", "oracle", ["export", name], members))
        for malformed in (
            b"exec other-tool\n" + data,
            b"[unix] " + data,
            data.replace(b"export x4.json", b"export ./x4.json"),
            data.replace(b"stderr 'x2.json:1:6'", b"stderr 'x2.json:1:1'"),
            data.split(b"-- x1.json --", 1)[0] + data,
            data.replace(b"-- x5.jsonl --", b"-- missing --"),
        ):
            path.write_bytes(malformed)
            with patch.object(runner, "execute") as execute:
                rows = list(runner.cases(key, path, None, None))
                self.assertEqual([result[0] for _, _, result in rows], ["error"] * 5)
                execute.assert_not_called()

    def test_json_syntax_wrong_reason_never_matches(self):
        path, _, _ = self.json_syntax_fixture()
        key = runner.CLI + "json_syntax_error.txtar"
        with patch.object(runner, "execute") as execute:
            list(runner.cases(key, path, "native", "oracle"))
        gap = b"cuestacean: input must be an explicit .cue/.json file or - for stdin\n"
        for index, good_oracle, location, good_native, wrong_native, good_outcome in (
            (0, b'invalid JSON for file "/tmp/example/work/x1.json": invalid character \'"\' after object key:value pair:\n'
             b"    ./x1.json:4:3\n", b"4:3", b"cuestacean: invalid JSON: expected `,` or `}` at line 4 column 3\n",
             gap, "pass"),
            (4, b'invalid JSON for file "/tmp/example/work/x5.jsonl": invalid character \']\' looking for beginning of value:\n'
             b"    ./x5.jsonl:8:12\n", b"8:12", gap, b"cuestacean: invalid JSON: expected value at line 8 column 12\n",
             "unsupported"),
        ):
            call = execute.call_args_list[index]
            oracle = (1, b"", good_oracle)
            for native, outcome in (
                ((1, b"", good_native), good_outcome),
                ((0, b"", b""), "mismatch"),
                ((1, b"{}", good_native), "mismatch"),
                ((1, b"", b"file not found\n"), "mismatch"),
                ((1, b"", wrong_native), "mismatch"),
                ((1, b"", good_native + b"warning\n"), "mismatch"),
                ((-9, b"", b""), "error"),
                ((None, b"", b""), "timeout"),
            ):
                with self.subTest(index=index, native=native):
                    with patch.object(runner, "invoke", side_effect=[oracle, native]):
                        self.assertEqual(runner.execute(*call.args, **call.kwargs)[0], outcome)
            for wrong_oracle in (good_oracle.replace(b"./x", b"./y"), good_oracle.replace(location, b"1:1")):
                with patch.object(runner, "invoke", return_value=(1, b"", wrong_oracle)) as invoke:
                    self.assertEqual(runner.execute(*call.args, **call.kwargs)[0], "error")
                    invoke.assert_called_once()
                    self.assertEqual(invoke.call_args.args[0], "oracle")

    def missing_package_fixture(self):
        path = self.directory / "fixture.txtar"
        members = {
            "cue.mod/module.cue": b'module: "fixture.test"\n',
            "issue174/issue174.cue": b"value: 1\n",
            "expect-stderr": b"./issue174/issue174.cue: no package name\n",
            "untouched": b"keep these bytes\r\n",
        }
        script = b"! exec cue export ./issue174\ncmp stderr expect-stderr\n\n"
        data = script + b"".join(f"-- {name} --\n".encode() + content for name, content in members.items())
        path.write_bytes(data)
        return path, data, members

    def test_missing_package_context_and_typed_argv(self):
        path, data, members = self.missing_package_fixture()
        key = runner.CLI + "issue174.txtar"
        with patch.object(runner, "execute", return_value=("pass", "matched")) as execute:
            self.assertEqual(list(runner.cases(key, path, "native", "oracle")), [
                ("reject-missing-package-declaration", "upstream-assertion+live-oracle", ("pass", "matched")),
            ])
            execute.assert_called_once()
            self.assertEqual(execute.call_args.args, ("native", "oracle", ["export", "./issue174"], members))
        for malformed in (
            b"cd issue174\n" + data,
            data.replace(b"export ./issue174", b"export issue174"),
            data.replace(b"cmp stderr", b"cmp stdout"),
            data.replace(b"-- cue.mod/module.cue --", b"-- missing-module --"),
            data.replace(b"-- issue174/issue174.cue --", b"-- missing-source --"),
            data.replace(b"-- expect-stderr --", b"-- missing-golden --"),
            data.replace(members["expect-stderr"], b""),
        ):
            path.write_bytes(malformed)
            with patch.object(runner, "invoke") as invoke:
                self.assertEqual([result[0] for _, _, result in runner.cases(key, path, None, None)], ["error"])
                invoke.assert_not_called()

    def test_missing_package_requires_specific_rejections(self):
        path, _, members = self.missing_package_fixture()
        key = runner.CLI + "issue174.txtar"
        golden = members["expect-stderr"]
        oracle = (1, b"", golden)
        diagnostic = (b"cuestacean: /tmp/example/work/issue174/issue174.cue: "
                      b"package declaration at byte 0: expected package declaration\n")
        for native, outcome in (
            ((1, b"", diagnostic), "pass"),
            ((0, b"", diagnostic), "mismatch"),
            ((1, b"{}", diagnostic), "mismatch"),
            ((1, b"", b"cuestacean: no enclosing cue.mod/module.cue\n"), "mismatch"),
            ((1, b"", diagnostic.replace(b"issue174.cue", b"other.cue")), "mismatch"),
            ((1, b"", diagnostic.replace(b"byte 0", b"byte 1")), "mismatch"),
            ((1, b"", diagnostic + b"warning\n"), "mismatch"),
            ((-9, b"", b""), "error"),
            ((None, b"", b""), "timeout"),
        ):
            with self.subTest(native=native), patch.object(runner, "invoke", side_effect=[oracle, native]):
                self.assertEqual([result[0] for _, _, result in runner.cases(key, path, None, None)], [outcome])
        for wrong_oracle in ((1, b"{}", golden), (1, b"", golden + b"warning\n"),
                             (1, b"", golden.replace(b"issue174.cue", b"issue174Xcue"))):
            with self.subTest(oracle=wrong_oracle), patch.object(runner, "invoke", return_value=wrong_oracle) as invoke:
                self.assertEqual([result[0] for _, _, result in runner.cases(key, path, "native", "oracle")], ["error"])
                invoke.assert_called_once()
                self.assertEqual(invoke.call_args.args[0], "oracle")

    def test_file_operand_rejections(self):
        for contract, diagnostic in (
            ("empty-file-name", b"cuestacean: empty file name\n"),
            ("unknown-filetype", b"cuestacean: unsupported input filetype: cue+date\n"),
        ):
            self.assertEqual(runner.compare((1, b"", diagnostic), None, contract, "native")[0], "pass")
            for result in ((1, b"", b"export requires exactly one input\n"), (1, b"{}", diagnostic)):
                self.assertEqual(runner.compare(result, None, contract, "native")[0], "mismatch")

    def test_file_as_package_requires_original_copy(self):
        path = self.directory / "fixture.txtar"
        fixture = (b"cp somefile.cue somefile\n! exec cue export ./somefile\n"
                   b"stderr '\\./somefile is a file and not a package directory'\n"
                   b"-- somefile.cue --\na: 5\n-- cue.mod/module.cue --\nmodule: \"x.test\"\n")
        for data, outcome in ((fixture, "pass"), (fixture.split(b"\n", 1)[1], "error")):
            path.write_bytes(data)
            with patch.object(runner, "execute", return_value=("pass", "matched")) as execute:
                rows = {row[0]: row[2][0] for row in runner.filetype_package_cases(path, None, None)}
                self.assertEqual(rows["reject-relative-file-as-package"], outcome)
                if outcome == "pass":
                    self.assertEqual(execute.call_args.args[2], ["export", "./somefile"])
                    self.assertEqual(execute.call_args.args[3]["somefile"], b"a: 5\n")
                else:
                    execute.assert_not_called()
        result = (1, b"", b"cuestacean: no enclosing cue.mod/module.cue\n")
        self.assertEqual(runner.compare(result, None, "file-as-package", "native")[0], "mismatch")

    def test_absolute_work_operands(self):
        tool = self.binary("absolute", """
import sys
from pathlib import Path
assert sys.argv[1:3] == ['export', 'cue:']
operand = Path(sys.argv[3])
assert operand.is_absolute() and operand.parent == Path.cwd()
assert operand.name == 'somefile' and operand.read_bytes() == b'a: 5\\n'
assert sys.argv[4] == '${WORK}${/}not-allowlisted'
""")
        args = ["export", "cue:", "${WORK}${/}somefile", "${WORK}${/}not-allowlisted"]
        self.assertEqual(runner.invoke(tool, args, {"somefile": b"a: 5\n"}), (0, b"", b""))
        with self.assertRaisesRegex(ValueError, "staged file"):
            runner.invoke(tool, args, {})

    def test_concrete_vet_contracts(self):
        for result in ((0, b"{}", b""), (0, b"", b"warning"), (1, b"", b"missing file")):
            self.assertEqual(runner.compare(result, None, "silent", "native")[0], "mismatch")
        self.assertEqual(runner.compare((0, b"", b""), None, "silent", "native")[0], "pass")
        self.assertEqual(runner.compare((0, b"", b""), None, "type-conflict", "native")[0], "mismatch")
        self.assertEqual(runner.compare((1, b"", b"syntax error"), None, "type-conflict", "native")[0], "mismatch")

    def test_baseline_guards(self):
        def changes(rows, expected):
            return list(runner.baseline_diff("fixture", rows, expected))

        passing = ("export", "golden", ("pass", "matched"))
        expected = {"export": "pass"}
        self.assertEqual(changes([passing], expected), [])
        self.assertIn("observed missing", changes([], expected)[0])
        self.assertIn("duplicate case", changes([passing, passing], expected)[0])
        self.assertIn("observed unsupported", changes([
            ("export", None, ("unsupported", "known gap")),
        ], expected)[0])
        self.assertIn("expected missing", changes([passing], runner.UNADAPTED)[0])

    def test_json_and_archive_guards(self):
        self.assertNotEqual(runner.exact_json(b"true"), runner.exact_json(b"1"))
        with self.assertRaises(ValueError):
            runner.exact_json(b'{"a":1,"\\u0061":1}')
        archive = self.directory / "bad.txtar"
        archive.write_bytes(b"-- ../escape --\n")
        with self.assertRaises(ValueError):
            runner.archive(archive)
        rows = list(runner.cases(runner.CLI + "encoding_jsonl.txtar", archive, None, None))
        self.assertEqual([row[2][0] for row in rows], ["error", "error", "error", "harness-incompatible"])


if __name__ == "__main__":
    unittest.main()
