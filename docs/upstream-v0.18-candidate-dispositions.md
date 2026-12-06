# #401: Candidate-only adapter disposition review

Review cut: Cuestacean `0bb17bcb168ec69b2225b788fe3e758ceb0fdb54`. This
review applies [#537's plan](upstream-v0.18-baseline-plan.md) to the realized
[#542 literal/path receipts](upstream-v0.18-sandbox-pilot.md#standalone-540541-adapter-receipt-verifier)
and [#543 diagnostic host evidence](upstream-v0.18-candidate-diagnostics.md).
It records proposals and holds for [#401](https://github.com/kolohelios/cuestacean/issues/401)
and [#368](https://github.com/kolohelios/cuestacean/issues/368). Neither the
proofs nor this review approve an adapter, baseline, pin, or migration. There
is no new native or cross-version parity credit.

## Review by original path and case

The [authored dispositions](../infra/tooling/conformance/candidate-dispositions-401.json)
are the review source, not output from a fixture or a baseline generator.
`required` has one decision for each of the **38 explicit v11 path/case keys
across ten paths**. The reviewed v0.16.1 runner and manifest and the required
29 passes, seven unsupported and two explicit harness-incompatible results
stay unchanged. Implicit `file: harness-incompatible` inventory rows are not
in scope. The renderer joins the authored review to the fixed ledger by full
source-relative path and case, including its five historical aliases. A
`historical.requiredOutcome` is the original outcome, never a candidate result.

| Rows | Disposition and limit |
| --- | --- |
| 14 unchanged CLI contracts | Retain the bounded case and independent contract for review. Use only the fixed pilot; its native lane is on reviewed source, even when a member happens to be byte-identical. The native nested setup is not a replay of the baseline `export-package` row. |
| Four literal export/vet cases | Retain the IDs as bounded CLI adaptations. Both original archives and exact candidate exclusion markers are guarded; native has separate results on the intact candidate trees. Keep the independent strings and silent vet; evaluator dumps are not goldens, and the evaluator comparison remains `not-compared`. |
| Ten JSON decoder rejections and one JSONL refusal | Review the exact Go wrapper removal without changing the native category, location or empty stdout. The two `vet_trailing` upstream assertions are unchanged; the other nine assertions changed. Go 1.26.10 retains the documented exact positions, not the additional columns in the candidate script. Native `x5.jsonl` is still unsupported at admission, not a decoder rejection. This is host evidence on the original role-specific trees, not sandbox validation. |
| Three absolute root operands | Hold the changed Go assertions for #368. Record the two distinct rejection-to-success aliases (`absolute-package` and `absolute-package-slash`) and the separate `absolute-extensionless` classification change. The trailing slash and copy state matter. Both native trees refuse at input admission. Go matching its new contract does not supply a replacement pass. |
| Bare extensionless lookup, dotfile export, root-list vet | Preserve as unsupported observations. Native stops before lookup, at missing `module.cue`, and before vetting data, respectively. Do not rewrite fixtures to make these pass or infer candidate-tree native results. |
| `resolve/023` concrete vet | Hold the lost candidate conflict row under #368. Keep the reviewed pass. Candidate Go CLI reports the conflict; native fails at byte 13 (`@test`), before evaluation. `not-compared` for the evaluator; no annotation removal, translated replacement, or `out/errors.txt` oracle. |
| Two explicit script remainders | Leave `encoding_jsonl` and `vet_trailing` harness-only, including the changed import assertion in `encoding_jsonl`. No supplemental result is attached. |

`candidateOnly` keeps the two post-copy nested assertions separate from
required rows. Both need the candidate Go root absolute export and the
native positive stored in `setup` (`native-in-module-setup`, post-copy
candidate root). Neither setup nor a same-spelled absolute operand is a
substitute for a nested result. From `work/nested`, the relative native
rejection reaches module admission; the absolute native rejection stops at
input admission. Reviewed Go is `not-applicable` in both, not a skipped
success. Setup is not an upstream assertion. These are Linux x86-64 results
using the historical #532 native package and pinned Go 1.26.10 tools. Windows
branches were checked as source text, not replayed; other platforms are out
of scope. No upstream fixture is copied or translated here.

## Bound receipts and evidence lanes

The [renderer](../infra/tooling/conformance/candidate_dispositions.py) reads
existing files only. It checks exact digests before using a receipt, binds
source/tool roles and the platform to the v11 pilot, and verifies the reviewed
keys, aliases, proof coverage and observation boundaries. `supplemental`
points to an exact receipt and case; the report renders observation metadata,
not stored stdout/stderr as expected results. The CLI accepts receipt locations
but not tool, source, or expectation overrides. Wrong bytes, missing or
unexpected rows, duplicate JSON keys and incompatible dispositions fail before
emitting any review. Hashes bind bytes; the historical sandbox provenance
comes from the cited realizations, not from where a caller puts a copy.

| Receipt | Lane | SHA-256 |
| --- | --- | --- |
| `baseline.json` | Unchanged required v11 | `c95edf72a6be735589fd54066ad092dbd3d4dde7999a5fb0a7dbbf84f3e2f900` |
| `upstream-v0.16.1.json` | Unchanged reviewed manifest | `7989884a3e597f84dbdba943319fc7cca1371620a401adf58e4d2794b8e7e093` |
| `candidate-inventory.json` | Fixed #532 | `7ffafe0a0a31711ed819dc5f2d9537e375f9ad7afcda1704ca74324b00fcedf6` |
| `pilot-v11.json` | Fixed #532 | `d4fd78df7587d0d3ec6ebba5a154f1b2cafebe8e82fa460c00a037da04db1c6d` |
| `reconciliation-v10.json` | Fixed #532, literal-proof prerequisite | `70b83a928cf712b0d7810154c4489e4b45b83e3ade18172ff27a9d89dcc19bf9` |
| `reconciliation-v11.json` | Fixed #532, row accounting | `48df1c47c53a28346bf7e3a1364cfe54dfddb04d91570e9bfd7694de23b1967f` |
| `candidate-literal.json` | Historical #542 realized sandbox output | `5253dd9a3f566ff0552a707efccd3eca9074a793e3cfe5819f446db0c65aa068` |
| `candidate-paths.json` | Historical #542 realized sandbox output | `cc791cc2bed227198e5e0359ece414b9cf977511f1013994abe1e79adcaee0c2` |
| Diagnostic format-v1 JSON | #543 realized **host-only** output | `ff21f198265cac4aab1b35f002029e7904e9bec551a5d02c1c41b9642dff4ee6` |

The earlier #532 sandbox has historical diagnostic observations within the
fixed pilot. It does not verify the newer #543 original-archive host replay;
#542 excluded diagnostics. A sandbox receipt for that replay is a separate
lane: [#544 reproduced the same bytes](upstream-v0.18-candidate-diagnostics.md#standalone-strict-sandbox-verifier).
The renderer still identifies the historical #543 report, not a sandbox run. Nothing
in this review decides the open holds or substitutes for the
[remaining #401 gates](upstream-v0.18-review.md#staged-upgrade-gates-not-run).

## Read-only reproduction

With the fixed receipts already present (the diagnostic path can be any
existing copy matching the #543 host hash), from this workspace root:

```sh
py=/nix/store/kp6p38x6zb21n7gdlnp9nsm2aagq7sg2-python3-3.13.17/bin/python3
dir=$(pwd -P)/infra/tooling/conformance
fixed=/nix/store/d8yqipwz5cx8n02sbjiw0p51xd699s6s-cue-v018-sandbox-pilot
adapter=/nix/store/p7f35jgpwc93ab59zlp1lak7n2viq6cy-cue-v018-adapter-sandbox
diagnostics=/nix/store/rz05977pg9xslhdmijpvxi7lqnnqay2d-cue-v018-diagnostics-sandbox/candidate-diagnostics.json
scratch=$(mktemp -d)
mkdir "$scratch/other"
"$py" -I -B "$dir/test_candidate_dispositions.py" "$fixed" "$adapter" "$diagnostics"
"$py" -I -B "$dir/candidate_dispositions.py" "$fixed" "$adapter" "$diagnostics" > "$scratch/first.json"
(cd "$scratch/other" && "$py" -I -B "$dir/candidate_dispositions.py" \
  "$fixed" "$adapter" "$diagnostics") > "$scratch/second.json"
cmp "$scratch/first.json" "$scratch/second.json"
sha256sum "$scratch/first.json" "$scratch/second.json"
```

Validation used both original #543 host copies (`first.json` and `second.json`)
and two physical working directories. The output compared byte-for-byte:
`8d4626325e59797e9f1aa7d4ec26c596fd9ef369f525edf5c7bc09dce22df8a3`.
The authored ledger SHA-256 is
`68a433632ae01a73978aafef3340c34d67908f628a0163956919f6dc5ce79c6e`.
The [focused tests](../infra/tooling/conformance/test_candidate_dispositions.py)
check exact key/outcome preservation, changed assertions and held boundaries,
receipt drift, wrong aliases, tool/source attribution, copy state and missing
controls, and fail closed without a partial report. No fixture launches,
baseline writes, builds, fetches, fresh sandbox runs, or full preflight were
performed. The report is not wired into any required or production path.
