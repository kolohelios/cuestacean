"""Exercise census receipt admission independently of a full Cargo rerun."""

import runpy
import sys
import unittest
from pathlib import Path

census = runpy.run_path(str(Path(sys.argv.pop(1))))
parse = census["parse"]
reconcile = census["reconcile"]
InvalidReceipt = census["InvalidReceipt"]


def receipt(profile="debug", *, fail=False, test="authored_control", site="12:5"):
    marker = f"SURVEY_{profile.upper()}"
    header = f"\x1b[32m     Running\x1b[0m tests/control.rs (target/{profile}/deps/control-a0123)"
    start = f"{marker}_BEGIN\n{header}\nrunning 1 test\n"
    if not fail:
        return (start + f"test {test} ... ok\n"
                + "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.02s\n"
                + f"{marker}_EXIT=0\n")
    return (start + f"test {test} has been running for over 60 seconds\n"
            + f"test {test} ... FAILED\n---- {test} stdout ----\n"
            + f"thread '{test}' (43) panicked at tests/control.rs:{site}:\n"
            + "test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out; finished in 40s\n"
            + "error: test failed, to rerun pass `--test control`\nerror: 1 target failed:\n    `--test control`\n"
            + f"{marker}_EXIT=101\n")


def both(**kwargs):
    return {p: parse(receipt(p, **kwargs), p) for p in ("debug", "release")}


class CensusTests(unittest.TestCase):
    def test_exact_keys_and_panic_site(self):
        r = reconcile(both(), both(fail=True))
        self.assertEqual(r["changedAssertions"], [
            {"target": "tests/control.rs", "test": "authored_control", "candidatePanicSite": "tests/control.rs:12:5"},
        ])

    def test_complete_debug_does_not_make_partial_release_complete(self):
        combined = receipt("debug") + receipt("release").split("SURVEY_RELEASE_EXIT")[0]
        self.assertEqual(parse(combined, "debug")["exit"], 0)
        with self.assertRaisesRegex(InvalidReceipt, "exit marker"):
            parse(combined, "release")

    def test_refuses_incomplete_or_inconsistent_records(self):
        full = receipt(fail=True)
        for mutated in (
            full + "SURVEY_DEBUG_EXIT=101\n",
            full.replace("SURVEY_DEBUG_EXIT=101", "SURVEY_DEBUG_EXIT=124"),
            full.replace("SURVEY_DEBUG_EXIT=101", "SURVEY_DEBUG_EXIT=0"),
            full.replace("target/debug/", "target/release/"),
            full.replace("running 1 test", "running 2 tests"),
            full.replace("0 filtered out", "1 filtered out"),
            full.replace("1 failed;", "0 failed;"),
            full.replace("test authored_control ... FAILED", "test authored_control ... FAILED\ntest authored_control ... FAILED"),
            full.replace("test result: FAILED.", "test result: ok."),
            full.replace("panicked at tests/control.rs:12:5:", "aborted instead"),
            full.replace("error: 1 target failed:", "error: could not compile target"),
            full.replace("error: 1 target failed:", "error: 2 targets failed:"),
            full.replace("error: test failed, to rerun pass `--test control`\n", ""),
        ):
            with self.subTest(mutated=mutated), self.assertRaises(InvalidReceipt):
                parse(mutated, "debug")

    def test_refuses_inventory_changes_even_with_same_totals(self):
        candidate = both(fail=True, test="renamed")
        with self.assertRaisesRegex(InvalidReceipt, "test inventories"):
            reconcile(both(), candidate)
        with self.assertRaisesRegex(InvalidReceipt, "target inventories"):
            reconcile(both(), {p: parse(receipt(p).replace("tests/control.rs", "tests/other.rs"), p)
                               for p in ("debug", "release")})

    def test_refuses_different_debug_and_release_panic_sites(self):
        candidate = both(fail=True)
        candidate["release"] = parse(receipt("release", fail=True, site="18:5"), "release")
        with self.assertRaisesRegex(InvalidReceipt, "debug/release mismatch"):
            reconcile(both(), candidate)


if __name__ == "__main__":
    unittest.main()
