# #401: Right Field backfill and the historical comparator

The opt-in `cue-v018-candidate-instruction-right-field-backfill-replay`
covers [`isolated_missing_owner_field_fail_stop_despite_actual_all_left_backfill`](../bootstrap/spec-export/tests/instruction_right_field.rs)
in both operand orders. It keeps three routes separate: the ordinary
consumer, the explicit current backfill bypass, and the test's historical
inverse with the Right preference inline.

| Input or route | Result |
| --- | --- |
| Absent or empty Right, isolated | `eval` returns `field: string`; `export` refuses on that incomplete field. |
| Integer or extra field, isolated | Both operations refuse at the original Right Field gate. The integer mismatch orders its operands differently between pins. |
| Any of those four invalid Right inputs in the ordinary consumer | Stops at the same isolated Right export, before any downstream gate or full export. |
| Absent Right, explicit current bypass | Reviewed full export backfills all nine sites from the live all-left context. Candidate raw composition refuses at alias closedness; candidate staged composition yields the same complete value. |
| Historical inverse, same context | Reviewed raw and candidate staged agree with the current bypass at all nine sites and across the entire policy. Candidate unprojected historical composition still refuses at alias closedness. |

Every refusal exits 1 with empty stdout. The two full comparison routes
retain the Core, live Binary export/import and gate, and four Module gates.
The current bypass omits the Right owner but still loads the raw Module,
R, Group and Runtime files in the full equation. The historical tuple
instead uses the original inline Module, Runtime, Group, and unresolved
`*"right" | "left"` Right preference. The staged historical export applies
the existing [alias projection and finite-record closure](upstream-v0.18-instruction-right-operand-legacy.md)
to the original bridge; it does not load the current bridge in its place.
Only the candidate full-export bridge operand changes. No gate is staged,
and its output does not supply provider DATA.

The historical inverse was independently checked byte for byte against
`original_bridge()` extracted and compiled from the fixed Rust test. The
replay locks both the reconstructed bridge and its projection. Each
successful export checks the nine `"left"` fields and a complete canonical
JSON value digest, `af396f28396c425793e3feac9a9e0ab574ce0cf317cfc579da9c1c93ae8648ff`,
which also matches the separate [Right Operand backfill](upstream-v0.18-r-backfill.md).
This is value equality, not a claim of identical raw stdout.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-right-field-backfill-replay
```

The [driver](../infra/tooling/replay-instruction-right-field-backfill.py)
records 60 reviewed and 64 candidate calls. The strict Linux sandbox build
and forced rebuild match the isolated host report byte for byte, with
`phases.json` SHA-256 `fc4d46b241af284b1e13ea420ba2f9666e126d7ab16aaccb6f506c0a0a89c4e2`.
This qualifies only the bounded all-left comparison. It does not authorize
bypassing the ordinary gate, relaxing historical admissions, or changing
any required test, pin, baseline, or trace route.
