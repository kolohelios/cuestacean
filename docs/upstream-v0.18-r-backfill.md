# #401: Right Operand backfill and fail-stop replay

`cue-v018-candidate-instruction-r-backfill-replay` covers the two current
counterfactuals in
[`isolated_four_leaf_omissions_types_real_backfill_and_consumer_fail_stop`](../bootstrap/spec-export/tests/instruction_right_operand.rs),
plus the ordinary missing-R path and the two malformed retained-Right
controls. It is separate from the [historical bridge proof](upstream-v0.18-instruction-right-operand-legacy.md).

| Route | Gates and result |
| --- | --- |
| Ordinary consumer with R absent | Right succeeds; the isolated R export refuses at `#InstructionRightOperand.op: incomplete value string:`. Isolated `eval` succeeds. No later gate or full export runs. |
| R absent, explicit `MissingOperand` route | Right must still export completely. R, Group and the dependent Runtime gates are bypassed. Core, Binary Tables and all four Module gates still run. |
| Right absent, explicit `MissingRight` route | The full tuple retains raw R without its Right owner. Neither Right nor its dependent R, Group and Runtime gates run. Core, Binary Tables and all four Module gates still run. |
| Empty or integer-valued retained Right in `MissingOperand` | Stops at the original Right gate. Empty gives incompleteness and integer gives a string/int mismatch. Both pins reject at the same field; they order the integer mismatch's operands differently. |

All gate refusals exit 1 with empty stdout. Both counterfactuals use the
original complete nine-site, all-left context and the same live Binary
export, JSON reserialization and import sequence from the test. Their
reviewed raw full exports succeed; candidate raw full exports fail at
`#InstructionLowering.aliases.length: field not allowed:`. In the separate
staged candidate full exports, only the byte-checked bridge operand changes.
All prerequisites still use the original bridge. In both operand orders,
each of the nine sites must independently equal `try(group(lower("left")))`.
The complete policy JSON values agree across all eight successful exports;
this is not a claim of identical stdout bytes.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-r-backfill-replay
```

The [driver](../infra/tooling/replay-instruction-r-backfill.py) records 42
reviewed and 46 candidate calls in `phases.json`. The strict Linux sandbox
build and forced rebuild match a separate network-isolated host run (report
SHA-256 `3cc7e2486d7b29fe81721b462061c912375a6dfdc62c4ead07559dc7b311191e`).
The replay does not cover the later four R leaf deletions, wrong-opcode and
shell checks, historical reconstructions, or arbitrary contexts. No required
consumer is rerouted and no oracle pin, baseline, or private trace changes.
