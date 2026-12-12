# #401: Proposed dispositions for exporter differences

**For review, not approval. Keep v0.16.1 required.** This proposal is limited
to the exporter. It does not enable an adapter, change a native expectation,
create a compatibility exception, or decide #368 conformance or the private
trace. The [exporter census](upstream-v0.18-exporter-suite-survey.md) is still
the result for the unchanged candidate Cargo suite. The
[evidence ledger](upstream-v0.18-exporter-ledger.md) describes standalone
qualification, not passed Cargo tests. The candidate-only readiness and lexical
expectations below are approved for the [opt-in Cargo profile](upstream-v0.18-exporter-go-expectations.md)
only. The separately approved [Pratt adapter](upstream-v0.18-exporter-pratt-adapter.md)
is limited to 37 exact calls in an opt-in profile; instruction and promotion
decisions remain separate.

## Readiness: split oracle expectations, not native semantics

The [sandbox evidence](upstream-v0.18-exporter-semantic-drift.md) reproduces
all ten changes with the native CLI. The [typed native replay](upstream-v0.18-exporter-typed-drift.md)
separately verifies the authored API expectations, repeated calls, and CLI
byte equality. IDs refer to the original
source pairs in the [readiness matrix](upstream-v0.18-container-readiness-matrix.md). The complete
`export` output wraps the value below as `{"value": …}`. The four first
stops are **L04, S01, W04, and R01**; the other six are later assertions,
not separate failing Cargo test keys.

| Rust test in `container_readiness.rs` | Recipe | Reviewed Go and native | Candidate Go |
| --- | --- | --- | --- |
| `list_bounds_not_projected_json_determine_readiness` | L04 | Complete `[1]` | Incomplete |
| Same test | L05 | Complete `[]` | Incomplete |
| Same test | L08 | Complete `[1]` | Incomplete |
| `structural_closedness_is_not_definition_identity` | S01 | Incomplete | Complete `{"a":1}` |
| Same test | S02 | Incomplete | Complete `{}` |
| `witnesses_preserve_positions_not_just_number_of_open_containers` | W04 | Incomplete | Complete `{"a":{"a":1},"b":{"a":1}}` |
| Same test | W06 | Incomplete | Complete `{"a":[{"a":1}],"b":[{"a":1}]}` |
| Same test | W07 | Complete `{"a":{"x":[2]},"z":[1]}` | Incomplete |
| `productive_recursive_definitions_keep_inherited_closures` | R01 | Complete `{"children":[]}` | Incomplete |
| Same test | R02 | Complete `{"children":[{"children":[]}]}` | Incomplete |

[`check`](../bootstrap/spec-export/tests/container_readiness.rs) currently
uses one authored `Result<Value, Error>` for its Go, native API, and native
CLI assertions. If a split is approved, keep that expectation for the API,
CLI, and reviewed Go control. Add a separately authored candidate
expectation for these exact recipes only. Select the role from the test
configuration with fixed executable identities, never from a reported error
or a version-dependent retry. Keep both disjunct orders, both file orders,
both filename layouts, native repeated calls, and native CLI byte equality.
An incomplete Go result requires exit 1, empty stdout, and an incompleteness
witness; a failed setup or a type conflict does not satisfy it. A complete
result must equal the whole authored value, not just contain the expected
members. Keep unchanged rows, closed-definition conflicts, productive
recursive controls, and resource failures distinct.

## Lexical admission: keep the original source bytes

For ledger row 41 in [`scalar_defaults.rs`](../bootstrap/spec-export/tests/scalar_defaults.rs),
reviewed Go rejects adjacent `_|` as an illegal token; the native library
returns `Error::Unsupported("value reference or type")`. Candidate Go
accepts the exact source `{v:(_|*1)}` with `v: 1` in `export` and `eval`.
If approved, keep separate candidate expectations for those commands and
both file orders. For `export`, require the complete `{"v":1}` object;
for `eval`, inspect the concrete `v: 1` result rather than parse it as JSON.
Retain the native typed refusal and CLI refusal without JSON, reviewed
lexical refusal (`illegal token '_|'; expected '_':`), native bare-top
refusal, spaced top alternative, and quoted/commented spelling controls.
Do not rewrite whitespace or treat the candidate result as native admission.

