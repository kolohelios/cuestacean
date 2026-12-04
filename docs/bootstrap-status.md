# Bootstrap checkpoint and continuation guide

Audited merged checkpoint: [PR #354](https://github.com/kolohelios/cuestacean/pull/354),
commit `d78d962301fd2a161d3c505e2f0267bbd4af2291` on `main`.
This is a restart map, not a compatibility or self-hosting certificate.
Component contracts, source/tests and the [production build definitions](../infra/tooling/flake.nix)
are authoritative. Older counts in milestone documents describe their own cuts,
not today's aggregate. The checkpoint's required `cuestacean validate` check
[completed successfully](https://github.com/kolohelios/cuestacean/actions/runs/46360197331/job/141653385195).
This is merged-revision evidence, not a validation run for subsequent edits.

## Direction and current boundary

Cuestacean targets Rust with executable parser, semantics, solver and generator
machinery progressively expressed in a CUE-hosted DSL. Permanently configuring a
handwritten implementation with CUE is not the end goal. Start with the
[architecture walkthrough](architecture.md) and [DSL/native ownership audit](dsl-boundaries.md).

Keep these four boundaries distinct:

| Boundary | Current production state | What does not follow |
| --- | --- | --- |
| Native runtime | Installed Rust `cuestacean` and `bootstrap-source` execute their supported profiles without invoking Go CUE. The CLI check also excludes pinned Go CUE from its runtime closure. | Full CUE language/CLI parity or Go-free construction. |
| Compiler-policy construction | **Six** complete canonical policy DATA inputs are independently native: AST, meta, scanner, unification, Pratt and instruction lowering. File/vet Pratt overlays are separately assembled from native DATA. | Native evaluation of the full policy schemas or arbitrary late refinement of selected DATA. |
| Compiler/seed construction | **Six** compiler binaries come from **five** isolated constructors: AST/meta share `nativeCodegenCore`; scanner, unifier, Pratt and instruction each have their own. `makeCodegenSeed` joins these and asserts exact membership and provenance; the legacy bundle-backed compiler is verification-only. | Constructor evidence alone is not a fresh recursive audit of the joined build closure, feature checks or full executor bootstrap. |
| Full self-hosting | Not achieved. Rust still owns typed decoders, validation, checked VMs/kernels, value representation and compiler machinery; Go CUE still constructs substantial PROGRAM/schema inputs and supplies independent oracles. | A self-hosted parser/compiler/solver, general constraint solving or a Go-free full build. |

### Executable CUE-owned machinery

The policies below are executable control/layout, not just configuration.
Checked operations and resource enforcement remain native. Paths beginning
`src/` in component contracts are under `bootstrap/executor/`.

| Machinery | Authoritative contracts |
| --- | --- |
| Scanner, Pratt loop, primary dispatch, AST construction | [scanner](../bootstrap/scanner.md), [Pratt](../bootstrap/pratt.md), [primary](../bootstrap/primary.md), [AST](../bootstrap/ast.md) |
| Compiler layout and Rust/module emission | [AST lowering](../bootstrap/ast-lowering.md), [meta lowering](../bootstrap/meta-lowering.md), [scanner lowering](../bootstrap/scan-lowering.md), [unification lowering](../bootstrap/unify-lowering.md), [Pratt lowering](../bootstrap/pratt-lowering.md), [instruction lowering](../bootstrap/lowering.md), [module](../bootstrap/module.md) |
| Scalar domain, dispatch and concrete-output admission | [unification](../bootstrap/unify.md), [integer control](../bootstrap/integer-control.md), [division control](../bootstrap/division-control.md), [sum](../bootstrap/sum.md), [output](../bootstrap/output-control.md) |
| Collection traversal, construction and access | [list evaluation](../bootstrap/list-expressions.md), [record evaluation](../bootstrap/record-expressions.md), [conjunction](../bootstrap/conjunction.md), [indexing](../bootstrap/collection-indexing.md), [optional JSON slices](../bootstrap/optional-slices.md) |

Native policy construction contracts:
[AST](native-ast-lowering-policy.md), [meta](native-meta-lowering-policy.md),
[scanner](native-scan-lowering-policy.md), [unification](native-unify-lowering-policy.md),
[Pratt](native-pratt-lowering-policy.md), [instruction](native-instruction-lowering-policy.md).
Constructor contracts:
[AST/meta core](native-codegen-core.md), [scanner](native-scan-codegen.md),
[unifier](native-unify-codegen.md), [Pratt](native-pratt-codegen.md),
[instruction](native-instruction-codegen.md).
The last constructor is merged production work, not the old #282 pending candidate;
its delivery was [PR #284](https://github.com/kolohelios/cuestacean/pull/284).

The native exporter supplies all **12 AST builder specifications**. Later cuts
also supply canonical [slice lower](native-slice-lower-default.md),
[record/conjunction primary minima](native-primary-minima.md),
[bound/call/list primary minima](native-primary-control-minima.md) and
[index/slice Pratt minima](native-pratt-minima.md).
Those helper cuts do not make their enclosing PROGRAMs or schemas native.
The [delimiter scanner PROGRAM family](native-scanner-program-plan.md) now
constructs five canonical scanner inputs directly from their original CUE pairs.
The required round-trip verifier retains pinned Go and handwritten cursor
expectations; neither feeds the native constructor.

**Post-build AST atom probe ([#427](https://github.com/kolohelios/cuestacean/issues/427)).**
The required `cuestacean-cli` check stages the unchanged `ast-schema.cue` and
`ast-atom.cue` under one local module and invokes the installed frontend with a
package operand, bypassing the two-explicit-file CLI limitation. The production
path is `package::value` → `package_graph::resolve` (including package-header
admission) → `parser::parse_package_entry_file`. The sorted first body,
`ast-atom.cue`, starts with the root embedding `#BuildProgram & {...}`. The
package field parser rejects it at body byte zero (`ordinary file fields
required`) before `generated::execute_json`. The smaller
[#468](https://github.com/kolohelios/cuestacean/issues/468) prerequisite admits
one literal root struct in an import-free package file. A two-file control
compares successful export and a cross-file conflict with pinned Go CUE.
This does not admit definition-backed embeddings or recursive schemas.

The built-frontend round trip remains **unmet**: there is no native builder
output from this route to compile. Pinned Go's builder output and the handwritten
shape are verifier-only. The separate `bootstrap/spec-export` construction and
its compiler/byte checks are unchanged; this probe supplies no seed input and
removes no Go dependency.

**Remaining Go dependencies:** `makeJsonExports` still uses pinned Go CUE for
other scanner and control PROGRAMs, grammar, evaluation/specification inputs, schema
validation and raw override fixtures. It copies native policies/builders and the five delimiter PROGRAMs into
the bundle rather than reconstructing them through Go. Full executor regeneration
still consumes that mixed bundle. Scanner source-feature verification deliberately
uses Go-exported PROGRAM data, outside its native compiler constructor.
Independent upstream comparisons, the public default observer and instrumented
default trace also require Go; the observer/trace are excluded from seed construction.
Do not confuse a Go-backed verifier with a native producer or a runtime dependency.
See the [closure inventory](bootstrap-closure.md) for historical source cuts, but
use `makeCodegenSeed` and the current constructor definitions for today's routing.
No current derivation/store-path totals are asserted here: those vary by pin and root.

### Supported source and important semantics

Read the [expression frontend](../bootstrap/source/README.md),
[CLI contract](cli-compatibility.md), [ordinary file fields](ordinary-file-fields.md)
and [local package/provider contract](vacation-package-loading.md) separately.
Their profiles are not interchangeable.

- **Expression runtime:** null/top, booleans, checked signed-i64 integers,
  quoted UTF-8 strings, scalar types/bounds, eager arithmetic/logical/comparison
  operations and unification; bounded nested closed lists/records, indexing,
  selectors, explicit-endpoint list slices and `and([...])`. CUE owns scanner,
  parser and control programs; no arbitrary precision, rational arithmetic,
  general references, disjunctions or defaults in this expression profile.
- **Public CLI:** bounded `export` of an expression/ordinary-fields `.cue` file,
  explicit `.json` or typed JSON stdin; concrete field/list-index selection;
  `vet -c schema.cue data.json` for scalar, nested closed-record and fixed/typed-tail
  list schemas. Output is JSON only; this is not a general replacement for `cue`.
  Selection evaluates the whole input first, so it cannot hide unrelated failures.
- **Local packages:** explicit `./package` or current package, sibling ordinary
  fields, bounded local module/import graph, export and concrete package vet.
  Header parsing, graph resolution and body evaluation are distinct layers.
  Only admitted local imports are evaluated; recognizing the `list` identity does
  not implement its functions. External packages/registries are excluded.
- **Provider linking:** file-local `alias.#Name` references expand constraints,
  not already exported JSON. Supported cuts include scalar definitions/two-string
  choices; direct imported closed-record meets with open/closed candidates,
  nested records, fixed lists, scalar/record typed tails, provider-local record
  tail names and narrowly scoped dependent integer/`let` offset bounds.
  [PR #351](https://github.com/kolohelios/cuestacean/pull/351) added imported integer
  constraints as provider record fields;
  [#352](https://github.com/kolohelios/cuestacean/pull/352) added preferred currency
  fields in imported records;
  [#353](https://github.com/kolohelios/cuestacean/pull/353) added two/three literal
  string choices there; [#354](https://github.com/kolohelios/cuestacean/pull/354)
  added a single decoded-string exclusion such as `string & !=""`.
  These are syntax/consumer-specific linker admissions, not general defaults,
  disjunctions, exclusion solving or propagation. Entry definitions, arbitrary
  alias chains and general computed dependencies remain excluded; consult the
  provider contract before composing features.

Important invariants: arithmetic checks every i64 intermediate, without backward
propagation; `div/mod` are Euclidean and `quo/rem` truncate toward zero. Children
are evaluated eagerly, left-first, including logical RHS errors. Abstract scalar
constraints may survive internally but exported values must be concrete. Preserve
exact integers in comparisons: never normalize numeric JSON through floating-point
or jq arithmetic. JSON AST APIs additionally admit optional slice endpoints;
source slices still require both endpoints. Immutable closed collection values
are not a mutable reference/solver graph.

### Resource and phase invariants

These are separate budgets, not interchangeable measures or comprehensive hardening:

- Source parsing: 64 AST nodes, 32 recursive expression levels; expression/primary
  control has 4096 steps per frame. Package assembly shares the 64-node allowance
  across siblings and inserted conjunctions, with at most 63 field declarations.
- Default AST evaluation: 4096 cumulative entries and 64 active nodes, shared by
  reference/generated evaluation. Repeat visits charge again; errors restore
  depth, not visits. See [evaluation budget](../bootstrap/evaluation-budget.md).
- Closed values: width 64, value depth 32 and 4096 logical occurrence nodes, with
  immutable certified sharing. [Mixed collections](mixed-collection-values.md)
  share one shape certificate. Record names have separate byte/name checks.
- Scanner, builder and compiler limits remain in their contracts; preserve cursor,
  frame, scope, ownership and completion checks. Do not raise guards to admit an
  unsupported input or reinterpret an eager failure through a graph fallback.
- Explicit CLI JSON: 1 MiB, 64 container levels, unique decoded keys and canonical
  i64 numbers. Vet tail work has a separate shared 16,777,216-unit allowance.
- Package graph: at most 32 packages, 1,024 imports and 16 MiB retained source.
  Each provider shares a 128-node source allowance across files and a 192-node
  allowance after linking. Entry use sites charge a separate 192-node linked ledger
  and cumulative AST-copy bytes. See the loader contract for the separate
  1 MiB staging/copy ledgers and demanded-tail rules; omitted tails do not justify
  skipping admission of unsupported source.

Canonical native helper DATA is a materialized selection, **not** a late-refinement
interface. Open overrides must load the same unresolved raw owners before context;
validate complete provider tuples before composition. Never retry a failed native
selection through Go or substitute a frozen default into a raw context.

## Recent merged milestones

This is selected **historical evidence**, not a growing current-state chronology.
The original checkpoint was [PR #53](https://github.com/kolohelios/cuestacean/pull/53),
commit `aa947f2a`; it established division/remainder and word operators, not today's
restart point. Full intermediate source history remains in version control and
linked component contracts.

| Milestone | Evidence and continuing limitation |
| --- | --- |
| Architecture checkpoint #161 | [Solver spike](solver-spike.md), [closure inventory](bootstrap-closure.md), [ownership audit](dsl-boundaries.md). Solver/default/cycle results are test-only, not runtime capabilities. |
| Native export #169/#171 | [Atom exporter](native-spec-export.md), [builder family](native-builder-family.md). The two-file atom proof and family production cut are distinct; neither proves general schema export. |
| Default research #175–#214 | [Admission inventory](default-export-admission.md), [NO-GO residual design](native-default-admission-design.md), [provenance counterexamples](default-provenance-spike.md), [transparent-wrapper falsification](transparent-preference-fragment.md), [contextual study](contextual-preference-spike.md). Preserve failures and unresolved identity/feasibility/selection obligations. |
| Trace and native scalar experiments | [Public observer](default-observer.md), [batch lifetime trace](default-lifetime-trace.md), [native batch primitive](native-batch-defaults.md), [recursive scheduling](recursive-default-scheduling.md), [equality trace](default-equality-trace.md), [coalescing audit](native-coalescing-audit.md). These do not certify a general preference calculus or partial-vertex equality admission. |
| Bounded native preference admissions | [Tagged struct](tagged-default-admission.md), [scalar policy class](native-meta-lowering-policy.md). Separately reviewed finite cuts, not a redefinition or completion of #175. |
| Six native policy/constructor frontier | [Complete instruction policy](native-instruction-lowering-policy.md), [final compiler contract](native-instruction-codegen.md), [merged PR #284](https://github.com/kolohelios/cuestacean/pull/284). Its merge-commit `cuestacean validate` [completed successfully](https://github.com/kolohelios/cuestacean/actions/runs/45516827921/job/138878293352); the old pending sandbox/release statement is obsolete. |
| Later CLI/package frontier | [CLI](cli-compatibility.md) and [loader/linker](vacation-package-loading.md) contracts, through merged PRs #351–#354 above. These supersede blanket historical statements that all declarations/imports/references/defaults are absent, but only inside their bounded profiles. |

The [upstream conformance inventory](upstream-conformance.md) tracks official
fixtures separately from the locally authored parity suite. Inventory is not
native coverage.

**Vacation/default boundaries:** the unmodified vacation module is checked
against both native and Go CUE export and vet. This covers the bounded provider
profile, not general record solving, defaults, comprehensions, or `list.Sum`.

The broader #175 exporter profile remains held. Contextual selection, use/closure
identity, feasibility and ledger laws are unresolved; eager value/default pairs
have preserved counterexamples. That research is not a global gate on every
bounded compiler-input cut, nor authorization to expand semantics automatically.
[Scanner schema closure](scanner-schema-closure.md), [typed prefix lists](native-prefix-lists.md)
and [container readiness](native-container-readiness.md) likewise do not admit full
optional/range/regex/default schemas. General suspended constraints, cycles and
reference-graph ownership still require design. [Performance results](performance-baseline.md)
are narrow historical measurements, not full-CUE or current vacation performance.

## Build and validation runbook

From the repository root (there is no root flake):

```sh
nix develop ./infra/tooling --command shaka preflight
nix develop ./infra/tooling --command shaka whitespace check
nix develop ./infra/tooling --command cargo test --manifest-path bootstrap/executor/Cargo.toml
nix build ./infra/tooling#exports --out-link result-exports
nix run ./infra/tooling#source -- bootstrap/source/valid/nested.cue
```

`infra/tooling/project.cue` owns Shaka orchestration and generated justfile/workflow;
do not hand-edit generated orchestration. The required GitHub check is
`cuestacean validate`. Preflight includes flake sandbox checks, strict Clippy,
feature profiles, deterministic exports/goldens and pinned upstream comparisons.
The `cuestacean-cli` flake check runs shell/CLI parity, including package,
scalar-link and record-link matrices, and the original vacation package oracle.
Check names describe validation obligations, not proof that a new revision passed.

`CUESTACEAN_BOOTSTRAP_JSON` comes from the devshell/package. **Re-enter the shell
after CUE edits** for fresh exports. Additional `jj` workspaces need an explicit
source root so relative flake filesets include their own `bootstrap/`:

```sh
nix develop "path:$PWD?dir=infra/tooling" --command cargo test --manifest-path bootstrap/executor/Cargo.toml
```

The nested-flake shorthand can resolve filesets to missing `/nix/bootstrap` outside
the main checkout. Never substitute another workspace's stale exports. See the
[tooling notes](../infra/tooling/README.md) for commands; historical compiler counts
there do not override the audited build routing above.

### Artifact and feature policy

- CUE-generated JSON is build-only; handwritten JSON fixtures remain committed.
  Generated Rust stays committed as a review/drift baseline, never a seed input.
- Nix deletes staged JSON/Rust, builds the six native compiler binaries without
  default features, regenerates artifacts using fresh specifications and then
  compiles/tests the executor. The final package still needs the Go-backed parts
  of the export bundle. Constructors must not consume committed generated answers,
  expected results, oracle executables or verifier outputs.
- Seeds interpret policies. Production compiled-lowering drivers share checked
  kernels with reference paths; no native opcode/source-assembly fallback is allowed.
  `source` enables `semantics`; semantics can build without the parser, and
  compiler-only seeds exclude both. Preserve independent feature-isolation checks
  for instruction, meta, AST, scanner, unifier and Pratt lowering drivers.
- Follow the [exact regeneration loops](../bootstrap/generated/README.md).
  New fixtures/compilers need corresponding Nix fixture, generation and drift loops;
  updating a golden alone is not bootstrap validation.

### Test maintenance traps

- Source `valid/` compares upstream results; `conflicts/` and `incomplete/` require
  both tools to fail; `rejected/` may be valid upstream outside the admitted subset.
- Keep independent complete AST/value/error expectations. Reading one policy twice
  or comparing consumers of the same artifact does not independently prove it.
- Preserve diagnostic categories, empty stdout on failure, child/error order,
  missing-provider gates and raw-versus-selected counterexamples. Missing references
  in a schema fixture are setup failures, not successful negative-schema tests.
- When admitting syntax, move obsolete negative fixtures deliberately; update
  reordered-rule fixtures and use `unknownTestKind` for permanently unknown kinds.

## Resume after compaction

1. Read `AGENTS.md`, this map and the relevant contracts; inspect physical cwd,
   current revision, tests and active work rather than trusting old session state.
2. Start from fetched, confirmed merged `main@origin` under the coordinator's
   workflow; update stale `jj` workspaces as needed. A merged PR or pending CI
   result is not a passed validation claim.
3. Choose a bounded vertical slice from an actual remaining consumer/dependency
   or an explicitly agreed compatibility target. For vacation work, audit the
   unchanged module against the provider contract; do not silently replace it
   with an easier fixture. For construction work, distinguish native DATA,
   enclosing PROGRAM/schema export, constructor and recursive closure evidence.
4. Define ownership/interfaces before delegation. Follow `AGENTS.md` for isolated
   workspaces, worker limits, focused review, full pinned preflight/sandbox checks
   and CI-gated publication. Keep slices around 1,500 changed lines including goldens.
5. Pause for ambiguous scope/design, security-sensitive changes or unresolved
   validation failures. Do not infer permission for general defaults/solving from
   a successful bounded cut, raise guards or claim full self-hosting.
