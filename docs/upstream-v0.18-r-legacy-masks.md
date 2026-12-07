# #401: Right Operand historical mask comparisons

`cue-v018-candidate-instruction-r-legacy-mask-replay` covers the live mask
matrix in [`raw_nine_site_contexts_both_priorities_orders_old_policies_and_selected_conflicts`](../bootstrap/spec-export/tests/instruction_right_operand.rs).
It compares the current and historical tuples for each of the nine single
sites, the empty and full masks, and masks 341 and 170. Both Right preference
priorities and both argv orders give 52 comparisons per route per pin, plus
four historical baseline exports. This is separate from the
[three-selector legacy verifier](upstream-v0.18-instruction-right-operand-legacy.md).

The historical bridge was checked against the `original_bridge()` function
compiled from the fixed Rust test. It inlines Module, Runtime, Group and R,
but leaves the separate raw Right owner live. Its SHA-256 is
`0f24a8a8fe5867d8b438bcfa3501dcf5a9a6e407dffe4c72dcc4d48f67e35c7b`.
This is not the [Right Field inverse](upstream-v0.18-right-field-backfill.md),
which inlines Right's preference as well. The staged historical path closes
its existing aliases/cases and projects the Binary alias embedding. The
current path uses the checked current projection. Neither route substitutes
selected DATA for the live Right owner. The gates keep their original route,
bridge, providers and argv; only the candidate full-export bridge is staged.

Every successful export checks the complete wrapper at each of the nine
sites. A set bit takes the opposite of the provider's default; a clear bit
keeps the default. The test also checks the complete JSON value by resetting
only the nine independently checked fields to `right` after export and
comparing the fixed canonical digest. That checks unrelated data even when
all nine sites change. It does not supply expected JSON to either oracle.

The candidate's unprojected current and historical routes still refuse
all 108 full-export attempts (exit 1, empty stdout and the alias closedness
heading), after passing their respective gates. Its separately staged
current and historical routes match reviewed values for the complete mask
matrix. These results do not establish historical extra-case parity or
qualify the later selected-DATA comparisons and conflicts in the Rust test.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-r-legacy-mask-replay
```

The [driver](../infra/tooling/replay-instruction-r-legacy-masks.py) records
argv, input hashes, status and stream hashes for 966 reviewed and 1,074
candidate calls. The isolated host report SHA-256 is
`9ecc28de0597feb97a8b4d4c481b2be259cd5ca1cd088f0d09caf2c5c74d0c98`.
This replay changes no required checks, provider routes, production pin,
conformance baseline, or private trace.
