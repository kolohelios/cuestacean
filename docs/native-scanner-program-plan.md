# Native delimiter scanner PROGRAM construction (#422)

The five canonical delimiter PROGRAMs are constructed by the internal
`cuestacean-spec-export --scanner-delimiter SCHEMA PROGRAM` route. The packaged
frontend does not gain this schema evaluator. The [AST atom frontend probe](bootstrap-status.md)
is a separate post-build milestone. The production inventory below was the starting
point audited at `09f5e2b938e662bc8b9a0cb949d21e3335a5607c`.

## Production inventory

The live inventory is [`bootstrap-export-fixtures.nix`](../infra/tooling/nix/bootstrap-export-fixtures.nix) plus its explicit scanner, builder, lowering and control registrations. [`bootstrap-exports.nix`](../infra/tooling/nix/bootstrap-exports.nix) is the mixed bundle producer; [`bootstrap-export-fixture-selection.nix`](../infra/tooling/nix/bootstrap-export-fixture-selection.nix) and [`bootstrap-export-inputs.nix`](../infra/tooling/nix/bootstrap-export-inputs.nix) select definition closures and providers. The table describes routes, not a store-path or closure count.

| Family still using Go in construction | Source owners and requirements | Consumers |
| --- | --- | --- |
| Scanner PROGRAMs, including file/package scanners and scanner variants | `scanner-schema.cue`, each `#ScanProgram` source, selected scanner/file/decimal/string fragments. Go resolves definitions, recursive closed sums, optional fields, bounds, regex and the local `else` default before concrete export. | Scanner codegen and interpreter; generated scanners in the frontend. |
| Pratt, primary and file/vet control PROGRAMs | `schema.cue`, control files and matching fragments; several use native minima as inputs, not replacements for enclosing Go assembly and schema admission. | `bootstrap-pratt-codegen`, compiled/interpreted parser controls. `grammar` and `vet-grammar` are separate Go-exported configuration and are decoded by the parser. |
| Evaluation rules and unification/other runtime control PROGRAMs | `schema.cue`, evaluation, runtime control files and fragments; typed rule/operation closure and complete concrete export. | Evaluation and unification generators and their reference interpreters. |
| Expression PROGRAM fixtures and alternate/raw compiler inputs | `schema.cue` and per-fixture cuts, including raw lowering overrides and instruction/provider context paths. Some are test inputs, not production runtime modules, even when built inside the combined bundle. | Source/value/codegen regressions, regeneration variants and raw policy comparisons. |

Six canonical compiler policy DATA inputs, the AST builder family, and file/vet Pratt policy overlays have native copy routes. They do not make the schemas or remaining PROGRAM routes native. Invalid-fixture Go invocations in the mixed bundle are verification obligations despite currently sharing the construction derivation. Standalone scanner feature checks intentionally retain independent Go PROGRAM exports; do not infer their removal from a bundle copy change. [`executor-build.nix`](../infra/tooling/nix/executor-build.nix) owns regeneration and [`codegen-seeds.nix`](../infra/tooling/nix/codegen-seeds.nix) owns compiler provenance.

## Choice: five delimiter scanner PROGRAMs

Select the unchanged `group-open`, `list-open`, `list-close`, `record-open`, and `record-close` sources. Each needs precisely itself and [`scanner-schema.cue`](../bootstrap/scanner-schema.cue), with no fragments or imports. The [scanner schema extraction](scanner-schema-closure.md) already established `group-open` as a useful two-file characterization. The other four add both advance/flag orderings and an explicit rejection branch, without a new schema or execution interface. Pinned Go exports of the five pairs at the audit revision materialize version 1, one `if` statement and byte operands 40, 91, 93, 123 and 125 respectively. Four omit `else` in source and export `[]`; `record-open` retains its explicit reject branch.

- **Whitespace and word/operand trivia:** greater fanout but would add shared fragment definitions, loops, character predicates and, for the derived programs, `list.Concat`. Keep this as a later scanner candidate, not a goal of the first cut.
- **Pratt minima or grammar:** more native minima alone would still leave the enclosing PROGRAM assembly in Go; replacing a full control route would require more source owners and context contracts than delimiter programs.
- **Evaluator or unifier:** central, but the initial proof would have to cover more executable schemas, variants and admission boundaries at once.
- **AST atom or another helper DATA slice:** native atom construction already exists in `spec-export`. Getting the installed frontend to consume that source is useful but would not remove a new Go constructor edge. Delimiter PROGRAMs actually drive five production scanner codegen invocations.

