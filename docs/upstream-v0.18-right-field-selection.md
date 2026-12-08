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
- The native CLI evaluates the library's two-source profile for the
  default Right and both source mutations. The two mutated sources
  produce identical native DATA in both orders; Go imports the actual
  bytes, not a handwritten expected value. The replay does not rerun
  the Rust library/CLI equality assertion.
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
records 269 reviewed, 291 candidate and five native calls. Report SHA-256:
`49c9f91b45668d161a9100a0ce6a5ceb6196047fd3d91184cdd55e0f7636100e`.
The production pin, required exporter suite, conformance baseline and
private trace route are unchanged.
