# #401: Native Right Operand source effects

`cue-v018-candidate-instruction-r-native-replay` covers
[`complete_independent_native_wrapper_two_stages_and_both_raw_source_effects`](../bootstrap/spec-export/tests/instruction_right_operand.rs).
It is separate from the [live mask replay](upstream-v0.18-r-legacy-masks.md)
and the [selected-R late-refinement check](upstream-v0.18-owner-selection.md).

Native Right supplies its whole JSON object to the native R companion.
Each pin imports the actual R output bytes. The test covers the original
wrapper, the flipped Right preference (`left`), and the changed outer R
opcode (`group` instead of `try`). Both operand orders check the complete
wrapper and give identical native bytes for each source variant. The native
stages replay the two-source profiles through the CLI; they do not rerun
Rust library/CLI equality.

The standalone Go repeats match the independently expected original wrapper.
The renamed native dependency refuses when absent, then recovers with the
whole native input placed under the renamed definition. Combining the raw
marked Right source with the R projection still refuses with the native
`scalar projection document profile` diagnostic. These negative checks
require exit 2 and empty stdout.

For each source variant, the live and placed R calls retain the same Right
source, Group, Runtime, other owners and all ten provider gates. Only R
changes between those two Go tuples. The successful policies match at all
nine complete wrappers, and resetting only the already checked outer opcode
and field recovers the independent reviewed whole-policy digest. All 12 raw
candidate full exports fail at alias closedness. Changing only the bridge
at the separate staged full export recovers the same reviewed whole values
in both orders. This does not qualify a new typed compiler or runtime route.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-r-native-replay
```

The [driver](../infra/tooling/replay-instruction-r-native.py) records
144 reviewed and 156 candidate Go calls, plus 28 native calls. Report
SHA-256: `86e7375dc215d2e6dc26cc7191ec87fcac500424f28c97c241d5927a294ccda7`.
The production pin, required exporter suite, conformance baseline and
private trace remain unchanged.
