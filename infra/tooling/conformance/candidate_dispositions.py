#!/usr/bin/env python3
"""Validate and render the authored #401 review using existing receipts only."""

import argparse
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))  # support Python -I
from reconcile_401 import (BASELINE_SHA256, FILETYPES, HERE, PILOT_V11_SHA256,
                           flatten, index_pilot, json_receipt, load, require_keys)

BASE = "0bb17bcb168ec69b2225b788fe3e758ceb0fdb54"
AUTHORING = HERE / "candidate-dispositions-401.json"
PILOT = "pilot-v11.json"
LEDGER = "reconciliation-v11.json"
INVENTORY = "candidate-inventory.json"
PROOFS = {"paths": "candidate-paths.json", "literal": "candidate-literal.json",
          "diagnostics": "candidate-diagnostics.json"}
HASHES = {
    "baseline.json": BASELINE_SHA256,
    "upstream-v0.16.1.json": "7989884a3e597f84dbdba943319fc7cca1371620a401adf58e4d2794b8e7e093",
    INVENTORY: "7ffafe0a0a31711ed819dc5f2d9537e375f9ad7afcda1704ca74324b00fcedf6",
    PILOT: PILOT_V11_SHA256,
    "reconciliation-v10.json": "70b83a928cf712b0d7810154c4489e4b45b83e3ade18172ff27a9d89dcc19bf9",
    LEDGER: "48df1c47c53a28346bf7e3a1364cfe54dfddb04d91570e9bfd7694de23b1967f",
    PROOFS["literal"]: "5253dd9a3f566ff0552a707efccd3eca9074a793e3cfe5819f446db0c65aa068",
    PROOFS["paths"]: "cc791cc2bed227198e5e0359ece414b9cf977511f1013994abe1e79adcaee0c2",
    PROOFS["diagnostics"]: "ff21f198265cac4aab1b35f002029e7904e9bec551a5d02c1c41b9642dff4ee6",
}
FIXED = (INVENTORY, PILOT, "reconciliation-v10.json", LEDGER)
SETUP = (FILETYPES, "native-in-module-setup")
CONTROLS = ["absolute-package", SETUP[1]]

# Compatibility guards for authored decisions, not rules for generating decisions
# or CLI expectations. Tuple: required outcome, historical finding, proof lane.
RULES = {
    "retain-cli-contract": ("pass", "matched-cli-contract", None),
    "retain-literal-cli-adaptation": ("pass", "matched-cli-contract", "literal"),
    "review-json-wrapper-drift": ("pass", "diagnostic-drift", "diagnostics"),
    "keep-jsonl-unsupported": ("unsupported", "diagnostic-drift", "diagnostics"),
    "keep-unsupported": ("unsupported", "observational", None),
    "hold-go-success-change": ("unsupported", "behavior-drift", "paths"),
    "hold-go-classification-change": ("unsupported", "diagnostic-drift", "paths"),
    "hold-resolve-conflict": ("pass", "different-stage", "literal"),
    "leave-harness-only": ("harness-incompatible", "harness-only", None),
    "observe-module-boundary": (None, "observational", "paths"),
    "observe-input-admission": (None, "different-stage", "paths"),
    "setup-control-only": (None, None, "paths"),
}


def verified_bytes(name, path):
    data = path.read_bytes()
    if sha256(data).hexdigest() != HASHES[name]:
        raise ValueError(f"{name}: SHA-256 differs from the fixed receipt")
    return data


def historical_index(ledger, section):
    rows = {}
    for row in ledger["rows"]:
        candidate_only = row["requiredCase"] is None
        if candidate_only != (section == "candidateOnly"):
            continue
        key = row["path"], row["pilotCase"] if candidate_only else row["requiredCase"]
        if key in rows:
            raise ValueError(f"duplicate ledger row {key!r}")
        rows[key] = row
    return rows


