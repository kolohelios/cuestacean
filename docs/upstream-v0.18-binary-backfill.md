# #401: Binary Tables backfill and fail-stop replay

`cue-v018-candidate-instruction-binary-backfill-replay` isolates
[`bypass_counterfactual_backfills_select_op_but_real_consumer_stops_first`](../bootstrap/spec-export/tests/instruction_binary_tables.rs).
It transcribes the independent eleven-row Binary Tables expectation, deletes
only `select.op`, and imports each body through its own Go pin. The original
forward route and an additional reversed-argv control use the same operands.
This is separate from the [existing Binary verifiers](upstream-v0.18-instruction-binary-verifier-survey.md).

| Route | Reviewed v0.16.1 | Candidate v0.18.0 |
| --- | --- | --- |
| Missing `select.op`, ordinary path | Isolated Binary Tables gate refuses; no subsequent gate or full export | Same refusal and stop |
| Missing `select.op`, explicit bypass | Original full export fills `select.op` with `select` | Raw full export refuses at alias closedness; staged full export fills the same slot |
| Restored `select.op`, ordinary path | All gates pass and full export succeeds | All gates pass; raw full export refuses; staged full export succeeds |

Both ordinary missing-slot refusals exit 1 with empty stdout and
`#InstructionBinaryTables.select.op: incomplete value string:`. The
counterfactual skips only the Binary Tables gate and its dependent Runtime
gate. It still runs Core, Right, R, Group, and all four Module gates against
the original inputs. The full tuple still contains the same incomplete
placed Binary Tables provider and original Runtime source. Staging changes
only the byte-checked bridge argument in the candidate's full export.
Restoring the opcode re-enables both gates and independently checks the
complete isolated tables before full export.

For every successful full export, all eleven aliases and the entire select
expression agree with the independent expectation. The canonical full
policy SHA-256 after `jq -S` is
`d6f9f6cc2dc8d8108082c0c0c82f1351ae54059021e50c11f5000584c1d79f21`.
The staged success is evidence of schema backfill, not a reason to let
incomplete provider DATA through the ordinary gate.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-binary-backfill-replay
```

The [driver](../infra/tooling/replay-instruction-binary-backfill.py) emits
`phases.json` for 44 reviewed and 48 candidate calls. Strict Linux sandbox
build/rebuild and a separate network-isolated host run match byte for byte;
report SHA-256 `5da5410a0f3a5a4ceab4252ab8a692e2cca26b12b35bd9d83b964187ef354cec`.
This does not qualify the separate native typed-boundary tests, the full
exporter suite, or any pin, baseline, or private trace change.
