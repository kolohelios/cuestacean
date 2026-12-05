# #401: v0.18 candidate corpus coverage report

At Cuestacean `322fa3faf0355306da6653c6a9b8d4c0504ee48d`, the optional
[coverage helper](../infra/tooling/conformance/candidate_coverage.py) accounts
for every original path in the [fixed candidate inventory](upstream-v0.18-review.md#reproduce-the-source-only-inventory).
It uses the paired source NARs and the existing inventory, v11 pilot and v11
ledger receipts from the [#532 verifier](upstream-v0.18-sandbox-pilot.md).
The only executable work is local inventory discovery and NAR hashing; the
helper does not launch any CUE CLI, upstream harness or fixture command. Its
JSON is a review report, not a baseline, test input, or pin decision.

## Path accounting

`candidatePaths` is keyed by original source-relative path, not by archive
member or case ID. Each row carries its inventory family and disposition, kind,
SHA-256 and `sourceDelta` (`unchanged`, `changed`, or `added`). A shared path is
compared by kind and content under the inventory's rules (link target text for a
symlink); this is not a harness-semantics comparison. The 73 reviewed-only
paths are listed separately, outside the candidate denominator. Renames are
not inferred. The candidate denominator is 3,446 files in 208 families, not
3,446 executable tests.

| Candidate inventory disposition | Paths | Selected on unchanged | Selected on changed | No selection: unchanged | No selection: changed | No selection: added |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CLI script | 519 | 4 | 3 | 211 | 150 | 151 |
| Evaluator archive | 538 | 0 | 3 | 0 | 433 | 102 |
| Go harness | 295 | 0 | 0 | 46 | 151 | 98 |
| Subsystem fixture | 2,094 | 0 | 0 | 618 | 314 | 1,162 |
| **Total** | **3,446** | **4** | **6** | **875** | **1,048** | **1,513** |

All 3,436 `no-selected-pilot` paths lack case outcomes in this report. These
include the Go harness sources (an inventory disposition), not 3,436 native
refusals, explicit runner cases, or determinations of harness incompatibility.
There is no selected case on an added path. The ledger's two *explicit*
harness-only rows are remainders **within** selected archives, not additional
paths. The report does not enumerate all unadapted commands inside archives or
turn the required runner's implicit `file` rows into candidate evidence.

## The ten selected paths

`selectedPilotCases` lists 36 already-run, literal CLI adaptations linked by
path and case ID to the required case and the reviewed finding. This label does
not mean parity, whole-archive coverage, or replay of the original harness.
`candidateOnlyObservations` separately lists the two nested `cmd_filetypes`
rows, with no reviewed execution or required-case counterpart. The nested
absolute operand and root absolute operand are different cases despite the same
symbolic argv. `harnessOnlyRemainders` contains the two rows with no pilot case
or outcome.

| Original path | Source delta | Selected cases | Separate evidence or limit |
| --- | --- | ---: | --- |
| `cmd/cue/cmd/testdata/script/cmd_filetypes.txtar` | Changed | 18 | 2 candidate-only observations; bare lookup is not native support, absolute package behavior differs, Windows branches not replayed |
| `cmd/cue/cmd/testdata/script/dotfile.txtar` | Unchanged | 1 | Directory export observation; native stops at admission |
| `cmd/cue/cmd/testdata/script/encoding_jsonl.txtar` | Changed | 3 | Ordinary JSON only; 1 harness-only remainder includes JSONL, imports and `rm` |
| `cmd/cue/cmd/testdata/script/issue174.txtar` | Unchanged | 1 | Missing package declaration control |
| `cmd/cue/cmd/testdata/script/issue425.txtar` | Unchanged | 1 | Vet observation; native refuses root-list schema admission |
| `cmd/cue/cmd/testdata/script/json_syntax_error.txtar` | Changed | 5 | Includes a native JSONL operand refusal, not JSONL parsing |
| `cmd/cue/cmd/testdata/script/vet_trailing.txtar` | Unchanged | 2 | Diagnostic wrapper drift; 1 harness-only remainder includes JSONL vet and the final schema conflict |
| `cue/testdata/export/000.txtar` | Changed | 2 | Literal export and silent vet, not evaluator dumps or inline tests |
| `cue/testdata/export/003.txtar` | Changed | 2 | Literal export and silent vet, not evaluator dumps or inline tests |
| `cue/testdata/resolve/023_correct_error_messages.txtar` | Changed | 1 | Native on candidate source stops at `@test`; no evaluator comparison |

Role outcomes and findings are preserved from the [fixed ledger](upstream-v0.18-reconciliation.md#expanded-pilot-v11).
For example, a Go role's `pass` can mean it matched its own contract even when
behavior differs across versions. A `native` result from reviewed bytes is not
a native result on candidate bytes; for resolve/023 the distinct
`nativeOnCandidate` observation records a different rejection stage.

## Reproduce without builds or fixture execution

From the repository root with the following paths **already realized** (Linux
x86-64), use the locked Python and the existing verifier output. Stop if any
asset is missing. No derivation or flake evaluation is needed.

```sh
python=/nix/store/kp6p38x6zb21n7gdlnp9nsm2aagq7sg2-python3-3.13.17/bin/python3
reviewed=/nix/store/f2wbig2h7zi6q39ynn7sakvp50m4j3i5-source
candidate=/nix/store/7cbl1p0didfw4h2z2bk5lk1s09cmla2f-cue-81b90d2963ed1d60b99306e45507fe6d73f37bb5-source
receipts=/nix/store/d8yqipwz5cx8n02sbjiw0p51xd699s6s-cue-v018-sandbox-pilot
dir=infra/tooling/conformance
scratch=$(mktemp -d)
"$python" -I -B "$dir/test_candidate_coverage.py" "$reviewed" "$candidate" "$receipts"
"$python" -I -B "$dir/candidate_coverage.py" "$reviewed" "$candidate" "$receipts" \
  > "$scratch/candidate-coverage.json"
sha256sum "$scratch/candidate-coverage.json"
```

| Input or output | Digest |
| --- | --- |
| Reviewed source NAR (SRI) | `sha256-mTj3XMWByNrKjm+/MOQGLyUKIv4JJ8i6Oaphbzls84U=` |
| Candidate source NAR (SRI) | `sha256-PRnJ3xNrS7Pn1RmqgHFcQK1CVwrlAbdNCaUik5Vc53c=` |
| `candidate-inventory.json` (SHA-256) | `7ffafe0a0a31711ed819dc5f2d9537e375f9ad7afcda1704ca74324b00fcedf6` |
| `pilot-v11.json` (SHA-256) | `d4fd78df7587d0d3ec6ebba5a154f1b2cafebe8e82fa460c00a037da04db1c6d` |
| `reconciliation-v11.json` (SHA-256) | `48df1c47c53a28346bf7e3a1364cfe54dfddb04d91570e9bfd7694de23b1967f` |
| `candidate-coverage.json` (SHA-256) | `9b5b280f02255ecf4b79b43fbf422e7172ab368a69e8b1d9b5be48ae78e44c67` |

The helper checks both source roles and canonical paths, recomputes the NARs
using locked Nix with a dummy store, and matches the recomputed inventory bytes.
It binds the fixed pilot and ledger to the per-role archive digests before
emitting JSON. The tests compare exact report bytes from two physical cwd's,
reconstruct every candidate family digest from the path rows, and reject
swapped/aliased roots, receipt drift and mismatched path/case/digest bindings.
Keep the generated report out of the repository and required tooling.

## Follow-up

- Review the [diagnostic guards](upstream-v0.18-diagnostic-guard-review.md)
  and changed absolute operands separately; keep role-specific diagnostics,
  explicit JSONL refusal, and nested-module observation boundaries.
- For new coverage, start with a self-contained changed or added CLI case
  with an independent expectation and literal staging. Use unchanged controls
  to distinguish runtime drift from fixture drift. Leave JSONL/import state
  and Go/evaluator harness assertions unadapted until explicitly reviewed.
- Keep the resolve/023 inline conflict decision with [#368](https://github.com/kolohelios/cuestacean/issues/368)
  and the [remaining upgrade gates](upstream-v0.18-review.md#staged-upgrade-gates-not-run)
  separate. This report does not approve any runner, baseline or pin change.
