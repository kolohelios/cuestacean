# #401: Right Field selection and Go input phases

`cue-v018-candidate-instruction-right-field-selection-replay` checks the live,
selected and boundary inputs of
[`raw_gate_discards_selection_selected_data_conflicts_and_go_typed_phase_inputs`](../bootstrap/spec-export/tests/instruction_right_field.rs).
This is the Cargo consumer route, distinct from the
[Right Field Nix verifier](upstream-v0.18-instruction-right-conflict.md) and
from [selected Group and R](upstream-v0.18-owner-selection.md).

- Each full call runs the ten original provider gates in the Cargo order.
  Binary Tables is exported afresh in the selected file order and its
  actual stdout is imported in fixed order without reserialization.
  Right remains the only changed provider in the full tuples; R, Group
  and Runtime stay live.
- The Rust `export` API evaluates the default Right and both source
  mutations. Each mutated source produces identical bytes in both operand
  orders, and the paired native CLI results agree byte for byte. Each Go
  import takes the actual API output for its order, not CLI output or a
  handwritten expected value.
- Live and selected natural policies agree. Flipping priority to `left`
  or changing the preferred value to `value` changes all nine Right sites
  in both live and selected policies. The live left-twice context changes
  only the sum RHS. Each successful call checks all nine wrappers and the
  independent whole-policy digest after resetting only those checked fields.

The unstaged candidate refuses at alias closedness. On the ordinary
closed bridge the selected left-twice conflict instead stops at
`cases.sum.args: field not allowed:`; that is not the reviewed leaf conflict.
The separate explicit local-list projection for just that negative keeps
both live Group arguments and recovers the exact reviewed first line,
`cases.sum.args.1.value.value.field: conflicting values "right" and "left":`.
It is not a fallback or an alternate production route. Both staged arms
change only the candidate full-export bridge operand.

An empty string passes isolated Right and all ten gates. The reviewed raw
and ordinary staged candidate full exports reject it with the first line
`#InstructionLowering.cases.binaryRuntime: 9 errors in empty disjunction:`.
A 129-byte string passes isolated and full export in those routes and
reaches all nine sites intact. This qualifies Go's input phase, not a new
compiler invocation or compiler diagnostic.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-right-field-selection-replay
```

The [driver](../infra/tooling/replay-instruction-right-field-selection.py)
records 269 reviewed and 291 candidate Go calls, five native CLI calls, and
five API calls. All 565 prior observations are unchanged. Report SHA-256:
`efecbbcf5185732e53b400688b591a63bc4b1b6d32ee103a3b43ec8bed9843a0`.
The production pin, required exporter suite, conformance baseline and
private trace route are unchanged.
