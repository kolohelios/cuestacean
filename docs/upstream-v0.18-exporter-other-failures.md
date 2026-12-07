# #401: Exporter failures outside the instruction targets

The [#401](https://github.com/kolohelios/cuestacean/issues/401) exporter
survey found the **same nine failing tests in four non-instruction targets**
in candidate debug and release. Each passed in reviewed debug. All nine
stop at live Go CUE assertions, not native result or byte comparisons.

## Evidence boundary

The Linux x86-64 survey used Cuestacean
`0fcace0c58cef1704e3483f927a1bb0370f81879`. This classification starts at
`4d37daf71063ea40a41cc2e529350aa4a96a73ec`; the exporter test and tooling
sources did not change between those revisions. The two scratch derivations
use the same staged source, tooling and check phase, with the reviewed
v0.16.1 Go CUE check input replaced by the [fixed v0.18.0 candidate](upstream-v0.18-candidate-cli.md)
in the candidate lane. Both retain formatting and Clippy before the debug
and release `cargo test --offline --all-targets --no-fail-fast` runs. This
is a diagnostic of the required exporter suite, not a replacement check.

Compared by Cargo target and exact test name, excluding targets named
`instruction_*`. The three complete runs have the same 25 non-instruction
targets and 136 test entries. The same explicitly ignored delimiter-emitter
unit test accounts for the one ignored entry in each run.

| Evidence | Cargo exit | Non-instruction outcomes |
| --- | ---: | --- |
| Reviewed debug (`old.build.log`, `514khh471m7hdwc7jgv69lvkbsndh1jc`) | 0 | 135 passed, one ignored |
| Candidate debug (`new.build.log`, `0aqz9yz05k2nlslsgyy6mf7lyq533wd5`) | 101 | 126 passed, nine failed, one ignored |
| Candidate release (same candidate log/derivation) | 101 | Same passing, failing and ignored test identities as candidate debug |
| Reviewed combined run, release section | Not recorded | Timed out during `instruction_binary_runtime`; no reviewed release suite result |

## Exact failure inventory

Every row below is `ok` in reviewed debug and `FAILED` in both candidate
profiles. The locations after each source link are the panic's Rust line;
follow the caller to identify the operand that reached that assertion.

### Container readiness: opposite results in both directions

[`container_readiness.rs`](../bootstrap/spec-export/tests/container_readiness.rs)
checks live `cue export schema.cue program.cue` before the native library and
CLI for each row. The first failures are the original operand and file order;
the [readiness matrix](upstream-v0.18-container-readiness-matrix.md) confirms
these results in the other orders and filenames and identifies six additional
changed inputs beyond the first four suite stops. The pair column denotes two
operands of a disjunction, not a conjunction.

| Test | First disjunction (matrix ID) | Reviewed expectation and result | Candidate assertion path and result |
| --- | --- | --- | --- |
| `list_bounds_not_projected_json_determine_readiness` | `[1,...int]` vs `[1,...string]` (L04) | Complete `{"value":[1]}` | `expected_json`, line 77: export refuses with `incomplete value [1] \| [1]` |
| `productive_recursive_definitions_keep_inherited_closures` | `#R` vs `#S`, with `#R:{children:[...#R]}` and `#S:{children:[...#S]}` (R01) | Complete `{"value":{"children":[]}}` | `expected_json`, line 77: export refuses with `incomplete value {children:[]} \| {children:[]}` |
| `structural_closedness_is_not_definition_identity` | `#D` (`#D:{a:1}`) vs `{a:1}` (S01) | Incomplete | `no_json`, line 72: export succeeds with `{"value":{"a":1}}` |
| `witnesses_preserve_positions_not_just_number_of_open_containers` | `{a:#D,b:{a:1}}` vs `{b:#D,a:{a:1}}`, same `#D` (W04) | Incomplete | `no_json`, line 72: export succeeds with `{"value":{"a":{"a":1},"b":{"a":1}}}` |

The first two are incompleteness where the test expects a concrete value,
not conflicts. The last two fail on successful exit, before the test checks
for empty stdout or an incomplete diagnostic. These are export readiness
changes for alternative tails or closed/open records with equal visible JSON;
the observations do not establish a common upstream evaluator mechanism.

### Pratt: real raw-source refusals, including one wrong phase

The raw helpers stage the [schema](../bootstrap/schema.cue),
[47-slot bridge](../bootstrap/pratt-lowering-fragments.cue),
[selector](../bootstrap/pratt-lowering.cue) and the requested raw owners.
The [body](../bootstrap/pratt-lowering-body.cue) embeds its closed partial
`#PrattLoweringBody` at the root. The candidate's strict embedding keeps
that closure through nesting in the full policy. Admitting those slots in
the bridge does not open the body: it does not own `aliases`, `cases.add`,
`cases.parseMinimum`, or `cases.selectorAction`. The
[closedness reductions](upstream-v0.18-pratt-closedness.md) isolate the rule
without depending on the [add default](../bootstrap/pratt-add-policy.cue) or
[table comprehensions](../bootstrap/pratt-lowering-tables.cue).

| Target / test | First failing call and assertion | Classification |
| --- | --- | --- |
| [`pratt_policy.rs`](../bootstrap/spec-export/tests/pratt_policy.rs) / `complete_independent_trees_native_cli_oracle_and_closed_helpers` | Line 387's `go("export", renamed body + raw add + raw tables, false, false)`, at `parsed`, line 192. Standalone owner comparisons passed; the first whole-policy export is the renamed body variant. The later unrenamed, forced and materialized checks do not run. | **Raw fixture rejection** where complete default policy JSON is expected. Not a failed rename assertion or a tree mismatch. |
| `pratt_policy` / `profiles_work_guard_setup_errors_and_recovery_do_not_fallback` | Line 631's `raw(false, false)` (unrenamed body + add + tables), at `parsed`, line 192. The native work-limit, unsupported combination and malformed preference checks have already passed; the final native add recovery assertion is later. | **Raw fixture rejection**, not a limit, setup or native fallback failure. |
| `pratt_policy` / `all_47_required_slots_are_incomplete_without_raw_provider_filling` | Line 503's `go("export", ...)`, at `failed`, line 203, in the whole-owner omission loop. All 47 **JSON slot deletions** already passed `cue eval` and incomplete `cue export` in both orders. Omitting the body first still reports `cases.action: incomplete value` on both pins. The failure is the second omission, **add**, leaving raw body and tables; the tables omission and unknown-helper control are later. | **Wrong phase**: nonzero exit and empty stdout passed; instead of `cases.add: incomplete value`, the candidate reports closure errors (`aliases: field not allowed`, `cases.add: field not allowed`, and errors under the two table cases). This is not evidence that any of the 47 JSON deletions produced the wrong result. |
| [`pratt_tables.rs`](../bootstrap/spec-export/tests/pratt_tables.rs) / `complete_go_policy_keeps_raw_defaults_and_requires_every_provider_slot` | Line 274's first `policy(Some(("raw-tables.cue", TABLES)), false, false)`, at `parsed`, line 62. Native table DATA was produced, but the call with that JSON as provider, the context cases and the missing-table-slot loop have not run. | **Raw fixture rejection** before the raw-vs-materialized comparison, not a standalone table failure. |

The three positive raw calls exit 1 without JSON. They report `aliases:
field not allowed` and `cases.add.field: field not allowed` within the
empty disjunction for `cases.add`, plus errors in `parseMinimum` and
`selectorAction`. The opcode conflicts for discarded alternatives do not
prove a preference-selection change. The wrong-phase case instead rejects
`cases.add` itself with the raw add owner absent.

A host replay with just the two already-realized Go executables confirmed
these boundaries. With a fresh scratch directory, private HOME and unusable
PATH, stage the original operands under the test helper's names and export
with the schema, bridge and selector first and the supplied owners in test
order. Use the exact test rename for the renamed-body call;
use `raw-tables.cue` in the table test. The three complete reviewed calls
returned 15,651 bytes each (40 cases, seven aliases, `cases.add.op` =
`concat`); the candidate refused all three. Dropping only the body or only
the add reproduced the omission outcomes above. A separate standalone
`native-policy-package.cue` plus table owner export returned the same 3,923
raw bytes on both pins. The passing `actual_three_comprehensions_complete_independent_module_and_oracle`
test also checks `jq -S` Go output against native bytes. **No failure here is
merely byte drift.** The [opt-in Pratt verifier meet](upstream-v0.18-policy-verifiers.md#opt-in-closed-meet-replay)
is separate evidence and was not used to stage the inventoried tests.
The [whole-owner phase replay](upstream-v0.18-pratt-owner-phases.md) checks
all three omissions on the original and separately staged routes. The
[positive consumer replay](upstream-v0.18-pratt-consumers.md) compares the
renamed, contextual, and native-placed routes without substituting a fully
materialized policy for a live owner.

### Scalar defaults: opposite result at lexical admission

[`scalar_defaults.rs`](../bootstrap/spec-export/tests/scalar_defaults.rs),
`adjacent_bottom_like_spelling_is_not_an_unmarked_top_alternative`: the first
`cue export z.cue a.cue` in the test exits **successfully**, so `failed`
panics at line 80. The expected token diagnostic, Go `eval`, native rejection
and spaced-spelling control are not reached by this candidate test. The
[native lexer](../bootstrap/spec-export/src/parser.rs#L250) independently
rejects adjacent `_|`; that is not the assertion that failed.

In a separate public CLI replay with private homes and an unusable `PATH`,
`z.cue` contained only `package scalarprobe` plus LF and `a.cue` contained
the same header followed by `{v:(_|*1)}` plus LF. In both argv orders,
reviewed `export` and `eval` exited 1 with empty stdout and
`illegal token '_|'; expected '_':`. Candidate `export` and `eval` both
exited 0 with empty stderr, yielding JSON `{"v":1}` and `v: 1` respectively.
With `{v:(_ | *1)}`, both commands succeeded on both pins with identical
output. The adjacent spelling now behaves like the spaced top/disjunction
expression in this probe. This is lexical admission drift, not a change to
which value is preferred after the spaced expression is admitted, and not
just different wording for a rejection.

No build, fixture edit, expectation change, or pin change was made for this
classification. Keep raw-provider versus materialized comparisons and
missing-provider phase checks separate; neither a closed-meet proof nor a
host CLI replay qualifies the unchanged candidate suite.
