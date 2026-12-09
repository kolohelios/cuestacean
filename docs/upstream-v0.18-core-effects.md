# #401: Core Cases helper source effects

`cue-v018-candidate-instruction-core-effects-replay` covers
[`four_helper_source_effects_reach_complete_native_and_raw_policies`](../bootstrap/spec-export/tests/instruction_core_cases.rs)
(exporter ledger row 16). Each mutation changes the first matching source
literal independently. The complete expected 16-case trees and the mutated
source bytes match the compiled Rust test constructions.

| Helper | Changed value | Affected leaves |
| --- | --- | ---: |
| `Node` | `changed_node` | 9 |
| `Field` | `changed_field` | 8 |
| `Context` | `changed_context` | 5 |
| `V` | `changed_value` | 1 |

`V` changes the first `listSlice` argument but not the separate boolean
field named `value`. The other helpers also leave unrelated path fields and
literal text untouched.

For each mutation, the existing native API produces fresh Core DATA. Go
receives those bytes unchanged as `body.json` in forward order and the
original mutated source as `body.cue` in reverse order. Each pin retains
its own actual Go Binary import. All ten original gates use the same
providers as full composition, and the isolated Core shape is never a full
operand. The two routes match the complete expected policy. Restoring the
16 independently checked Core cases recovers the canonical whole-policy
digest, including every unaffected sibling.

All eight unstaged v0.18.0 full exports refuse at alias closedness. Changing
only the candidate's full-export bridge recovers matching whole values.
This is not an unchanged candidate Cargo pass or a generated Rust check.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-core-effects-replay
```

The [driver](../infra/tooling/replay-instruction-core-effects.py) records
90 reviewed and 98 candidate Go calls and four native API calls. Report
SHA-256: `8cb72b31e1bd2a1b9b0cee08f366f4b4f8abc326b6012cf22d1901507352c0e7`.
The production pin, required exporter suite, conformance baseline, and
private trace are unchanged.
