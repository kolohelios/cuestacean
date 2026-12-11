"""Reconcile complete Cargo exporter survey logs by exact test identity."""

import argparse
import json
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path

ANSI = re.compile(r"\x1b\[[0-9;]*m")
TARGET = re.compile(r"\s*Running (unittests src/(?:lib|main)\.rs|tests/[\w-]+\.rs) \(target/(debug|release)/deps/[\w-]+-[0-9a-f]+\)")
COUNT = re.compile(r"running (\d+) tests?")
PROGRESS = re.compile(r"test [\w:]+ has been running for over \d+ seconds")
TEST = re.compile(r"test ([\w:]+) \.\.\. (ok|FAILED|ignored)(?:, .*)?")
SUMMARY = re.compile(r"test result: (ok|FAILED)\. (\d+) passed; (\d+) failed; (\d+) ignored; 0 measured; 0 filtered out; finished in \d+(?:\.\d+)?s")
DETAIL = re.compile(r"---- ([\w:]+) stdout ----")
PANIC = re.compile(r"thread '([\w:]+)'(?: \(\d+\))? panicked at ((?:src|tests)/[\w/-]+\.rs:\d+:\d+):")


class InvalidReceipt(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise InvalidReceipt(message)


def selected(lines, profile):
    prefix = f"SURVEY_{profile.upper()}_"
    begins = [i for i, line in enumerate(lines) if line == prefix + "BEGIN"]
    ends = [(i, line.removeprefix(prefix + "EXIT=")) for i, line in enumerate(lines)
            if line.startswith(prefix + "EXIT=")]
    require(len(begins) == len(ends) == 1, f"{profile}: need one begin and one exit marker")
    start, (stop, status) = begins[0], ends[0]
    require(start < stop and status in {"0", "101"}, f"{profile}: unexpected or misplaced Cargo exit")
    result = lines[start + 1:stop]
    require(not any(line.startswith("SURVEY_") for line in result), f"{profile}: nested profile boundary")
    return result, int(status)


def parse(text, profile):
    lines, status = selected(ANSI.sub("", text).splitlines(), profile)
    targets, sites = {}, {}
    target = detail = declared = None
    pending = False
    runner_errors = set()
    final_errors = None
    for line in lines:
        if m := TARGET.fullmatch(line):
            target, actual = m.groups()
            require(not pending and final_errors is None, f"{profile}: previous target did not finish")
            require(actual == profile and target not in targets, f"{profile}: wrong profile or repeated target {target}")
            targets[target], sites[target] = {}, {}
            pending, declared, detail = True, None, None
        elif m := COUNT.fullmatch(line):
            require(pending and declared is None, f"{profile}: misplaced test count")
            declared = int(m[1])
        elif m := TEST.fullmatch(line):
            name, outcome = m.groups()
            require(pending and declared is not None and name not in targets[target], f"{profile}: misplaced or duplicate {name}")
            targets[target][name] = outcome
        elif PROGRESS.fullmatch(line):
            require(pending and declared is not None, f"{profile}: misplaced progress report")
        elif m := DETAIL.fullmatch(line):
            detail = m[1]
            require(pending and targets[target].get(detail) == "FAILED", f"{profile}: unexpected failure detail {detail}")
        elif m := PANIC.fullmatch(line):
            name, site = m.groups()
            require(pending and detail == name and name not in sites[target], f"{profile}: misplaced or duplicate panic {name}")
            sites[target][name] = site
        elif m := SUMMARY.fullmatch(line):
            require(pending and declared is not None, f"{profile}: misplaced target summary")
            cases = targets[target]
            counts = Counter(cases.values())
            failed = {name for name, outcome in cases.items() if outcome == "FAILED"}
            require(len(cases) == declared and failed == sites[target].keys(), f"{profile}: incomplete cases or panics for {target}")
            require((m[1] == "FAILED") == bool(failed), f"{profile}: inconsistent summary status for {target}")
            require(tuple(counts[k] for k in ("ok", "FAILED", "ignored")) == tuple(map(int, m.groups()[1:])),
                    f"{profile}: inconsistent summary counts for {target}")
            pending, detail = False, None
        elif line.startswith("error: test failed, to rerun pass "):
            require(not pending and target is not None and sites[target] and target not in runner_errors,
                    f"{profile}: unexpected Cargo target failure")
            runner_errors.add(target)
        elif m := re.fullmatch(r"error: (\d+) targets? failed:", line):
            require(not pending and final_errors is None, f"{profile}: misplaced Cargo failure summary")
            final_errors = int(m[1])
        elif line.startswith(("error:", "test result:", "test ", "running ")) or line.lstrip().startswith("Running "):
            raise InvalidReceipt(f"{profile}: unrecognized Cargo/libtest record")
    require(not pending and bool(targets), f"{profile}: missing target completion")
    failed_targets = {target for target in sites if sites[target]}
    require(runner_errors == failed_targets, f"{profile}: Cargo and libtest failure targets disagree")
    require((status == 101 and final_errors == len(failed_targets) and failed_targets)
            or (status == 0 and final_errors is None and not failed_targets), f"{profile}: exit and failures disagree")
    return {"exit": status, "targets": targets, "panicSites": {t: rows for t, rows in sites.items() if rows}}


def reconcile(reviewed, candidate):
    for label, receipts in (("reviewed", reviewed), ("candidate", candidate)):
        # Ignore scheduler ordering, not test identity, outcome, or panic site.
        require(receipts["debug"] == receipts["release"], f"{label}: debug/release mismatch")
    a, b = reviewed["debug"], candidate["debug"]
    require(a["exit"] == 0, "reviewed control did not pass")
    require(a["targets"].keys() == b["targets"].keys(), "reviewed/candidate target inventories differ")
    changes = []
    for target, cases in sorted(a["targets"].items()):
        other = b["targets"][target]
        require(cases.keys() == other.keys(), f"{target}: reviewed/candidate test inventories differ")
        for name, outcome in sorted(cases.items()):
            if outcome != other[name]:
                require(outcome == "ok" and other[name] == "FAILED", f"{target}/{name}: unexpected outcome change")
                changes.append({"target": target, "test": name, "candidatePanicSite": b["panicSites"][target][name]})
    return {"reviewed": reviewed, "candidate": candidate, "changedAssertions": changes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for role in ("reviewed", "candidate"):
        for profile in ("debug", "release"):
            parser.add_argument(f"--{role}-{profile}", type=Path, required=True)
    parser.add_argument("--expect-sha256", help="require the exact normalized report digest")
    args = vars(parser.parse_args())
    try:
        receipts = [{profile: parse(args[f"{role}_{profile}"].read_text(encoding="utf-8"), profile)
                     for profile in ("debug", "release")} for role in ("reviewed", "candidate")]
        payload = json.dumps(reconcile(*receipts), indent=2, sort_keys=True) + "\n"
        expected = args["expect_sha256"]
        if expected is not None:
            require(sha256(payload.encode()).hexdigest() == expected, "normalized report digest differs")
    except (ValueError, OSError) as e:
        parser.exit(2, f"invalid exporter census receipt: {e}\n")
    print(payload, end="")


if __name__ == "__main__":
    main()