def bind_proof(section, key, disposition, lane, row, observed, old):
    """Link observed evidence by identity and role, never by matching a command string."""
    case = row["pilotCase"] if row is not None else key[1]
    proof_key = (key[0], case)
    if proof_key not in observed[lane]:
        raise ValueError(f"{key!r}: missing {lane} proof for {proof_key!r}")
    proof = observed[lane].pop(proof_key)
    results = proof["results"]
    if old is not None:
        if (proof["argv"], proof.get("fixtureCopy")) != (old["argv"], old.get("fixtureCopy")):
            raise ValueError(f"{key!r}: proof argv or copy state differs from historical case")
        for role, result in old["results"].items():
            alias = role
            if role == "native":
                alias = ("nativeOnCandidate" if section == "candidateOnly" else
                         "native" if lane == "paths" else "nativeOnReviewed")
            if results[alias]["outcome"] != result["outcome"]:
                raise ValueError(f"{key!r}: proof does not preserve the historical {role} outcome")

    if lane == "paths" and section == "required" and proof["reviewedCase"] != key[1]:
        raise ValueError(f"{key!r}: wrong v11 alias in path proof")
    if section == "candidateOnly" and proof["setupControls"] != CONTROLS:
        raise ValueError(f"{key!r}: both root controls must gate the nested observation")
    native = results["nativeOnCandidate"]
    if (native["toolRole"], native["sourceRole"]) != ("native", "candidate"):
        raise ValueError(f"{key!r}: missing native result on candidate source")
    if disposition == "retain-literal-cli-adaptation":
        boundary = ("pass", "literal-export" if case == "in.cue:export" else "quiet-vet")
    else:
        boundary = {
            "review-json-wrapper-drift": ("observed-rejection", "json-decode"),
            "keep-jsonl-unsupported": ("unsupported", "input-admission"),
            "hold-go-success-change": ("unsupported", "input-admission"),
            "hold-go-classification-change": ("unsupported", "input-admission"),
            "hold-resolve-conflict": ("unsupported", "early-parse-refusal"),
            "observe-module-boundary": ("observed", "module-admission"),
            "observe-input-admission": ("observed", "input-admission"),
            "setup-control-only": ("setup-pass", "export"),
        }[disposition]
    if (native["outcome"], native.get("stage", native.get("phase"))) != boundary:
        raise ValueError(f"{key!r}: native observation does not support this disposition")
    # Keep only observation metadata. Streams and exact fixture hashes are in
    # the pinned receipt and are not rendered as expected results.
    return {"receipt": PROOFS[lane], "case": case, **{
        field: proof[field] for field in ("argv", "cwd", "fixtureCopy", "evaluatorComparison",
                                           "parentModuleMarker", "setupControls") if field in proof
    }, "observed": {role: {field: result[field] for field in (
        "toolRole", "sourceRole", "outcome", "phase", "stage", "exitCode",
    ) if field in result} for role, result in results.items()}}


def render(authored, baseline, ledger, pilot, proofs):
    require_keys("review sections", authored, {"required", "candidateOnly", "setup"})
    required = flatten(baseline["cases"])
    histories = {section: historical_index(ledger, section) for section in ("required", "candidateOnly")}
    require_keys("ledger against required v11", histories["required"], required)
    history = index_pilot(pilot["cases"])
    observed = {lane: index_pilot(report["cases"]) for lane, report in proofs.items()}
    review = {}
    for section in ("required", "candidateOnly", "setup"):
        rows = flatten(authored[section])
        historic = histories.get(section, {})
        require_keys(f"{section} dispositions", rows, {SETUP} if section == "setup" else historic)
        review[section] = {}
        for key, entry in sorted(rows.items()):
            if not isinstance(entry, dict):
                raise ValueError(f"{key!r}: expected an authored disposition object")
            lane = entry.get("proof")
            require_keys(f"{key!r} disposition fields", entry,
                         {"disposition", "note"} | ({"proof"} if lane is not None else set()))
            row = historic.get(key)
            outcome = required.get(key) if section == "required" else None
            finding = row["finding"] if row is not None else None
            if RULES.get(entry["disposition"]) != (outcome, finding, lane):
                raise ValueError(f"{key!r}: disposition incompatible with fixed evidence")
            if not isinstance(entry["note"], str) or not entry["note"].strip():
                raise ValueError(f"{key!r}: missing authored rationale")
            item = dict(entry)
            old = None
            if row is not None:
                if row["requiredOutcome"] != outcome:
                    raise ValueError(f"{key!r}: required outcome differs from historical ledger")
                item["historical"] = {field: row[field] for field in (
                    "relation", "assertion", "finding", "pilotCase", "requiredOutcome",
                ) if section == "required" or field != "requiredOutcome"}
                if row["pilotCase"] is not None:
                    old = history[key[0], row["pilotCase"]]
                    item["historical"].update(argv=old["argv"], pilotOutcomes=row["pilotOutcomes"],
                                              context=row["pilotContext"])
                    item["historical"]["nativeSourceRole"] = old["results"]["native"].get("sourceRole", "reviewed")
            if lane is not None:
                item["supplemental"] = bind_proof(section, key, entry["disposition"], lane, row, observed, old)
            review[section].setdefault(key[0], {})[key[1]] = item
    for lane, unused in observed.items():
        require_keys(f"unbound {lane} proof rows", unused, set())
    return json_receipt({
        "kind": "candidate-adapter-disposition-review-only", "formatVersion": 1,
        "baseCommit": BASE, "platform": "x86_64-linux", "approval": "not-granted",
        "parityCredit": "none", "receiptSha256": HASHES,
        "requiredBaseline": ledger["required"], "historicalInputs": pilot["inputs"],
        "evidenceLanes": {"fixed": "historical-532-sandbox", "paths": "historical-542-sandbox",
                          "literal": "historical-542-sandbox", "diagnostics": "543-host-only",
                          "diagnosticSandbox": "separate-not-consumed"}, **review,
    })