## Admission and ownership

Use the isolated `bootstrap/spec-export` boundary, with explicit scanner-profile selection and normal same-package parsing of two raw files. The schema file supplies definitions and the PROGRAM file supplies one literal root meet; the ordinary two-argument exporter retains its rules. Admit finite literal body graphs shaped by the actual schema: the selected root embeds `#ScanProgram`; `if` uses `byteIn` and literal lists; leaf statements are `advance`, `setFlag` and `reject`. At the initial demanded PROGRAM boundary, exclude loops, other predicates, arbitrary imports, source-level computed values and extra declarations. Profile rejections are not claims about what Go accepts.

The unchanged whole schema still has to parse and its definitions and references must be admitted and checked, including dormant branches. Reuse finite definition identities and closed schema meet; do not unroll recursive types eagerly. Review support for the schema's actual `uint` and literal upper bounds, optional `ahead`, required list prefix/typed tails, scalar bool and string exclusion, and the exact single-Unicode-scalar regex. Dispatch only where the parsed literal `op` proves a unique schema alternative; alternatives must come from source, not a Rust opcode table. Unsupported schema forms, overlapping or unresolved dispatch, and admission of dormant definitions are explicit design-review gates; if the unchanged schema cannot be handled within this profile, stop and split a prerequisite rather than dropping constraints.

