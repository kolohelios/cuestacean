# #401: Binary Tables provider, schema and typed-compiler phases

`cue-v018-candidate-instruction-binary-typed-replay` replays the exact forward
operands of
[`go_schema_negatives_are_distinct_from_go_accepted_typed_boundary_controls`](../bootstrap/spec-export/tests/instruction_binary_tables.rs).
It builds each input from the independent eleven-row Binary Tables
expectation and changes one leaf at a time. The original Binary Tables gate
and all nine subsequent gates run before full export. Each pin imports its
own input; no Go result replaces the independent expectation.

| Control | Isolated provider and remaining gates | Reviewed raw / candidate staged full export | Native compiler |
| --- | --- | --- | --- |
| Unknown select opcode, empty select field, or unknown index-case opcode | Pass for each | Refuse after the gates, exit 1 and empty stdout | Not called |
| `aliases.index = "noSuchCase"` | Pass | Complete policy containing the mutated alias | Exit 2, empty stdout, alias must target a canonical case |
| 129-byte select field | Pass | Complete policy containing the 129-byte field | Exit 2, empty stdout, selector must contain 1..=128 bytes |
| Unmodified tables | Pass | Complete canonical policy | Exit 0, identical generated Rust |

Candidate original full composition still refuses on alias closedness for
all six bodies, after the gates. The staged export substitutes exactly the
byte-checked bridge operand. For the three schema negatives, both pins'
qualified routes report `#InstructionLowering.cases.binaryRuntime: 9 errors
in empty disjunction:`. That is evidence of full-schema refusal under a
single input mutation with a passing restored control, not an exact
nested-leaf diagnostic.

The compiler is the existing native `bootstrap-codegen` with the independent
two-rule PROGRAM from the [Binary Tables verifier](../infra/tooling/nix/instruction-binary-tables-gates.nix).
Each call receives the actual **unnormalized** complete Go output. A separate
comparison verifies that undoing the one known mutation in each successful
full export recovers the canonical full policy. Both pins' compiler outcomes
and streams match byte for byte. The compiler never receives an artifact from
a refused Go command, so a schema refusal cannot earn typed rejection credit.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-binary-typed-replay
```

The [driver](../infra/tooling/replay-instruction-binary-typed.py) records 75
reviewed calls, 81 candidate calls and six compiler invocations. The strict
Linux sandbox build and forced rebuild match the isolated host report, SHA-256
`bdf4bac9b91230bc4931cf81076bcbe1bee7f8ca7fd8ff24069de7aa232bd2a3`.
This replay does not change the existing Binary Tables backfill package,
required exporter assertions, production pin, baseline, or private trace. The separate [opt-in Cargo adapter](upstream-v0.18-exporter-binary-typed-adapter.md)
covers only the five approved forward calls; this replay retains the restored
control and the independently owned compiler checks.
