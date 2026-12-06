# #401: Instruction Module verifier survey

On `2c6b2a8d064b40942e71531033edf88a3f2d85fe` (Linux x86-64), the three
required Module verifiers pass on the reviewed v0.16.1 pin. Swapping only
the live Go executable to the fixed v0.18.0 candidate leaves all isolated
provider gates green, then fails the first full export at
`#InstructionLowering.aliases.length: field not allowed:` in each verifier.
These are host replays of rendered recipes, not changes to required checks.

| Check | Reviewed derivation prefix | v0.18.0 with closed bridge |
| --- | --- | --- |
| `native-instruction-module-text` | `a0j1xcmvlxry` | Full recipe passed. |
| `native-instruction-module-controls` | `c7bq7wv5l60y` | Full recipe passed. |
| `native-instruction-module` | `ri98ylm5mqw5` | Canonical export and normalized comparison passed; exact argv assertion failed. |

The Text and Controls output trees matched their respective reviewed runs
byte-for-byte. Their whole-policy export and eval use the staged bridge, but
isolated gates retain the original bridge. The original complete outputs,
raw and placed providers, mutations, both-order comparisons, missing-provider
controls, and Rust comparisons stay in the recipes.

Full Module has two store paths for identical original bridge bytes. With
only the ordinary bridge routed through the adapter, the zero-argument
canonical consumer stopped before Go with status 125 at the adapter's
single-operand guard. Recognizing that route's exact bridge path locally
then passed the canonical comparison to the reviewed published policy. The
argv assertion stopped on precisely one expected change: the final export
used the staged bridge instead of the canonical bridge. All ten gate calls
and the rest of the final export arguments remained identical. No assertion
was updated and no later result is inferred. A future candidate gate must
retain the independent complete argv expectation, explicitly naming the
staged operand on the full evaluation call only.

## Opt-in Text and Controls gates

`cue-v018-candidate-instruction-module-text` and
`cue-v018-candidate-instruction-module-controls` route only full policy export
and eval through the checked closed bridge. The isolated provider gates keep
their original operands, and both Go builds and their sources are excluded
from the native construction closures. No negative or Rust comparison was
changed. Strict Linux sandbox builds reproduce all 20 Text and 16 Controls
output files byte-for-byte against their reviewed verifiers.

## Full Module: exact argv follow-up

On `0cb0fd35377c55db2653b61cb4ea3ce685f5ad9a` the required Full Module
recipe was unchanged. Repeating the staged run with **only** the final
`expected_call` bridge operand set to the staged path lets the complete
candidate recipe pass. The independent expected argv still enumerates every
operand in order. It expects the canonical original bridge in the five
bridge-backed gates, not the staged bridge. The zero-argument canonical
consumer still refuses an extra argument before any oracle call or export
marker. All later omission, backfill, mutation and Rust controls ran.

The reviewed canonical comparison and emitted Rust match byte-for-byte.
This is host evidence, not byte identity of the retained scratch evidence
or a sandbox qualification by itself.

`cue-v018-candidate-instruction-module` now runs the full recipe in a strict
Linux sandbox. The zero-argument consumer checks that its canonical bridge
and the ordinary bridge have identical original bytes before routing the
full export to the staged bridge. Its independent argv expectation retains
all ten original gate calls. The reviewed derivation is unchanged.

Of 462 retained files, 413 match byte-for-byte, including every Rust output.
All 40 differing CUE imports re-export to equal values; six JSON files differ
only in object member order. The remaining changes are the staged path in
two argv receipts and source locations in one Go diagnostic receipt.

## Replay method

Use the [paired survey procedure](upstream-v0.18-instruction-verifier-survey.md#reproduction-with-realized-inputs)
on the base above for `native-instruction-module{,-text,-controls}`. The
fixed pins, isolated tooling, native inputs, and reviewed bundle are the
same. For the staged lane, load
[`instruction-verifier-oracle.nix`](../infra/tooling/nix/instruction-verifier-oracle.nix)
after the rendered `bridge=` assignment and call `stage_instruction_bridge`.
For Text and Controls, route only the final export in `binary_export` and
whole-policy eval calls through `full_instruction`. For full Module, route
the full exports in `policy` and `export_instruction`, the explicit backfill
export and the whole-policy omission export/eval controls. Within
`export_instruction`, use the exact (byte-verified) bridge path from its
`inputs` array as the local `bridge`; leave `expected-arguments` unchanged.

Each run began in a fresh physical root with a separate home, an empty
inherited tool environment, Nix daemon access disabled for the recipe, and
Linux network isolation. The original packages and required verifiers are
unchanged. The survey itself did not run the sandbox gates above.