For the unambiguous `else: *[] | [...#ScanStatement]` at a demanded `if`, verify the typed tail and default come from the raw schema. With no supplied field, select the complete empty list only at export demand; with a supported explicit nonempty list, meet the raw alternatives and retain the list. Missing schema, unknown definitions, invalid explicit `else`, incomplete required data or exhaustion must not trigger a retry, default backfill, or upstream fallback. No nested marks, default-bearing definition reuse or residual/identity law is inferred; [#293](https://github.com/kolohelios/cuestacean/issues/293) stays separate. A selected `else: []` is materialized DATA and is never a context input. Independent context tests use a fresh raw program with the same schema.

The CUE source remains the owner of executable cursor control, op order, literal operands, and the schema constraints/default. The native exporter owns bounded parsing, finite scoped reference/constraint handling, and checked encoding. The existing scanner decoder validates the resulting typed PROGRAM independently. The native compiler and generated/interpreted scanner routes retain their current policy selection, cursor checks and fuel semantics. Do not add a second scanner interpreter, hardwire a delimiter recognizer, or use native runtime validation as a replacement for schema evaluation.

Keep the exporter's aggregate 64 KiB input, 4,096 tokens, 2,048 syntax nodes,
4,096 evaluation work units, and 64 KiB output ceilings, and existing depth, string-copy and scanner decoder/runtime guards; charge recursive demand and trying alternatives to the same ledger, with tests for the exact limit and one beyond. Report setup and syntax, unsupported profile, invalid/schema conflict, incomplete demanded data, and limit failures as distinct phases; no partial published JSON. Keep the raw inputs and artifact naming out of semantic dispatch, and verify order/rename invariance.

## First #471 probe: syntax and shallow tags

The test-only parser path reads both original files for every delimiter PROGRAM,
in both orders. It preserves optional fields, `uint`, literal upper bounds, the
single-scalar pattern, and both raw `else` alternatives in the existing syntax
arena. It does not run the new syntax through the ordinary exporter. The
required `native-spec-tests` check also compares the five original pairs with
independently written complete PROGRAMs using pinned Go CUE.

The scanner predicate and statement unions have disjoint literal `op` tags in
the parsed schema, including multiple literal tags on one predicate branch.
The proof stops at the record boundary instead of traversing recursive payloads;
an overlapping tag or cyclic alias cannot yield an index. In a later demand
implementation, tag evidence may rule out alternatives but cannot replace
reference expansion: preserve the closure identities on the chosen branch's
reference path. The probe does not yet implement that demand interface, optional
field meets, or `else` selection. That first probe did not remove a production edge.

## Demand prototype (test-only)

The opt-in test entry reuses the existing evaluator's definition expansion,
closure groups, and materialization. It evaluates all five raw pairs in both
orders and tests explicit `else` values, omitted `else`, and a tightened raw
schema bound. The empty-list preference is selected at the individual field
demand, not stored as selected input data. The ordinary exporter does not
select this entry.

The test entry checks every definition before demand, including unused
ones. It admits records, typed lists, the scanner scalar constraints and
optional scalar fields; checks literal tag sets for overlap; and rejects
cycles in union heads that follow aliases without crossing a data boundary.
Recursive references under fields and typed lists are not unfolded during
admission. The check uses the same work allowance as demand. Negative tests
mutate dormant definitions, so a good demanded branch cannot hide an invalid
schema shape.

The demand probe admits one literal `if` with a `byteIn` condition and
`advance`, `setFlag`, or `reject` leaves. The candidate must supply the tags;
a schema-supplied tag cannot choose a branch. At a record demand the evaluator
uses the proved-disjoint literal tags to choose a direct schema arm, leaving
its reference path intact so ordinary expansion still assigns closure groups.
The guard and the tag lookup charge the same work ledger as evaluation.
Alias, altered-delimiter, and closed-field controls exercise this path.

The required `delimiter-scanner-round-trip` check exercises all five raw pairs
plus a changed group-open delimiter. A focused, test-only emitter makes two
forward exports and one reversed export and compares bytes. The verifier checks
complete JSON against pinned Go CUE, compares repeated formatted compiler output
with Go-fed output and the five committed Rust baselines, then executes the
fresh generated scanners and the interpreter against independent cursor, flag
and rejection expectations. The probe's build closure excludes Go and the
scanner compiler; the latter consumes its outputs only on the verifier side.
The verifier compares the separate #471 test emitter against the production
artifacts, then consumes the production artifacts for JSON, Rust and cursor
checks. It records the five production roots and asserts their closure excludes
Go CUE, the compiler and the test emitter. No verifier output feeds the bundle.

## Routing and delivery gates

1. [#471](https://github.com/kolohelios/cuestacean/issues/471) owns `bootstrap/spec-export` and its isolated tests. First review the admitted schema and bounded demand interface; then build a test-only native raw-pair export. Split parser/schema admission and demand/proof if needed; aim for 800–1,400 changed lines per coherent slice. If a new reusable semantic law is needed, stop for review. No production selection in this slice.
2. [#472](https://github.com/kolohelios/cuestacean/issues/472) owns the exact Nix source cuts and production registration in `infra/tooling/nix/`, verifier wiring, and bootstrap/scanner contract updates. Aim for 400–1,000 changed lines including receipts and test code. The standalone native producer takes only the exporter and an exact schema-plus-program cut per member (and ordinary pinned build tooling). Make the mixed bundle copy just those five selected JSON outputs before Go selection; retain the other entries, independent raw oracle and invalid paths. Reuse the current JSON transport and seed compiler. [#362](https://github.com/kolohelios/cuestacean/issues/362) is not a prerequisite.

Independent expectations must specify full PROGRAM trees and scanner observations (offset, flag, rejection reason) before comparing with pinned Go. For each original pair, check zero/matching/nonmatching and nonzero cursor positions against the generated and interpreted routes; include a raw altered-byte control that changes the recognized delimiter. Compare raw omitted/explicit-empty/explicit-nonempty `else` and an invalid explicit replacement. Exercise schema-only, missing schema, wrong op/closed field, incomplete condition, negative/128 byte, empty required prefix, lookahead 64/65 and resource limits; for out-of-profile controls distinguish native unsupported from an evaluated schema conflict, and keep Go-only schema coverage for other branches. Two executions of one artifact are not independent evidence.

Require repeated deterministic native exports and generated Rust with pinned formatting, exact whole-bundle JSON byte comparison to the old production route, and regeneration/drift checks against committed Rust. Expected trees, Go results, prior bundle outputs, and committed Rust belong only in verification, not producer or seed inputs. Check feature isolation and six-binary seed provenance. Inspect fresh producer `.drv` closures for absence of Go/source, combined exports, full executor, and oracle/result inputs; separately attest the scanner compiler plus its native policy and these PROGRAM roots. Demonstrate a real strict-sandbox BUILD and forced REBUILD of those roots and affected consumers. Compare public output identities across the three supported systems, then require focused design/implementation review, full pinned Shaka preflight and protected CI through an exact validated-head/merged-tree check.

**Production boundary:** the five canonical schema+PROGRAM exports no longer invoke Go to construct their JSON, and can be regenerated in the isolated native producer/compiler path. The mixed bundle still uses Go for other scanner/control/rule/grammar exports and fixtures. Pinned Go remains the independent schema and byte oracle. The installed Rust runtime already has no Go fallback; neither its supported source language nor the recursive closure of the entire bootstrap becomes Go-free by this cut.
