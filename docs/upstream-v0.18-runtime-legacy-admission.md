# #401: Historical inline Runtime admission controls

The opt-in `cue-v018-candidate-instruction-runtime-legacy-admission` uses
the [historical inline Runtime tuple](upstream-v0.18-runtime-legacy.md) at
zero mask and original Right priority. The original context is
`#InstructionLowering & {cases:{}}`, not the standalone Group selector.
Module and Runtime are inline; Group, R and Right are live. Each pin exports
and imports its own Binary Tables. Before the full matrix in each order,
the original nine gates run: Right, R, Group, Binary Tables, Core and the
four Module gates. The first four use the original historical bridge.
Neither extras nor projected operands enter the gates.

Both extra-field trials preserve the zero-mask context and add one operand:
`aliases.unknown: "unaryRuntime"` or `cases.unknown: {op: "text", value: "unused"}`.
The reverse order reverses the complete file list. All four projected forms
use the Binary alias comprehension **and** eight explicit forwards to the
live Group cases instead of embedding the Group case map. The fully closed
form is byte-identical to the historical positive replay's stage.

| Full bridge | Zero mask | Extra alias | Extra case |
| --- | --- | --- | --- |
| Original, reviewed | Complete | `aliases.unknown: field not allowed:` | `cases.unknown: 11 errors in empty disjunction:` |
| Original, candidate | Raw alias refusal | Raw alias refusal | Raw alias refusal |
| Projected, neither map closed, both pins | Complete | Complete with extra alias | Complete with extra case |
| Projected, alias map closed, both pins | Complete | `aliases.unknown: field not allowed:` | Complete with extra case |
| Projected, case map closed, both pins | Complete | Complete with extra alias | `cases.unknown: field not allowed:` |
| Projected, both maps closed, both pins | Complete | `aliases.unknown: field not allowed:` | `cases.unknown: field not allowed:` |

Refusals exit 1 with empty stdout. The reviewed raw case refusal must also
include `cases.unknown.op: conflicting values "call" and "text":`. The candidate
raw refusal starts at `#InstructionLowering.aliases.length: field not allowed:`
and says nothing about extra-case admission. Successes match the independent
whole-policy digest after checking and removing only the exact added field.

Unlike [inline Group](upstream-v0.18-group-legacy-admission.md), inline Runtime
already rejects this extra case on the reviewed raw bridge. Closing only
aliases in the projected Runtime bridge admits it. Closing both maps matches
these three raw accept/refuse outcomes but turns the case conflict into field
rejection. This is not diagnostic parity or approval to replace the original
bridge. Other masks, priorities, contexts, and selected-owner conflicts are
outside this control.

## Separating Group forwarding from closure

The replay also runs five additional bridges on the same operands. Four
project Binary aliases but **keep** the original Group case embedding; they
vary the two outer closures exactly as in the forwarded matrix. The fifth
changes only the Group embedding to its eight forwards, leaving the original
Binary alias embedding and both maps unmodified.

- With Group still embedded, reviewed Go keeps the extra-case disjunction
  and its `call`/`text` witness under all four projected closure settings.
  Closing aliases rejects the extra alias; leaving aliases open admits it.
  Candidate Go fails all three fixtures at
  `#InstructionLowering.cases.binaryRuntime: field not allowed:`, including
  the zero mask without any extra field. This is a second embedding refusal,
  not evidence that candidate Go rejects the extra case.
- Forwarding Group alone makes reviewed Go admit the extra case, even with
  the original Binary alias embedding. It still refuses the extra alias.
  Candidate Go still fails all three fixtures at the original alias heading.

The change in reviewed extra-case admission therefore follows Group
forwarding in these controls, not the Binary alias rewrite. Closing the
forwarded case map restores a rejection outcome, not the original
conflict. Both operand orders agree.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-runtime-legacy-admission
```

The [driver](../infra/tooling/replay-instruction-runtime-legacy-admission.py)
records 120 full exports and 40 setup/gate calls. All 100 prior observations
are unchanged. Report SHA-256:
`e7c3e4bb8a3c9a7d7aa0d88dada9078c78acf3d43cc9a670bff26579036adece`.
The positive replay, production pin, required exporter suite, conformance
baseline and private trace remain unchanged.
