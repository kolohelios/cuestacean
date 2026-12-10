# #401: Native Right Operand source effects

`cue-v018-candidate-instruction-r-native-replay` covers
[`complete_independent_native_wrapper_two_stages_and_both_raw_source_effects`](../bootstrap/spec-export/tests/instruction_right_operand.rs).
It is separate from the [live mask replay](upstream-v0.18-r-legacy-masks.md)
and the [selected-R late-refinement check](upstream-v0.18-owner-selection.md).

The Rust `export` API supplies Right's whole JSON object to the native R
companion. Each Go pin imports the resulting R API bytes. The replay
checks the original wrapper, the flipped Right preference (`left`), and
the changed outer R opcode (`group` instead of `try`). The API keeps the
original owner-first order. The paired CLI checks the same complete
wrapper and matches the API bytes in both file orders.

The standalone Go repeats match the independently expected original wrapper.
The missing renamed dependency returns `Error::Unknown` with
`#IndependentInput`. The renamed export recovers when the whole native
input is placed under that definition. Combining the raw marked Right
source with the R projection returns
`Error::Unsupported("scalar projection document profile")`. The separate
CLI calls require their original diagnostics, exit 2, and empty stdout.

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
144 reviewed and 156 candidate Go calls, plus 28 CLI and 28 API calls.
All previous CLI and Go observations are unchanged. The sandbox and host
report SHA-256 is
`f55c0ca5e5c97f545e31c942cfdae9f00a0190aa3a17e3c63ebbc8fa3f7555c6`.
The production pin, required exporter suite, conformance baseline and
private trace remain unchanged.
