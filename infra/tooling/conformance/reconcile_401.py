#!/usr/bin/env python3
"""Render the reviewed #401 ledger without running either adapter or any fixture."""

import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = "54d281c88e48850230b2ab4e0532067794d8935c"
BASELINE_SHA256 = "c95edf72a6be735589fd54066ad092dbd3d4dde7999a5fb0a7dbbf84f3e2f900"
PILOT_SHA256 = "1525d6f2e74cc1d3bbcfc37a5212322390a7d0f247d13af33afca2da63fd8da0"


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def load(data):
    return json.loads(data, object_pairs_hook=unique_object)


def require_keys(label, actual, expected):
    missing = sorted(set(expected) - set(actual))
    extra = sorted(set(actual) - set(expected))
    if missing or extra:
        raise ValueError(f"{label}: missing {missing}, unexpected {extra}")


def flatten(paths):
    rows = {}
    for path, cases in paths.items():
        if not cases:
            raise ValueError(f"empty case group for {path}")
        for case, value in cases.items():
            rows[path, case] = value
    return rows


def index_pilot(rows):
    index = {}
    for row in rows:
        key = row["path"], row["case"]
        if key in index:
            raise ValueError(f"duplicate pilot row {key!r}")
        index[key] = row
    return index


def pilot_evidence(row):
    return {
        "pilotCase": row["case"],
        "pilotArgv": row["argv"],
        "pilotCoverage": row.get("coverage"),
        "pilotContext": {key: row[key] for key in (
            "cwd", "fixtureCopy", "setupControl", "parentModuleMarker", "evaluatorComparison",
        ) if key in row},
        "pilotOutcomes": {role: result["outcome"] for role, result in row["results"].items()},
    }


def reconcile(baseline_data, pilot_data, review_data):
    baseline, pilot, review = map(load, (baseline_data, pilot_data, review_data))
    if baseline["adapterVersion"] != 11 or (pilot["adapterVersion"], pilot["formatVersion"]) != (11, 10):
        raise ValueError("expected required adapter v11 and its fixed format-v10 pilot")
    require_keys("review sections", review, {"required", "candidateOnly"})
    required = flatten(baseline["cases"])
    mapping = flatten(review["required"])
    candidate_only = flatten(review["candidateOnly"])
    observed = index_pilot(pilot["cases"])
    require_keys("explicit baseline rows against review", required, mapping)

    links = set(candidate_only)
    for key, entry in sorted(mapping.items()):
        require_keys(f"{key!r} review fields", entry, {"pilot", "assertion", "finding", "note"})
        target = key[0], entry["pilot"]
        if key in observed and target != key:
            raise ValueError(f"{key!r}: exact pilot ID must not be redirected")
        if entry["pilot"] is not None:
            if target in links:
                raise ValueError(f"duplicate mapping to pilot row {target!r}")
            links.add(target)
    require_keys("v10 pilot rows against review", observed, links)
    if hashlib.sha256(baseline_data).hexdigest() != BASELINE_SHA256:
        raise ValueError("required baseline SHA-256 differs from the reviewed v11 input")
    if hashlib.sha256(pilot_data).hexdigest() != PILOT_SHA256:
        raise ValueError("pilot SHA-256 differs from the fixed v10 report")

    rows = []
    for key, entry in sorted(mapping.items()):
        path, case = key
        pilot_case = entry["pilot"]
        target = observed.get((path, pilot_case))
        finding = entry["finding"]
        relation = "unmapped" if target is None else ("copied" if pilot_case == case else "renamed")
        details = {k: entry[k] for k in ("assertion", "finding", "note")}
        if entry["assertion"] not in {"unchanged", "changed", "literal-cli-adaptation",
                                      "replaced-by-inline-test", "remainder"} or not entry["note"]:
            raise ValueError(f"{key!r}: missing or invalid assertion review")
        evidence = pilot_evidence(target) if target is not None else {"pilotCase": None}
        outcome = required[key]
        if target is None:
            expected = "harness-only" if outcome == "harness-incompatible" else "untested"
            valid = finding == expected
        elif finding == "matched-cli-contract":
            # Do not upgrade a candidate result that matched its own, changed contract.
            valid = (outcome == "pass" and entry["assertion"] in ("unchanged", "literal-cli-adaptation")
                     and evidence["pilotCoverage"] is None
                     and evidence["pilotOutcomes"] == dict.fromkeys(("reviewed", "native", "candidate"), "pass"))
        else:
            valid = (evidence["pilotCoverage"] != "candidate-only"
                     and finding in {"diagnostic-drift", "behavior-drift", "observational", "different-stage"})
        if not valid:
            raise ValueError(f"{key!r}: finding incompatible with mapped evidence")
        rows.append({"path": path, "requiredCase": case, "requiredOutcome": outcome,
                     "relation": relation, **details, **evidence})

    for key, details in sorted(candidate_only.items()):
        require_keys(f"{key!r} review fields", details, {"assertion", "finding", "note"})
        evidence = pilot_evidence(observed[key])
        if (key in required or evidence["pilotCoverage"] != "candidate-only"
                or evidence["pilotOutcomes"].get("reviewed") != "not-applicable"
                or details["assertion"] != "candidate-only"
                or details["finding"] not in {"observational", "different-stage"}):
            raise ValueError(f"{key!r}: not a candidate-only observation")
        rows.append({"path": key[0], "requiredCase": None, "requiredOutcome": None,
                     "relation": "candidate-only", **details, **evidence})

    return json.dumps({
        "kind": "conformance-reconciliation-only",
        "formatVersion": 1,
        "baseCommit": BASE,
        "required": {"adapterVersion": 11, "revision": baseline["revision"], "sha256": BASELINE_SHA256},
        "pilot": {"formatVersion": 10, "inputs": pilot["inputs"], "sha256": PILOT_SHA256},
        "rows": rows,
    }, indent=2, sort_keys=True) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot", type=Path, help="existing fixed v10 report (read-only)")
    args = parser.parse_args()
    try:
        output = reconcile((HERE / "baseline.json").read_bytes(), args.pilot.read_bytes(),
                           (HERE / "reconciliation-401.json").read_bytes())
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(1, f"reconciliation: {exc}\n")
    print(output, end="")


if __name__ == "__main__":
    main()
