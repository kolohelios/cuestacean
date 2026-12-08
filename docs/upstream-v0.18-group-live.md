# #401: Live Operand Cases source effects

`cue-v018-candidate-instruction-group-live-replay` covers
[`complete_handwritten_tree_raw_orders_repeats_names_and_source_effects`](../bootstrap/spec-export/tests/instruction_operand_cases.rs).
This replay keeps Group live and is separate from both the
[native Group chain](upstream-v0.18-group-native-chain.md) and
[selected Go Group](upstream-v0.18-owner-selection.md).

Both pins and operand orders check two isolated repeats against the
independent 89-leaf, nine-array, 64-object Group tree. The standalone renamed
route uses `#IndependentGroup`, `#OtherOperand`, `LocalLeft`, and `LocalRight`
with no bridge. It must return the same complete Group tree. The renamed
sources are not substituted into the full consumer.

The full consumer uses each of two separate Group source mutations: change
the left wrapper literal to `right`, or change only the sum method to
`runtime::changed_sum`. Each standalone mutated Group is checked before the
full call. The original ten gates use the same live mutated Group bytes as
its consumer; Right and R stay live and unmodified. Binary Tables is freshly
exported and reimported once per pin.

In each order and mutation, the unmodified full export used as the comparison
baseline must match the independent reviewed digest. The prediction replaces
only the eight checked Group cases and the Runtime left wrapper. The complete
mutated policy must match that prediction, retaining the Runtime right
wrapper and all other siblings unchanged. All eight raw candidate full
exports refuse earlier at alias closedness. Only the separate staged calls
replace the bridge; their whole policies match the reviewed values.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-group-live-replay
```

The [driver](../infra/tooling/replay-instruction-group-live.py) records
100 reviewed and 108 candidate calls. Report SHA-256:
`68fa4f4640bedf35659c2937fae6fb8147438429e6edfd5eb95acf5c4157a8db`.
The production pin, required suite, conformance baseline and private trace
remain unchanged.
