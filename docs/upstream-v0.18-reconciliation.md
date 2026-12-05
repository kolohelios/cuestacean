# #401 conformance reconciliation

This is an accounting ledger, **not a candidate baseline, an adapter admission,
or new conformance credit**. It reconciles all 38 explicit required v11 rows
at `54d281c88e48850230b2ab4e0532067794d8935c` with the 27 rows in the fixed
[v10 pilot](upstream-v0.18-conformance-pilot.md#reproduce-without-building).
The 1,996 implicit `file: harness-incompatible` rows in the existing required
report are outside the ledger; the two explicit script remainders are included.

## Expanded pilot v11

[#525](https://github.com/kolohelios/cuestacean/pull/525) added the eleven
previously untested `cmd_filetypes` cases. The expanded reconciliation maps
all 36 live explicit required rows and the two candidate-only rows; the two
explicit script remainders remain harness-only. Ten new rows matched their CLI
contracts. Bare `somefile` is observational: Go rejects at standard-library
lookup, while native stops before lookup at operand admission. That is not a
native pass. The earlier findings and required outcomes are unchanged.

The expanded ledger has 18 matched CLI contracts, 12 diagnostic differences,
two behavior differences, two different-stage findings, four observations,
and two harness-only rows (40 rows total, including the candidate-only rows).
There are no unaccounted explicit rows; this does not qualify the whole
candidate inventory or approve any changed guard or expected result.

## Reading the historical v10 ledger

The [reviewed mapping](../infra/tooling/conformance/reconciliation-401.json)
references the original txtar line numbers (`L…`) in the
[reviewed source](https://github.com/cue-lang/cue/tree/6d609d768f1686f9a3a2a20197cacdbb70e5c79d)
and [candidate source](https://github.com/cue-lang/cue/tree/81b90d2963ed1d60b99306e45507fe6d73f37bb5).
These were compared as data, not run as scripts. The renderer keeps three
questions separate:

- **Identity:** 20 copied path/case IDs, five explicit aliases (`renamed`),
  13 unmapped required rows, and two candidate-only nested-module rows. A
  copied ID says nothing about whether its original assertion still holds.
- **Assertion and finding:** eight CLI contracts matched (including the four
  literal export/vet adaptations, not evaluator harness assertions); 12 rows
  show diagnostic drift, two behavior drift, three are observational without
  those differences, two hit a different stage, two are harness-only, and
  eleven are untested. The three absolute root operands are also observational
  in the pilot: its Go `pass` means each Go role matched its **own** contract.
- **Outcomes:** the required 29 passes, seven unsupported and two explicit
  harness-incompatible rows remain as recorded. Six of the seven unsupported
  rows have live pilot refusals; bare `somefile` is untested. On candidate
  resolve/023 source, native stops at `@test`, not at the conflict. The nested
  absolute probe stops at native operand admission, not the module boundary;
  the nested relative probe reaches that boundary. Neither has a reviewed run.

## Remaining conformance work before any promotion

See the [candidate-only adapter plan](upstream-v0.18-baseline-plan.md) for
proposed dispositions for the absolute and nested operands and the evaluator
archives below. It does not change this ledger or approve a baseline.

1. Apply the [reviewed diagnostic guard recommendations](upstream-v0.18-diagnostic-guard-review.md)
   only in a separately reviewed adapter change. Preserve native categories,
   exact locations and empty stdout. The original `vet_trailing` regex is
   unchanged despite Go wrapper drift. Keep JSONL refusal distinct from the
   harness-only `encoding_jsonl` and `vet_trailing` remainders.
2. Decide how to carry the three changed absolute `cmd_filetypes` assertions
   (including the two rejection-to-success changes); the pilot did not replay
   Windows branches. Keep the two nested assertions separate from the root
   controls and from each other. `dotfile` still needs module admission and
   `issue425` still needs root-list schema admission; their observations do not
   resolve either boundary.
3. Re-review the exact export fixture preamble guards without weakening the
   independent literals or silent vet. Decide under [#368](https://github.com/kolohelios/cuestacean/issues/368)
   how to account for the resolve/023 conflict row on unchanged candidate bytes;
   neither the Go CLI conflict nor native parse refusal satisfies the inline
   evaluator assertion. Then run the separately reviewed corpus/runner checks
   and the [remaining upgrade gates](upstream-v0.18-review.md#staged-upgrade-gates-not-run)
   before any baseline or pin decision.

## Read-only reproduction

Supply an **existing** fixed v10 or expanded v11 JSON receipt. The renderer
neither finds a newer report nor launches the pilot. It checks exact receipt
and baseline digests and the path/case mapping, including alias uniqueness and
candidate-only rows. For v11 it also verifies that removing exactly the eleven
reviewed additions and restoring the format number recovers the v10 receipt.
Missing, additional, duplicate or changed input fails before any output.
Nothing feeds the required runner.

```sh
python=/nix/store/kp6p38x6zb21n7gdlnp9nsm2aagq7sg2-python3-3.13.17/bin/python3
dir=infra/tooling/conformance
old=/path/to/fixed-v10.json
expanded=/path/to/fixed-v11.json
"$python" -I -B "$dir/test_reconcile_401.py" "$old" --pilot-v11 "$expanded"
"$python" -I -B "$dir/reconcile_401.py" "$expanded"
```

| Evidence | SHA-256 |
| --- | --- |
| Immutable v11 `baseline.json` | `c95edf72a6be735589fd54066ad092dbd3d4dde7999a5fb0a7dbbf84f3e2f900` |
| Fixed v10 pilot JSON | `1525d6f2e74cc1d3bbcfc37a5212322390a7d0f247d13af33afca2da63fd8da0` |
| Fixed v11 pilot JSON | `d4fd78df7587d0d3ec6ebba5a154f1b2cafebe8e82fa460c00a037da04db1c6d` |
| Expanded reconciliation JSON | `48df1c47c53a28346bf7e3a1364cfe54dfddb04d91570e9bfd7694de23b1967f` |
| Existing v11 host `results.jsonl` (cross-checked, not regenerated) | `fd3e2a28b4f38f2e190496c467a740439889b51c5e6b62304ee0d1ca9633c2f4` |
| Reconciled JSON (byte-identical across both fixed pilot copies and different cwd) | `70b83a928cf712b0d7810154c4489e4b45b83e3ade18172ff27a9d89dcc19bf9` |

Both realized source NARs and all three executable hashes matched the pilot
receipt. The focused tests check key/outcome completeness, malformed row
accounting, classification traps and deterministic rendering. No builds, fresh
sandbox runs, upstream scripts or baseline writes were performed.