def read_evidence(fixed, adapter, diagnostics):
    paths = {name: fixed / name for name in FIXED} | {
        "baseline.json": HERE / "baseline.json",
        "upstream-v0.16.1.json": HERE / "upstream-v0.16.1.json",
        PROOFS["literal"]: adapter / PROOFS["literal"],
        PROOFS["paths"]: adapter / PROOFS["paths"],
        PROOFS["diagnostics"]: diagnostics,
    }
    evidence = {name: verified_bytes(name, paths[name]) for name in HASHES}
    baseline, ledger, pilot = (load(evidence[name]) for name in ("baseline.json", LEDGER, PILOT))
    proofs = {lane: load(evidence[name]) for lane, name in PROOFS.items()}
    if (baseline["adapterVersion"], pilot["adapterVersion"], pilot["formatVersion"]) != (11, 11, 11):
        raise ValueError("expected the fixed v11 baseline and pilot")
    if ledger["required"] != {"adapterVersion": 11, "revision": baseline["revision"],
                              "sha256": HASHES["baseline.json"]}:
        raise ValueError("ledger does not identify the unchanged required baseline")
    if ledger["pilot"] != {"formatVersion": 11, "sha256": HASHES[PILOT], "inputs": pilot["inputs"]}:
        raise ValueError("ledger does not identify the fixed v11 pilot")
    receipt_links = {"literal": FIXED, "diagnostics": (INVENTORY, PILOT, LEDGER), "paths": (INVENTORY,)}
    for lane, proof in proofs.items():
        # The literal proof additionally records the derivation for each role.
        inputs = {role: {key: value for key, value in identity.items() if key != "derivation"}
                  for role, identity in proof["inputs"].items()}
        if inputs != pilot["inputs"] or proof["platform"] != "x86_64-linux":
            raise ValueError(f"{lane}: proof tool/source identities or platform differ")
        receipts = proof.get("receiptSha256", {INVENTORY: proof.get("inventorySha256")})
        names = receipt_links[lane]
        if receipts != {name: HASHES[name] for name in names}:
            raise ValueError(f"{lane}: proof refers to different fixed receipts")
    return baseline, ledger, pilot, proofs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixed", type=Path, help="existing #532 receipt directory")
    parser.add_argument("adapter", type=Path, help="existing #542 literal/path receipt directory")
    parser.add_argument("diagnostics", type=Path, help="existing #543 host JSON (not a sandbox run)")
    args = parser.parse_args()
    try:
        evidence = read_evidence(args.fixed, args.adapter, args.diagnostics)
        output = render(load(AUTHORING.read_bytes()), *evidence)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        parser.exit(1, f"#401 disposition review: {exc}\n")
    print(output, end="")


if __name__ == "__main__":
    main()
