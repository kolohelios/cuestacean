# #401: Operand Cases backfill and fail-stop

`cue-v018-candidate-instruction-group-backfill-replay` checks
[`real_backfills_dependency_modes_actual_shell_fail_stop_and_recovery`](../bootstrap/spec-export/tests/instruction_operand_cases.rs).
It preserves the Cargo consumer's original ordered gates and exact shell
body. The candidate's separate staged full calls replace only the bridge;
the unadapted candidate still refuses full export at alias closedness.

| Route | Retained gates and result |
| --- | --- |
| Ordinary, one owner absent | Stops at Right Field, Right Operand or Operand Cases before any full export. |
| Explicit Group bypass, missing sum opcode | The isolated Group gate rejects the missing `op`; skipping only Group and dependent Runtime gates lets full evaluation restore `call`. |
| Explicit Group bypass, no Group operand | Same gate set; the independently authored whole context restores the complete natural policy. |
| Explicit missing Right or R | Skip only the missing provider and its dependent gates. The missing-R arm retains the live Right Field gate. Both complete all-left policies match, including all nine wrappers. |
| Wrong sum opcode | The isolated Group shape gate exports `unknownGroupOpcode`; all checked gates pass. The full policy refuses, with an exact `cases.sum.op` conflict between `call` and `unknownGroupOpcode`. |

Both file orders are checked, except the original forward-only setup and
isolated missing-op assertion. The successful bypass and recovery checks
compare independent complete policy digests. The wrong-opcode headings
are different empty disjunctions, not identical diagnostics. Binary Tables
is exported and reimported by each pin before the consumer calls.

The original shell puts `-e` after the gate operands and passes Module
before Text in its final tuple. The three genuine owner omissions in each
of `normal`, `conditional`, and `disjunction` exit 1, 17, and 17 respectively,
with the designated gate diagnostic, empty stdout and no
`full-export-started` marker. Restoring all three owners reaches the marker
on both pins: the reviewed shell exports the natural policy; the candidate
raw shell refuses at alias closedness. A separately staged **direct** call
of the shell's exact final tuple gives the natural policy on the candidate.
That does not make the unadapted candidate shell pass.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-group-backfill-replay
```

The [driver](../infra/tooling/replay-instruction-group-backfill.py) records
149 reviewed and 164 candidate direct calls, plus 20 shell controls.
Report SHA-256:
`0d00eb681bffaaba7ce96307648738cf57a0398e8ddca030087d7134a3382631`.
The production pin, required exporter suite, conformance baseline and
private trace are unchanged.
