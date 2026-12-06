# #401: Core schema backfill and fail-stop replay

`cue-v018-candidate-instruction-core-backfill-replay` isolates the forward
route of [`real_backfill_and_fail_stop_shell_conditionals_without_shape_composition`](../bootstrap/spec-export/tests/instruction_core_cases.rs).
It derives both bodies from the [independent Core expectation](upstream-v0.18-core-opcode-phases.md).
The second body deletes only `cases.text.op`. Neither input is captured Go
output. All required tests and their original Go oracle remain unchanged.

| Route | Reviewed v0.16.1 | Candidate v0.18.0 |
| --- | --- | --- |
| Missing opcode; isolated or ordinary Core shape gate | Exit 1, `cases.text.op: incomplete value string:` | Same refusal, no full export |
| Bypass only Core shape; original full tuple | Fills `cases.text.op` with `call` | Alias closedness, exit 1 |
| Same bypass; closed bridge for the final export only | Not needed | Fills `cases.text.op` with `call`; complete value agrees with reviewed |
| Restored opcode | Shape gate and full export succeed | Shape gate passes; raw full export still refuses; staged full export succeeds |

The bypass keeps Right, Binary, R, Group, Runtime and all four Module gates.
The standalone closed Core shape is not composed into the full policy. The
candidate full route swaps only the byte-checked bridge path, not an owner
or a selected DATA operand. The resulting Core cases match the independent
16-case expectation; the whole policy matches the recorded canonical JSON
SHA-256 `d6f9f6cc2dc8d8108082c0c0c82f1351ae54059021e50c11f5000584c1d79f21`
after `jq -S`. Raw candidate refusal is retained as a separate observation.

The replay also runs the exact shell body from the Rust test with each pinned
CLI. Missing-opcode `normal`, `conditional`, and `disjunction` modes return
1, 17, and 17 respectively, with empty stdout and no `full-export-started`
marker. With the opcode restored, the same unadapted shell reaches that
marker on both pins: reviewed publishes the complete policy and candidate
refuses at raw full composition. This positive control checks that an absent
marker in the negative cases is gate failure, not a missing marker command
or unreachable pipeline. The shell path is never staged.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-core-backfill-replay
```

The [driver](../infra/tooling/replay-instruction-core-backfill.py) emits
`phases.json` for 52 direct calls and eight shell invocations. Strict Linux
sandbox build/rebuild and a separate isolated host run match; report SHA-256
`9395492a5db83d0bbf79b5cd33ac21d449ec92d5f38195895d43b5f0898bf0e1`.
This proof does not authorize bypassing the required Core gate, staging
arbitrary instruction failures, or changing the production pin, baseline,
or private trace.
