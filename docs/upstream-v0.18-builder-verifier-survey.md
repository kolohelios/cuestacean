# #401: AST and demand verifiers on v0.18.0

Linux x86-64 host replay at Cuestacean `27ec8506a80ceaad0f26b94dc2916651676b84a6`.
The reviewed and [fixed candidate](upstream-v0.18-candidate-cli.md) Go oracles
both pass these rendered verifier recipes. The independent native producer,
reviewed construction bundle, fixtures, gates and Rust tools stay fixed.

| `checks.x86_64-linux` attribute | Reviewed `.drv` prefix | Byte-identical retained files |
| --- | --- | ---: |
| `native-spec-closure` | `nmw51b317rmfady1bq89s57y2sk482cv` | 7 of 7 |
| `native-builder-family` | `pfj7hinfff4rpicmxrxspf7683ngrj53` | 15 of 15 |
| `native-demand-policies` | `3ln49cx7s35dx6ifai27mp0n97qdap4l` | 3 of 3 |

All six recipes exit 0 with empty stderr. The atom check retains its tagged
incomplete-export/accepted-eval distinction and independent Rust comparisons.
The builder family still compares the 12 complete AST exports and the
alternate literal compiler policy. The demand verifier still compares the
three complete DATA artifacts. All native-construction receipts match.

To reproduce with realized inputs, use the [paired rendered recipe procedure](upstream-v0.18-instruction-verifier-survey.md#reproduction-with-realized-inputs).
Replace the single reviewed CUE role in `nativeBuildInputs` with the fixed
candidate. For `native-spec-closure` also replace the three fully qualified
`cue` invocations in `buildCommand`; the other recipes have none. Leave the
construction denylist and all other inputs as rendered. Execute with pinned
Bash/stdenv, a fresh directory and private home, no inherited tool environment,
and network isolation. This uses no upstream harness. It is not a sandbox
gate, a full Rust test-suite replay, or a baseline or pin change.

## Opt-in sandbox verifiers

The Linux sandbox packages `cue-v018-candidate-spec-closure`,
`cue-v018-candidate-builder-family`, and `cue-v018-candidate-demand-policies`
use the fixed candidate only for verification. They keep the same native
producers, independent expectations, paired Go export/eval phases and Rust
artifacts. The construction exclusion checks also deny the candidate
executable, source, vendor and derivation paths. The required v0.16.1 recipes
stay unchanged. Compare their retained trees and NAR hashes to the respective
reviewed verifiers; these three roots do not exercise the full exporter suite.
See the separate [container-readiness stop](upstream-v0.18-container-readiness.md).
