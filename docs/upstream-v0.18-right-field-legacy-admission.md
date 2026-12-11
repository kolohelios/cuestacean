# #401: Historical inline Right Field admission controls

The opt-in `cue-v018-candidate-instruction-right-field-legacy-admission`
uses the [historical inline Right Field tuple](upstream-v0.18-right-field-legacy.md)
with the original natural selector, both Right priorities and both file
orders. Module, Runtime, Group, R and Right are inline. No standalone
Right, R, Group or Runtime gate is added. Core, Binary Tables and the four
Module gates remain; the Binary Tables gate uses the raw historical bridge.
Each order and pin imports its exact Go Binary Tables stdout, not a
reserialized JSON value. No extra operand or projected bridge enters a gate.

The two extra-field trials append an operand to the original full tuple:
`aliases.unknown: "unaryRuntime"` or `cases.unknown: {op: "text", value: "unused"}`.
The reverse order reverses the entire operand list. All four projections
replace only the Binary alias embedding with a field comprehension and vary
closure of the two outer maps. The fully closed form is byte-identical to the
existing positive replay's historical stage for each priority.

| Full bridge | Natural | Extra alias | Extra case |
| --- | --- | --- | --- |
| Original, reviewed | Complete | `aliases.unknown: field not allowed:` | Complete with extra case |
| Original, candidate | Raw alias refusal | Raw alias refusal | Raw alias refusal |
| Projected, neither map closed, both pins | Complete | Complete with extra alias | Complete with extra case |
| Projected, alias map closed, both pins | Complete | `aliases.unknown: field not allowed:` | Complete with extra case |
| Projected, case map closed, both pins | Complete | Complete with extra alias | `cases.unknown: field not allowed:` |
| Projected, both maps closed, both pins | Complete | `aliases.unknown: field not allowed:` | `cases.unknown: field not allowed:` |

Refusals exit 1 with empty stdout and the exact first heading. The raw
candidate already fails at `#InstructionLowering.aliases.length: field not allowed:`
without an extra operand. Each success checks the exact extra field if
present, all nine Right Operand wrappers at the observed priority, and the
independent whole policy after normalizing only those measured differences.

As in [inline Group](upstream-v0.18-group-legacy-admission.md), the
aliases-only projection matches reviewed raw behavior for these three
fixtures. Closing both narrows admission. This is not the
[inline Runtime result](upstream-v0.18-runtime-legacy-admission.md), where
reviewed raw rejected the extra case with a disjunction conflict. None of
these controls approves a historical replacement or covers other masks,
contexts, or selected-owner conflicts.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-right-field-legacy-admission
```

The [driver](../infra/tooling/replay-instruction-right-field-legacy-admission.py)
records 120 full exports and 64 setup/gate calls. Report SHA-256:
`8c5e06c286a9e555dfc25919dcd34122dc145dfba51675d98b359c6ec71e5298`.
The positive replay, production pin, required exporter suite, conformance
baseline and private trace remain unchanged.
