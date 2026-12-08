# #401: Live and selected Binary Runtime

`cue-v018-candidate-instruction-runtime-selection-replay` covers the final
live-versus-selected assertions of
[`labelled_unique_masks_full_old_policies_all_cursors_and_raw_selection_conflicts`](../bootstrap/spec-export/tests/instruction_binary_runtime.rs).
It does not cover that test's historical bridge or its earlier mask and
cursor matrices.

Each pin exports and reimports the test's Binary Tables provider, then
exports the full isolated Runtime in each operand order. The replay checks
all eleven selector rows, both complete operand wrappers, the opcode and
punctuation against handwritten expectations. The selected Runtime CUE
operand is built from the actual isolated export, not from that expectation.
The resulting operand bytes agree across pins and orders. The forced
context uses the exact bytes of Rust `context(1, "left")`.

Both pins run all ten original provider gates on each tuple, in the test's
order, with the same Runtime bytes passed to the isolated gate and the full
consumer. The candidate replay has separate raw and staged full-export
calls. Staging changes only the bridge operand; it does not change gate
inputs or the position or bytes of Runtime or context.

| Runtime and context | Reviewed raw full export | Candidate raw full export | Candidate staged full export |
| --- | --- | --- | --- |
| Live, late `left` | Right operand becomes `left` | Alias closedness | Same complete value as reviewed |
| Selected, late `left` | `right` versus `left` conflict | Alias closedness | Empty disjunction with the same leaf conflict |
| Live, natural | Right operand remains `right` | Alias closedness | Same complete value as reviewed |
| Selected, natural (control) | Same value as live natural | Alias closedness | Same complete value as reviewed |

Both orders behave as above. The leaf is
`cases.binaryRuntime.parts.4.value.value.field`. It is the reviewed first
line and a checked witness in the candidate's staged diagnostic, which also
reports `cases.binaryRuntime.parts: field not allowed:`. The replay requires
exit 1 and empty stdout on refusal, not byte-identical diagnostics. The
success checks cover all nine wrappers and recover the reviewed whole-policy
digest by resetting only the checked Runtime right wrapper.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-runtime-selection-replay
```

The [driver](../infra/tooling/replay-instruction-runtime-selection.py) records
92 reviewed and 100 candidate calls. Report SHA-256:
`378e1e4784e4ef14ac22bf9a66bb440ae80097e5c6686d73ee85180372ae3115`.
No required check, production pin, conformance baseline or private trace
route changes.
