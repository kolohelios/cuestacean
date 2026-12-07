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
The companion replay below checks that second phase.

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

## Native selector byte limit

The separate `cue-v018-candidate-instruction-core-typed-replay` package
reuses the exact forward Core tuple and all ten gates. It changes only
`cases.text.args[1].field` in the independent Core body. The reviewed raw and
candidate staged full exports both preserve all five test strings. Each
complete stdout goes unchanged to the existing native `bootstrap-codegen`
with the three-rule PROGRAM from the [Core verifier](../infra/tooling/nix/instruction-core-cases-controls.nix).
The original candidate full route still refuses at alias closedness and
never supplies compiler input.

| Selector | UTF-8 bytes | Unicode scalars | Native result, both lanes |
| --- | ---: | ---: | --- |
| `field` (restored) | 5 | 5 | Emits identical Rust including `runtime::text(node, "value")` |
| 128 ASCII `x` | 128 | 128 | Passes length validation; fails later field lookup |
| 129 ASCII `x` (original Go acceptance fixture) | 129 | 129 | Refuses at `selector must contain 1..=128 bytes` |
| 64 `é` | 128 | 64 | Passes length validation; fails later field lookup |
| 64 `é` followed by `x` | 129 | 65 | Refuses at `selector must contain 1..=128 bytes` |

The same PROGRAM is used for every row. It supplies only the original text
instruction field, so the 128-byte cases are not successful code generation:
they reach the distinct `field … must be a string` error. Every rejection
exits 2 with empty stdout. The UTF-8 pair distinguishes bytes from scalar
count. Compiler statuses and streams match across both lanes. In a separate
comparison, undoing the tested selector change after successful Go export
recovers the independently recorded canonical full-policy digest.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-core-typed-replay
```

The [driver](../infra/tooling/replay-instruction-core-typed.py) records 57
reviewed and 62 candidate calls plus ten compiler invocations. The strict
Linux sandbox and forced rebuild match the isolated host report, SHA-256
`afb1be7d47c2fd78d349fcb214421c5046cc094d3215ec4abd6b799827b95dad`.
No required assertions or compiler, oracle, baseline, or trace routing change.
