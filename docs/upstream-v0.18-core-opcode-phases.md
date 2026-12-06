# #401: Core opcode refusal phases

The [exporter census](upstream-v0.18-exporter-instruction-failures.md#binary-tables-and-core)
recorded a status-only failure in
[`go_opcode_shape_rejections_are_separate_from_typed_selector_limit`](../bootstrap/spec-export/tests/instruction_core_cases.rs).
The later [host replay](https://github.com/kolohelios/cuestacean/issues/401#issuecomment-7464627195)
located the failure in the final Go export. The opt-in
`cue-v018-candidate-instruction-core-opcode-replay` package checks that
boundary and the separate opcode leaf. It is a diagnostic, not a qualification
of the staged full-policy rejection or a change to the exporter tests.

## Separate shape, full composition and leaf checks

The replay transcribes the independent 16-case Rust DATA expectation. Each
lane exports and places its own Binary Tables. Each full case runs the original
ten gates in order: Core shape, Right, Binary Tables, R, Group, Runtime and
the four Module helpers. The opcode mutations also pass their original
standalone Core shape exports. A malformed `cases.text.args: {}` refuses
at that shape check on both pins, as a struct/list mismatch. No full export
is treated as evidence for that shape refusal.

| Input | Reviewed full export | Candidate raw full export | Candidate staged full export |
| --- | --- | --- | --- |
| Unknown `cases.text.op` | Exit 1, root opcode conflict present | Exit 1, alias closedness | Exit 1, root opcode conflict present; fewer disjunction errors |
| Unknown `cases.text.args[0].op` | Exit 1, `cases.text: 9 errors in empty disjunction:`; no nested opcode line | Exit 1, alias closedness | Exit 1, `cases.text.args: field not allowed:`; no nested opcode line |
| 129-byte `cases.text.args[1].field` | Complete export | Exit 1, alias closedness | Same full JSON value as reviewed |
| Repaired first opcode (`path`) or valid substitute (`text`) | Complete exports | Exit 1, alias closedness | Same full JSON values as reviewed |

Every refusal has empty stdout. Raw candidate closedness begins
`#InstructionLowering.aliases.length: field not allowed:` after the ten gates,
including for the positive controls. The staged call replaces exactly the
original bridge operand with the [existing closed meet](upstream-v0.18-instruction-verifier-survey.md).
It does not change the Core body, provider gates, selector, or operand order.
The three successful staged outputs compare as complete JSON values; their
stdout bytes are not identical to reviewed. The 129-byte case still tests
**Go acceptance**, not the independently owned typed compiler length limit.

The isolated lane loads the original `schema.cue` and the same Core JSON,
with only this projection and selector `-e 'cases.text.args[0]'`:

```cue
package bootstrap

cases: text: args: [#LoweringExpression, ...]
```

Both pins return `{"op":"path","value":"node"}` for the repaired body and
`{"op":"text","value":"node"}` for the valid alternative. Both refuse the
one-leaf `unknownCoreOpcode` mutation at exit 1, with empty stdout and this
exact semantic line:

```text
cases.text.args.0.op: conflicting values "path" and "unknownCoreOpcode":
```

The `text` control prevents mistaking the projection for a requirement that
this slot literally use `path`. The isolated leaf witness shows what the
unchanged generic expression schema refuses at that slot. It is not composed
into the full-policy export and cannot replace the full route or its missing
leaf diagnostic. Neither candidate full-export refusal demonstrates that
exact field; the staged refusal is tied to the mutation by the matched
positives, not by a leaf message.

## Reproduction

From the repository root, realize the opt-in package with the locked tools:

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-core-opcode-replay
```

The [driver](../infra/tooling/replay-instruction-core-opcodes.py) emits
`phases.json` with role, ordered argv (operand basenames), input and stream
hashes, status, and the checked diagnostic lines. It fails on setup or process
errors, unexpected status/streams, missing witnesses or changed positive
values. On x86-64 Linux, the strict sandbox build/rebuild and a separate
network-isolated host run matched byte for byte: 63 reviewed and 68 candidate
calls, including the original 38 calls per pin. The report SHA-256 is
`d6caf4664d9589705d94c5c8e9b4bda3f536ea1a75da64356c9a04608cfac01d`; NAR
`sha256-+osT0KDpc1Pq1TM0Ve+Frsm15ci6cMA7YyFm5+cJZv8=`. This does not run
Cargo, native compilers, the research suite, or the private trace. No pin,
baseline, required assertion, or general compatibility claim changes.
