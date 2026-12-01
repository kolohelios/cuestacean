"""Negative controls for the conformance runner, using synthetic subprocesses."""

import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest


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
        self.assertEqual([row[2][0] for row in rows], ["error", "error", "harness-incompatible"])


if __name__ == "__main__":
    unittest.main()
