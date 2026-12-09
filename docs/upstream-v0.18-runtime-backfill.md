# #401: Binary Runtime dependency modes and shell recovery

`cue-v018-candidate-instruction-runtime-backfill-replay` covers
[`true_backfills_explicit_dependency_modes_and_actual_shell_fail_stop_recovery`](../bootstrap/spec-export/tests/instruction_binary_runtime.rs)
(exporter ledger row 5). Each pin exports Binary Tables and imports the
actual value after the compact serialization used by the Rust test. Ten
constructed source and context fixtures match the compiled Rust bytes.
The original gate order, file omissions, and both operand orders are kept.

- With the Runtime opcode missing or the whole Runtime owner absent, the
  ordinary consumer stops at the Runtime gate. The explicit bypass restores
  the complete policy. Missing Right, R, Group, and Binary have distinct
  enabled gate sets. All four Module gates remain enabled in every mode.
- When Right is absent, the field-only context supplies all nine right
  sites. When R is absent, that context still leaves the Runtime wrapper
  incomplete; nine whole wrappers supply the missing structure and recover
  the independently checked all-left policy. Supplying Group or Binary in
  the context restores the canonical policy only on its explicit bypass.
- `unknownRuntimeOpcode` passes the type-only gate, then conflicts with
  `concat` on reviewed and staged candidate full export. The 129-byte field
  reaches the complete Go policy; this does not exercise the typed compiler.

The missing Core opcode exposes a **bypass-only difference**. The ordinary
Core shape gate refuses on both pins, and bypassing it does not disable the
Runtime gate. With only the Core gate bypassed, reviewed full export reports
`cases.text: incomplete value`, on both the original and staged bridges.
On the identical staged tuple, v0.18.0 fills `cases.text.op` with `call` and
exports the complete canonical policy in both orders. The result is byte
identical to that pin's restored-Core full export in each order. The raw
candidate full calls still refuse at alias closedness, so this does not
establish admission with the original bridge or justify bypassing the gate.

The original shell uses the retained whole Runtime context and its distinct
final operand order. Missing opcode and empty Runtime separately fail under
normal, conditional, and disjunction invocation (1, 17, 17), without JSON
or a full-export marker. Restoring Runtime reaches the marker on both pins.
Reviewed publishes the canonical policy; the candidate raw shell still
refuses at alias closedness. A separate direct call of the same final tuple
with only the candidate bridge staged succeeds; the shell itself is never
staged.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-runtime-backfill-replay
```

The [driver](../infra/tooling/replay-instruction-runtime-backfill.py) records
296 reviewed and 319 candidate direct calls plus 14 shell controls. Report
SHA-256: `a59635b6af917fbe8328beb84509391c7f20eae3cc67361e3b22c3cab18b33c6`.
The production pin, required exporter suite, conformance baseline, and
private trace remain unchanged.
