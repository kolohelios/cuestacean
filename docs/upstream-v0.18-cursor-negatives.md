# #401: Malformed Module cursor imports

`cue-v018-candidate-instruction-cursor-negatives-replay` covers the six
malformed rows and native recovery in
[`both_helpers_and_op_slots_are_required_and_schema_negatives_publish_no_json`](../bootstrap/spec-export/tests/instruction_module_controls.rs).
The [absence and empty-input replay](upstream-v0.18-cursor-phases.md) covers
that test's earlier inspectable-but-incomplete inputs.

Each pin imports the actual malformed JSON while keeping the other cursor
canonical. Each call retains the original gates, fresh Binary export/import,
and file order, including the fixed import argv. Ordinary export runs the
Module gates; whole `eval` does not. Only candidate calls that reach full
composition run both a raw and a staged call. The stage changes exactly one
bridge operand and never changes any provider or gate.

| Invalid input | Ordinary export | Reviewed raw and candidate staged whole eval |
| --- | --- | --- |
| Integer First | First isolated gate: integer/string conflict | Same helper conflict |
| Boolean Step | Step isolated gate: boolean/string conflict | Same helper conflict; pin-specific value order |
| Extra First field | First isolated gate: field not allowed | Same helper refusal |
| Extra Step field | Step isolated gate: field not allowed | Same helper refusal |
| `unknownEndpoint` | All gates pass; full policy refuses | `module.1` disjunction with an exact `unknownEndpoint` conflict line |
| `unknownStep` | All gates pass; full policy refuses | Enclosing `module.2.op` conflict between `text` and `whileRules` |

The unknown opcodes pass the string-only provider gates with their actual
values. Both orders preserve these results. Every refusal must exit 1 with
empty stdout. Candidate raw calls reaching full composition refuse at alias
closedness, not because of the malformed cursor. The `unknownStep` full
refusal on both pins does **not** name that opcode or establish a leaf
witness. Matching relevant headings does not imply byte-identical stderr.

The original native First/Step CLI recovery returns complete canonical
objects. A separate repaired Go control restores the canonical placed pair:
reviewed raw and candidate staged `eval` expose both concrete cursors, and
export matches the independent whole-policy digest in both orders.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-cursor-negatives-replay
```

The [driver](../infra/tooling/replay-instruction-cursor-negatives.py) records
296 reviewed, 316 candidate and two native calls. Report SHA-256:
`3ed6826f450b93223caee5842df924e357ea90cfdb174169f7a9180973e87cd2`.
The production pin, required exporter suite, conformance baseline and private
trace are unchanged.
