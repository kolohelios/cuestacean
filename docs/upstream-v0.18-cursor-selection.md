# #401: Live and selected Module cursors

`cue-v018-candidate-instruction-cursor-selection-replay` covers
[`four_independent_raw_cursor_states_and_materialized_canonical_are_not_late_refinement_inputs`](../bootstrap/spec-export/tests/instruction_module_controls.rs).
It checks the Cargo consumer, not the separate
[Module Controls verifier](upstream-v0.18-instruction-module-verifier-survey.md#opt-in-text-and-controls-gates)
or the [cursor omission replay](upstream-v0.18-cursor-phases.md).

For each of the four First/Step states, the live route uses the original
unresolved owners and the exact Rust context bytes. The selected route
changes only source preference priority, evaluates each source and companion
through the Rust `export` API, and passes the actual API bytes unchanged to
Go import. The paired native CLI exports match those bytes. In the four-state matrix it then uses the natural selector with
those selected operands. The pins emit different CUE import bytes for
First and Step; each lane preserves its own imports through the gates and
full call. Both orders check the complete policy independently: the two
cursor objects and the sum RHS match their expected values, and resetting
only those values recovers the reviewed policy digest.

Both live and selected canonical cursors admit the natural and left-twice
contexts. The live reverse context selects `lastRule` and `previousRule`.
The same reverse context conflicts with already selected `firstRule` and
`nextRule` during both export and eval. The inspected phase matters: export
runs the four Module provider gates; eval does not. Both use the original
Core, Binary, Right, R, Group and Runtime setup and fresh Binary imports.

All unstaged candidate full calls stop earlier at alias closedness. Staging
changes only the full-export or full-eval bridge, not any gate or cursor
operand. In the reviewed raw and candidate staged conflict calls, both
orders require exit 1, empty stdout, and these two witnesses:

- First line: `module.1.op: conflicting values "firstRule" and "lastRule":`
- Later line: `module.2.body.4.op: conflicting values "nextRule" and "previousRule":`

The candidate also reports a closedness diagnostic under `module.2.body`.
The witnesses establish both cursor conflicts, not byte-identical errors.
The malformed-provider and wrong-opcode assertions remain separate work.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-cursor-selection-replay
```

The [driver](../infra/tooling/replay-instruction-cursor-selection.py) records
392 reviewed and 422 candidate Go calls, ten native CLI calls, and ten
API calls. All 824 prior observations are unchanged. Report SHA-256:
`16a2694612368365935770450354fa3e450017426572e845f0b50d9078bf0aa9`.
No production pin, required exporter check, conformance baseline or private
trace changes.
