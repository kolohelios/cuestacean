"""Host-only checks for #537; --live uses the realized #532 inputs."""

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().with_name("candidate_literal.py")
spec = importlib.util.spec_from_file_location("candidate_literal", SCRIPT)
proof = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proof)
LIVE = False


class ContractTests(unittest.TestCase):
    def test_export_rejects_wrong_type_value_and_json_encoding(self):
        case = proof.CASES[0]
        for out, error in (
            (b'"hello"', "unexpected stdout bytes"),
            (b'"he\\u006clo"\n', "unexpected stdout bytes"),
            (b'"world"\n', "independent typed literal"),
            (b'["hello"]\n', "independent typed literal"),
            (b'"hello"\n"hello"\n', "not strict JSON"),
            (b'{"a":"hello","a":"hello"}\n', "not strict JSON"),
            (b'"\xff"\n', "not strict JSON"),
            (b'NaN\n', "not strict JSON"),
        ):
            with self.subTest(out=out), self.assertRaisesRegex(ValueError, error):
                proof.check(case, "native", "candidate", (0, out, b""))

    def test_vet_rejects_noise_timeout_and_abnormal_exit(self):
        for result, error in (
            ((0, b"noise\n", b""), "unexpected stdout bytes"),
            ((0, b"", b"noise\n"), "empty stderr"),
            ((1, b"", b""), "exit 0"),
            ((None, b"", b""), "timeout"),
            ((2, b"", b""), "abnormal exit"),
            ((-9, b"", b""), "abnormal exit"),
        ):
            with self.subTest(result=result), self.assertRaisesRegex(ValueError, error):
                proof.check(proof.CASES[1], "candidate", "candidate", result)

    def test_rejects_conflict_and_parse_refusal_in_each_others_role(self):
        case = proof.CASES[-1]
        for tool, source, diagnostic in (
            ("native", "reviewed", proof.NATIVE_REFUSAL),
            ("native", "candidate", proof.NATIVE_CONFLICT),
            ("candidate", "candidate", proof.NATIVE_REFUSAL),
            ("candidate", "candidate", proof.GO_CONFLICT[:-1]),
        ):
            with self.subTest(tool=tool, source=source, diagnostic=diagnostic):
                with self.assertRaisesRegex(ValueError, "exact .* diagnostic"):
                    proof.check(case, tool, source, (1, b"", diagnostic))
        with self.assertRaisesRegex(ValueError, "empty stdout"):
            proof.check(case, "candidate", "candidate", (1, b"unexpected\n", proof.GO_CONFLICT))

    def test_stop_before_native_candidate_when_a_control_does_not_match(self):
        case = proof.CASES[0]
        archives = {role: proof.pilot.Archive(role, {"in.cue": role.encode()})
                    for role in ("reviewed", "candidate")}
        good = (0, b'"hello"\n', b"")
        for i, role in enumerate(("reviewed", "nativeOnReviewed", "candidate")):
            with self.subTest(role=role), patch.object(proof.pilot.runner, "invoke") as invoke:
                invoke.side_effect = [good] * i + [(0, b'"bad"\n', b"")]
                with self.assertRaisesRegex(ValueError, rf" {role}: .*independent typed literal"):
                    proof.observe(case, archives)
                self.assertEqual(invoke.call_count, i + 1)


class LiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not LIVE:
            raise unittest.SkipTest("pass --live for the fixed #532 host inputs")
        cls.fixed_pilot, cls.fixed_ledger = proof.read_history()
        cls.archives = proof.prepare_archives()

    def scratch(self):
        temporary = tempfile.TemporaryDirectory(prefix="literal-tests-")
        self.addCleanup(temporary.cleanup)
        return Path(temporary.name).resolve(strict=True)

    def run_proof(self, parent):
        env = {**os.environ, "TMPDIR": str(parent)}
        return subprocess.run([sys.executable, "-I", "-B", SCRIPT], cwd=parent, env=env,
                              capture_output=True, timeout=300)

    def test_cli_receipt_is_byte_stable_and_has_exact_roles_and_dispositions(self):
        first, second = (self.run_proof(self.scratch()) for _ in range(2))
        for result in (first, second):
            self.assertEqual((result.returncode, result.stderr), (0, b""))
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(hashlib.sha256(first.stdout).hexdigest(),
                         "5253dd9a3f566ff0552a707efccd3eca9074a793e3cfe5819f446db0c65aa068")
        receipt = json.loads(first.stdout)
        self.assertEqual(receipt["validation"], "host-only")
        self.assertEqual([(row["path"], row["case"]) for row in receipt["cases"]], [
            ("cue/testdata/export/000.txtar", "in.cue:export"),
            ("cue/testdata/export/000.txtar", "in.cue:vet-concrete"),
            ("cue/testdata/export/003.txtar", "in.cue:export"),
            ("cue/testdata/export/003.txtar", "in.cue:vet-concrete"),
            ("cue/testdata/resolve/023_correct_error_messages.txtar", "in.cue:vet-concrete"),
        ])
        for row, stdout in zip(receipt["cases"][:4], ('"hello"\n', "", '"hello\\nworld"\n', ""), strict=True):
            self.assertEqual(row["disposition"], "matched-literal-cli-contract")
            self.assertEqual(row["historical"]["pilotSourceRoles"]["native"], "reviewed")
            for label, tool, source in (("reviewed", "reviewed", "reviewed"),
                                        ("nativeOnReviewed", "native", "reviewed"),
                                        ("candidate", "candidate", "candidate"),
                                        ("nativeOnCandidate", "native", "candidate")):
                result = row["results"][label]
                self.assertEqual((result["toolRole"], result["sourceRole"], result["outcome"],
                                  result["exitCode"], result["stdout"], result["stderr"]),
                                 (tool, source, "pass", 0, stdout, ""))
        held = receipt["cases"][-1]
        self.assertEqual(held["disposition"], "held")
        self.assertEqual(held["historical"]["ledgerFinding"], "different-stage")
        self.assertEqual(held["results"]["nativeOnCandidate"], {
            "toolRole": "native", "sourceRole": "candidate", "exitCode": 1, "stdout": "",
            "outcome": "unsupported", "phase": "early-parse-refusal",
            "stderr": "cuestacean: source byte 13: expected LF between file fields\n",
        })
        self.assertEqual(held["results"]["candidate"]["stderr"], proof.GO_CONFLICT.decode())
        self.assertEqual({row["evaluatorComparison"] for row in receipt["cases"]}, {"not-compared"})

    def test_launcher_stages_exact_physical_member_trees_in_control_order(self):
        real_popen = subprocess.Popen
        # Inspect what the reused launcher actually put on disk, at launch.
        # Check every role/case, including both candidate dump layouts.
        for case in proof.CASES:
            calls = []
            archives = self.archives[case.path]

            def inspect(argv, *, cwd, env, **kwargs):
                _, tool, source = proof.ROLES[len(calls)]
                self.assertEqual(argv, [proof.pilot.TOOLS[tool][0], *case.argv])
                self.assertEqual((cwd.resolve(strict=True), cwd.name), (cwd, "work"))
                self.assertFalse((cwd.parent / "cue.mod").exists())
                calls.append(cwd)
                expected = archives[source].members
                directories = {part.as_posix() for name in expected for part in Path(name).parents
                               if part != Path(".")}
                actual = {path.relative_to(cwd).as_posix(): path for path in cwd.rglob("*")}
                self.assertEqual(set(actual), set(expected) | directories)
                for name, path in actual.items():
                    self.assertFalse(path.is_symlink())
                    if name in expected:
                        self.assertTrue(path.is_file())
                        self.assertEqual(path.read_bytes(), expected[name])
                    else:
                        self.assertTrue(path.is_dir())
                self.assertEqual((env["HOME"], env["PATH"], env["CUE_REGISTRY"]),
                                 (str(cwd.parent / "home"), "", "none"))
                self.assertEqual(env["XDG_CACHE_HOME"], str(cwd.parent / "home" / "cache"))
                self.assertEqual(kwargs["stdin"], subprocess.DEVNULL)
                self.assertTrue(kwargs["start_new_session"])
                return real_popen(argv, cwd=cwd, env=env, **kwargs)

            with self.subTest(case=case), patch.object(subprocess, "Popen", side_effect=inspect):
                proof.observe(case, archives)
            self.assertEqual(len(set(calls)), 4)
            self.assertTrue(all(not cwd.exists() for cwd in calls))

    def test_swapped_source_and_tool_roles_fail_before_hash_or_launch(self):
        for key in ("sourceRoot", "executable"):
            inputs = copy.deepcopy(self.fixed_pilot["inputs"])
            inputs["candidate"][key], inputs["reviewed"][key] = inputs["reviewed"][key], inputs["candidate"][key]
            with self.subTest(key=key), patch.object(proof.sandbox, "run_report") as inv:
                with self.assertRaisesRegex(ValueError, "setup failed"):
                    proof.verify_inputs(inputs, self.scratch())
                inv.assert_not_called()
        inputs = copy.deepcopy(self.fixed_pilot["inputs"])
        inputs["native"]["executableSha256"] = inputs["reviewed"]["executableSha256"]
        with self.assertRaisesRegex(ValueError, "native executable digest mismatch"):
            proof.verify_inputs(inputs, self.scratch())

    def test_receipt_and_inventory_drift_stop_before_fixture_launch(self):
        parent = self.scratch()
        for receipt in proof.RECEIPTS:
            original = proof.RECEIPT_DIR / receipt
            (parent / receipt).write_bytes(original.read_bytes())
        for receipt in proof.RECEIPTS:
            path = parent / receipt
            original = path.read_bytes()
            path.write_bytes(original + b"\n")
            with self.subTest(receipt=receipt), patch.object(proof, "RECEIPT_DIR", parent):
                with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                    proof.read_history()
            path.write_bytes(original)
        for result in (ValueError("v0.18.0 source NAR mismatch"), b"{}\n"):
            with self.subTest(result=result), patch.object(proof.sandbox, "run_report") as inv, \
                    patch.object(proof.pilot.runner, "invoke") as launch:
                if isinstance(result, Exception):
                    inv.side_effect = result
                else:
                    inv.return_value = result
                with self.assertRaisesRegex(ValueError, "source NAR mismatch|recomputed inventory SHA-256 mismatch"):
                    proof.report()
                launch.assert_not_called()

    def test_archive_guard_rejects_preamble_members_and_in_cue_drift(self):
        candidate = proof.pilot.ROOTS["candidate"]
        parent = self.scratch()
        for path, guard, variants in (
            (proof.EXPORT_000, "evaluator", (
                (lambda raw: b"\n" + raw, "preamble"),
                (lambda raw: raw + b"-- out/extra --\n", "context"),
                (lambda raw: raw + b"-- in.cue --\n", "duplicate"),
                (lambda raw: raw + b"-- ../escape --\n", "escaping"),
                (lambda raw: raw.replace(b"hello", b"other", 1), "byte-identical"),
                (lambda raw: raw + b"\n", "digest"),
            )),
            (proof.RESOLVE, "resolve", (
                (lambda raw: raw.replace(b"@test", b"@fake", 1), "in.cue digest"),
                (lambda raw: raw.replace(b"-- out/errors.txt --", b"-- out/other --", 1), "members"),
                (lambda raw: raw + b"\n", "digest"),
            )),
        ):
            # Use original files for the other paths; only tamper with one archive.
            raw = (candidate / path).read_bytes()
            roots = dict(proof.pilot.ROOTS, candidate=parent)
            for item in (proof.EXPORT_000, proof.EXPORT_003, proof.RESOLVE):
                mirror = parent / item
                mirror.parent.mkdir(parents=True, exist_ok=True)
                mirror.write_bytes((candidate / item).read_bytes())
            for update, error in variants:
                (parent / path).write_bytes(update(raw))
                with self.subTest(guard=guard, error=error), patch.object(proof.pilot, "ROOTS", roots):
                    with self.assertRaisesRegex(ValueError, error):
                        proof.prepare_archives()

    def test_history_binding_rejects_missing_extra_duplicate_and_wrong_outcome(self):
        for drift in ("missing", "extra", "duplicate", "outcome"):
            altered = copy.deepcopy(self.fixed_ledger)
            rows = altered["rows"]
            row = next(row for row in rows if row["path"] == proof.EXPORT_000)
            if drift == "missing":
                rows.remove(row)
            elif drift == "extra":
                rows.append(dict(row, requiredCase="new-case"))
            elif drift == "duplicate":
                rows.append(row)
            else:
                row["pilotOutcomes"]["native"] = "unsupported"
            with self.subTest(drift=drift), self.assertRaisesRegex(ValueError, "literal ledger|duplicate|binding drift"):
                proof.bind_history(self.fixed_pilot, altered, self.archives)

    def test_ambient_module_fails_without_a_receipt(self):
        parent = self.scratch()
        (parent / "cue.mod").symlink_to("missing")
        result = self.run_proof(parent)
        self.assertEqual((result.returncode, result.stdout), (1, b""))
        self.assertIn(b"ambient cue.mod", result.stderr)


if __name__ == "__main__":
    LIVE = "--live" in sys.argv
    unittest.main(argv=[arg for arg in sys.argv if arg != "--live"], verbosity=2)