## Instruction differences: do not generalize a staged result

- **Missing Core opcode, ledger row 5.** In the
  [Runtime backfill replay](upstream-v0.18-runtime-backfill.md) ([#604](https://github.com/kolohelios/cuestacean/pull/604)),
  `instruction_binary_runtime::true_backfills_explicit_dependency_modes_and_actual_shell_fail_stop_recovery`
  removes `op: "call"` from the live Core text case; the Core owner remains.
  Both ordinary Core gates refuse. The explicit `MissingCore` bypass still
  retains the Runtime gate. On identical staged full operands reviewed Go
  reports `cases.text: incomplete value`; candidate Go fills `call` and
  matches the restored policy. The candidate's raw tuple still refuses at
  alias closedness. Keep the ordinary refusal on both pins. Record any
  approved bypass comparison under this exact mode and operand set. The
  [separate Core backfill](upstream-v0.18-core-backfill.md) uses partial JSON,
  not this live Core mutation.
- **Historical extra case.** The [Right Operand legacy verifier](upstream-v0.18-instruction-right-operand-legacy.md)
  admits the tested `cases.unknown` on reviewed Go with the original bridge.
  Closing the historical case map rejects it even with the reviewed tool.
  This is a restriction of the projection, not a pin-only semantic change.
  The ordinary historical verifier refuses that extra-case selector at
  setup with status 125; only its explicit diagnostic mode tests full
  export. Do not approve a closed historical projection as an
  admission-equivalent replacement. The alias-only host control is evidence
  for that tuple and tested contexts. The separate [inline Group controls](upstream-v0.18-group-legacy-admission.md)
  find the same restriction with the natural selector and original Right
  priority; they do not cover other masks or contexts. The [inline Runtime controls](upstream-v0.18-runtime-legacy-admission.md)
  find a different boundary: the reviewed raw bridge rejects that extra
  case in a disjunction. Forwarding Group alone admits it on reviewed Go;
  closing the forwarded case map refuses it at a different phase. Keeping
  Group embedded still fails on the candidate after alias projection, now
  at `#InstructionLowering.cases.binaryRuntime`. The [inline Right controls](upstream-v0.18-right-field-legacy-admission.md)
  find the Group-like restriction in both priority orders: reviewed raw
  admits the extra case; closing the projected case map does not. The
  tested tuples therefore do not justify one shared historical adapter.
- **Masked headings.** Keep raw alias refusal, a staged enclosing error,
  and an isolated leaf witness separate. For example, the
  [Right Field conflict](upstream-v0.18-right-field-selection.md) needs a
  distinct local-list projection to reach the reviewed leaf. An ordinary
  staged `cases.sum.args: field not allowed:` is not that witness. A typed
  compiler refusal still needs successful whole Go export as its input.

## Review and qualification order

1. Exercise the approved upstream-only readiness and lexical expectations
   in the opt-in profile. Retain the required assertions and v0.16.1 role.
   Review adapter and historical admissions separately; acknowledge the
   bypass-only result without enabling a bypass.
2. Review exact proposed wiring with pinned executables and role-specific
   operands. Prove that wrong roles, wrong tuples, setup failure, and masked
   diagnostics cannot satisfy negative assertions. The [staging helper audit](upstream-v0.18-instruction-staging-contract.md)
   checks bridge replacement and status routing, but does not certify
   executable identity or full tuple admission. Keep raw observations
   separate from staged calls. No fallback to the reviewed executable
   after a candidate result.
3. Run both complete exporter profiles with the reviewed control and every
   approved candidate assertion in place. Reconcile by target and test,
   and inspect the later assertions, not only the original first stops.
   Complete the [promotion checklist](upstream-v0.18-promotion-review.md)
   separately for closure, conformance, and instrumented consumers before
   considering any required pin change.
