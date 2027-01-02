# #401: Opt-in live and selected Module cursor policies

`cue-v018-candidate-exporter-cursor-selection-adapter` extends the
[Module shape layer](upstream-v0.18-exporter-module-shape-adapter.md) for
[one approved test](https://github.com/kolohelios/cuestacean/issues/401#issuecomment-8299872067):
`four_independent_raw_cursor_states_and_materialized_canonical_are_not_late_refinement_inputs`.

The [cursor selection replay](upstream-v0.18-cursor-selection.md) reproduced
all 30 original full calls per pin. The overlay admits only those calls:

- Sixteen exports compare live and selected routes for all four cursor
  states, in both file orders. Live routes retain their unresolved owners
  and exact contexts. Selected routes retain native API exports of the
  individual source-priority changes and their actual same-pin Go imports.
- Eight exports compare natural and left-twice contexts on the live pair
  and the separately constructed canonical pair. Two more exports check the
  live reverse context. All 26 successes require both whole cursor objects,
  the complete sum RHS, and the unchanged rest of the policy.
- Four refusals apply the reverse context to the selected canonical pair:
  export and eval, each in both orders. Exit 1 with no stdout requires the
  exact `module.1.op` heading and the separate `module.2.body.4.op` witness.
  A raw alias-closedness refusal is not a cursor conflict.

The [adapter](../infra/tooling/instruction-cursor-selection-cargo-adapter.py)
locks the fixed executable, role, operation, file order and actual operand
bytes. It substitutes only the full bridge and returns the checked child
streams. Each call still uses fresh Go Binary source export/import and the
original Core, Binary, Right, R, Group and Runtime gates. Export also runs
the four Module gates. No successful inspection eval or larger output cap
is needed. Wrong setup or contract drift returns 125, not a semantic refusal.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false \
  ./infra/tooling#cue-v018-candidate-exporter-cursor-selection-adapter
```

Debug/release census reconciliation allows exactly this selection test to
clear. The separate missing/malformed test stays raw and its first failing
assertion is byte-identical, moving from 505:13 to 570:13 in the build-only
copy. The required exporter source and Go CUE v0.16.1 pin, conformance
baseline and private trace stay unchanged. The full candidate suite is not
qualified.
