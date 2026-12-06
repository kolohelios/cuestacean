# #401: Module cursor inspection and export gates

The opt-in `cue-v018-candidate-instruction-cursor-phase-replay` covers the
five absence/empty-input rows of
[`both_helpers_and_op_slots_are_required_and_schema_negatives_publish_no_json`](../bootstrap/spec-export/tests/instruction_module_controls.rs)
and a complete placed-cursor control. It preserves the original forward and
reverse tuples, including live Binary export/import and the Core, Binary,
Right, R, Group and Runtime gates. It binds the test source and the original
and projected bridge bytes. It does not change the required Cargo check.

The [exporter census](upstream-v0.18-exporter-instruction-failures.md#module-controls-and-text)
found that candidate raw `eval` refuses at alias closedness. The replay
reproduces that refusal and then measures a separate full-evaluation route
with [the existing closed bridge](upstream-v0.18-instruction-verifier-survey.md).
The staged route replaces exactly the bridge argument in the full tuple.
The same ordered prerequisites use the original bridge and are never retried
or routed through the stage. There is no oracle fallback.

## Results in both orders

| First / Step provider | Reviewed raw whole `eval` and candidate staged whole `eval` | Ordinary export, both pins |
| --- | --- | --- |
| Absent / absent | Both cursor slots abstract | Stops at isolated First gate |
| Absent / placed | First abstract, Step `nextRule` | Stops at isolated First gate |
| Placed / absent | First `firstRule`, Step abstract | Stops at isolated Step gate |
| Empty import / placed | First abstract, Step `nextRule` | Stops at isolated First gate |
| Placed / empty import | First `firstRule`, Step abstract | Stops at isolated Step gate |
| Placed / placed | `firstRule` / `nextRule` | Reviewed raw and candidate staged export complete |

The original helper runs the four Module gates only before `export`. The
replay asserts that each of the ten incomplete exports per pin stops at
`#InstructionModuleFirst.op: incomplete value string:` or
`#InstructionModuleStep.op: incomplete value string:`, exit 1 with empty
stdout. **No incomplete export reaches the full bridge stage.** That refusal
must not be reported as a full-policy export result or a bypass proof.

Whole `eval` runs the same common prerequisites but no Module export gates.
It succeeds for every row on the reviewed raw route and the candidate staged
route, with empty stderr. The check inspects `module[1].op` and
`module[2].body[4].op` in the resulting public module, not the preceding
helper definitions. The abstract slots retain the ordered six-way opcode
constraint; the present cursor retains its concrete value. Candidate raw
whole `eval` still fails on every row. Even with both owners present and all
export gates passed, the raw candidate full export refuses. The staged
complete exports match the independently recorded canonical `lowering.json`
digest after `jq -S`:
`d6f9f6cc2dc8d8108082c0c0c82f1351ae54059021e50c11f5000584c1d79f21`.

## Reproduce

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-cursor-phase-replay
```

The [driver](../infra/tooling/replay-instruction-cursor-phases.py) emits
`phases.json` with argv, input hashes, statuses, stream hashes and the
asserted cursor observations. Strict Linux sandbox build/rebuild and a
network-isolated host replay give identical receipts: 242 reviewed and 256
candidate calls. Report SHA-256:
`e01dee0beb23c588e7c4ef7138774ef9f2516f4d2561b12189ebc64cabf54efb`.
This evidence does not cover the separate wrong-type, extra-field and opcode
negatives, arbitrary contexts, the full exporter suite, or research. The
production pin, conformance baseline and private trace are unchanged.
