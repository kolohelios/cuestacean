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
