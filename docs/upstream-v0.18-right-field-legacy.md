# #401: Historical inline Right Field

`cue-v018-candidate-instruction-right-field-legacy-replay` covers the comparisons
in [`raw_scoped_nine_sites_both_priorities_orders_masks_and_complete_original_policy`](../bootstrap/spec-export/tests/instruction_right_field.rs).
Unlike the earlier [inline R](upstream-v0.18-r-legacy-masks.md) route, this
historical bridge inlines the Right preference itself. It supplies no separate
Right, R, Group, Runtime or Module operands. The original current and legacy
routes keep their distinct gates; in both, each Binary Tables import uses
actual Go stdout from that tuple's ordered export.

Each pin compares the 13 masks under both Right priorities and both argv
orders (52 comparisons), then the five original selector and cursor contexts
under the normal priority in both orders (10 more). The historical route
also runs the four natural baselines. The reconstructed bridge and all 28
computed mask and mixed cursor inputs match independently compiled Rust
bytes. The other selectors are read unchanged from the original fixtures.

All nine complete wrappers and both Module cursor objects must match their
independently specified values. Normalizing just those checked observations
must recover the reviewed whole-policy digest. The unmodified candidate full
calls refuse earlier at alias closedness. Only the separate candidate full
calls use the staged bridge, with both inline preferences kept live.

This positive replay does not qualify historical extra-case admission or the
entire Cargo suite. Separate [admission controls](upstream-v0.18-right-field-legacy-admission.md)
measure the extra alias and extra case for the natural selector. The
[Right Field selection replay](upstream-v0.18-right-field-selection.md)
separately covers selected DATA, source variations and Go boundary inputs.
The [backfill replay](upstream-v0.18-right-field-backfill.md) covers the
explicit bypass, not the ordinary consumers exercised here.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-right-field-legacy-replay
```

The [driver](../infra/tooling/replay-instruction-right-field-legacy.py)
records 1,400 reviewed and 1,528 candidate calls. Report SHA-256:
`fcaebf327caed47ccf458b90dc19d36c7827f0a33abfcfa9041816f9277bea46`.
This opt-in package changes no production pin, required exporter route,
conformance baseline, or private trace route.
