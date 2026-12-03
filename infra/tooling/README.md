# Development tooling

This project owns the pinned Nix, Rust, Go CUE and Shaka environment and the
build definitions for Cuestacean's bootstrap and public CLI. From the repo root:

```sh
nix develop ./infra/tooling#ci --command shaka preflight
nix build ./infra/tooling#cuestacean --no-link
nix run ./infra/tooling#source -- bootstrap/source/valid/nested.cue
```

`#ci` contains the orchestration and lint tools used by the required
`cuestacean validate` workflow. Nix checks build with their own sandbox inputs.
[`nix/dev-shells.nix`](nix/dev-shells.nix) defines both shells; the flake
supplies their pinned packages and the development-only research inputs.
Use `nix develop ./infra/tooling` for the developer shell, which provides
`CUESTACEAN_BOOTSTRAP_JSON` for Cargo. Re-enter it after editing CUE specifications
so tests use fresh build inputs.

## Build and validation boundaries

- [`nix/spec-exporter.nix`](nix/spec-exporter.nix) defines the native
  specification exporter and its separate fixture- and oracle-backed test
  build. The flake shares one exporter constructor per system.
- [`nix/ast-atom.nix`](nix/ast-atom.nix) preserves the original two-file native
  atom export and its independent closure and tagged-default checks.
- [`nix/ast-builders.nix`](nix/ast-builders.nix) exports the exact AST builder
  family natively. Its separate verifier compares pinned Go CUE exports and
  generated Rust without making either an input to the native producer.
- [`nix/slice-lower.nix`](nix/slice-lower.nix) exports canonical slice-lower
  DATA from exactly two CUE files and exposes the producer’s build closure.
  [`nix/slice-lower-check.nix`](nix/slice-lower-check.nix) independently checks
  that closure, the provider routes, and the resulting PROGRAMs.
- [`nix/primary-minimum.nix`](nix/primary-minimum.nix) defines the native
  record, conjunction, primary-control, and Pratt minimum producers. Each
  instance retains its own two-file source set and build closure.
  [`nix/primary-minima-check.nix`](nix/primary-minima-check.nix) verifies the
  record and conjunction producer closures and their PROGRAM outputs.
  [`nix/primary-control-minima-check.nix`](nix/primary-control-minima-check.nix)
  verifies the bound, call, and list producers separately, including their
  sibling exclusions and PROGRAM comparisons.
  [`nix/primary-minima-runtime.nix`](nix/primary-minima-runtime.nix) installs
  the record/conjunction and primary-control proof outputs in check-only
  executor builds for compiled and interpreted runtime tests.
  [`nix/pratt-minima-evidence.nix`](nix/pratt-minima-evidence.nix) defines the
  functional proof and its exact fixture and baseline inputs.
  [`nix/pratt-minima-runtime.nix`](nix/pratt-minima-runtime.nix) stages the
  base, index, and slice rows from that proof without depending on the separate
  closure attestation. [`nix/pratt-minima-check.nix`](nix/pratt-minima-check.nix)
  attests each producer separately and publishes those receipts with the
  functional evidence.
- [`nix/ast-integer-policy.nix`](nix/ast-integer-policy.nix) defines the
  two-file native AST integer policy producer and its build closure.
  [`nix/ast-integer-policy-check.nix`](nix/ast-integer-policy-check.nix) checks
  that closure and compares the canonical and raw routes against pinned Go CUE
  and the generated Rust baselines.
- [`nix/unify-lowering-policy.nix`](nix/unify-lowering-policy.nix) defines the
  native unifier policy DATA producer, its exact source set, and its build
  closure. The independent verifier still uses the same composition helper.
  [`nix/unify-policy-oracle.nix`](nix/unify-policy-oracle.nix) owns the raw
  Go CUE comparisons and the exact override fixture set.
  [`nix/unify-lowering-policy-check.nix`](nix/unify-lowering-policy-check.nix)
  runs those comparisons, closure exclusions, and negative and mutation checks.
- [`nix/pratt-lowering-policy.nix`](nix/pratt-lowering-policy.nix) constructs
  canonical Pratt policy DATA and the file/vet overlays. Each overlay keeps its
  own two-file source set. [`nix/pratt-lowering-policy-check.nix`](nix/pratt-lowering-policy-check.nix)
  separately verifies the canonical policy, raw override, and source mutations.
- [`nix/scan-lowering-policy.nix`](nix/scan-lowering-policy.nix) assembles
  the native scanner policy from its flow, predicate, and advance modules.
  Its exact source set, composition helper, and build closure remain separate
  from PROGRAM verification, which lives in
  [`nix/scan-lowering-policy-check.nix`](nix/scan-lowering-policy-check.nix).
- [`nix/ast-lowering-policy.nix`](nix/ast-lowering-policy.nix) composes
  the native AST body and integer policy DATA without consuming raw override
  or verifier inputs. [`nix/ast-lowering-policy-check.nix`](nix/ast-lowering-policy-check.nix)
  separately checks both routes, source mutations, and the build closure.
- [`nix/meta-lowering-policy.nix`](nix/meta-lowering-policy.nix) composes
  the native meta body and both alias modules, with a separate build closure.
  [`nix/meta-policy-oracle.nix`](nix/meta-policy-oracle.nix) checks the canonical
  and raw policy routes and the missing-provider cases.
  [`nix/meta-lowering-policy-check.nix`](nix/meta-lowering-policy-check.nix)
  runs those comparisons, mutation and rejection tests, and closure checks.
- [`nix/instruction-lowering-policy.nix`](nix/instruction-lowering-policy.nix)
  assembles the canonical instruction policy from its native providers. Its
  bounded composition helper is also used by the separate verifier.
  [`nix/instruction-lowering-policy-check.nix`](nix/instruction-lowering-policy-check.nix)
  checks the producer closure and runs the canonical Go comparison and independent proof.
  [`nix/instruction-policy-expectations.nix`](nix/instruction-policy-expectations.nix)
  defines the complete expected policy and emitted Rust for that proof.
  [`nix/instruction-policy-rebuild.nix`](nix/instruction-policy-rebuild.nix)
  rebuilds both policy routes from staged sources for comparison.
  [`nix/instruction-policy-mutations.nix`](nix/instruction-policy-mutations.nix)
  runs the source variants and checks complete policy and emitted Rust outputs.
  [`nix/instruction-policy-composition-checks.nix`](nix/instruction-policy-composition-checks.nix)
  checks every composition order and association, plus failure and recovery.
  [`nix/instruction-policy-context-checks.nix`](nix/instruction-policy-context-checks.nix)
  checks raw refinement, required slots, and compiler protocol failures.
  [`nix/instruction-policy-rejection-checks.nix`](nix/instruction-policy-rejection-checks.nix)
  checks provider omissions, typed rejection, and recovery.
  [`nix/instruction-tables.nix`](nix/instruction-tables.nix) retains the
  binary and unary table producers as separate source cuts and derivations.
  [`nix/instruction-module.nix`](nix/instruction-module.nix) assembles the
  module from the independent text and control artifacts defined in
  [`nix/instruction-module-inputs.nix`](nix/instruction-module-inputs.nix), while
  [`nix/instruction-core-cases.nix`](nix/instruction-core-cases.nix) preserves
  the independent two-file core case producer.
  [`nix/instruction-operand-cases.nix`](nix/instruction-operand-cases.nix) and
  [`nix/instruction-binary-runtime.nix`](nix/instruction-binary-runtime.nix)
  retain their separate source sets and bounded adapters for native inputs.
  [`nix/instruction-right-field.nix`](nix/instruction-right-field.nix) exports
  the field DATA used by [`nix/instruction-right-operand.nix`](nix/instruction-right-operand.nix).
  [`nix/pratt-tables.nix`](nix/pratt-tables.nix) supplies the independent
  two-file Pratt table export.
- `exports` assembles build-only JSON. Six canonical compiler-policy DATA
  inputs and the [AST builder family](../../docs/native-builder-family.md) have
  independent native producers. Go CUE still evaluates remaining PROGRAM,
  grammar and schema inputs, including raw fixtures; it also supplies independent
  verification. See the [checkpoint](../../docs/bootstrap-status.md) for the
  current construction cuts.
- Five isolated compiler constructors produce six compiler binaries.
  [`nix/codegen-seeds.nix`](nix/codegen-seeds.nix) joins them with exact
  membership and provenance checks. It also defines the separate legacy
  comparison build with its narrower source set. The flake selects the
  production constructors and supplies the legacy inputs. The
  [AST/meta core](nix/core-codegen.nix), [instruction](nix/instruction-codegen.nix),
  [scanner](nix/scanner-codegen.nix), [unifier](nix/unifier-codegen.nix), and
  [Pratt](nix/pratt-codegen.nix) modules declare their exact source cuts
  and native policy inputs. The flake
  wires feature tests and verifiers separately. The [AST/meta verifier](nix/core-codegen-check.nix)
  and the [scanner](nix/scanner-codegen-check.nix) and
  [unifier](nix/unifier-codegen-check.nix), [Pratt](nix/pratt-codegen-check.nix),
  and [instruction](nix/instruction-codegen-check.nix) verifiers own provenance
  checks and generated-source comparisons, not construction.
  [`nix/source-codegen-tests.nix`](nix/source-codegen-tests.nix) defines the
  separate AST/meta and scanner feature-test builds, keeping their source
  regeneration inputs and debug/release feature matrices explicit.
  [`nix/lowering-codegen-tests.nix`](nix/lowering-codegen-tests.nix) builds the
  unifier, Pratt, and instruction feature tests from their native policy DATA.
  Each verifier still selects its own sources, policies, and provider checks. Go-exported scanner
  PROGRAMs are verification inputs, not scanner compiler construction inputs.
  [`nix/executor-base.nix`](nix/executor-base.nix) defines the shared Rust package
  attributes inherited by the executor and legacy build. Only the executor
  runs the feature checks defined there.
  [`nix/executor-build.nix`](nix/executor-build.nix) defines regeneration from
  the joined seed and the final executor's oracle-backed test hooks. It clears
  staged generated artifacts before regenerating Rust. Committed
  generated Rust is a drift baseline, never a seed input. Follow the
  [regeneration runbook](../../bootstrap/generated/README.md) when changing it.
- `bootstrap-executor` checks the compiler and runtime; `bootstrap-codegen`
  checks reproducible Rust generation and committed-module drift.
  `cuestacean-cli` checks the bounded public CLI, including the original vacation
  module. The separate [upstream conformance check](../../docs/upstream-conformance.md)
  runs adapted cases against pinned Go CUE and records unsupported and unadapted
  inputs separately. None of these checks certifies full CUE compatibility.
  [`nix/cli-checks.nix`](nix/cli-checks.nix) owns these three check recipes:
  CLI parity, corpus inventory and conformance. The flake supplies the package
  set, packaged CLI and tooling source path; neither the reports nor the oracle
  become runtime inputs.

Build sample inputs and run the generated evaluator (prints `42`):

```sh
nix build ./infra/tooling#exports --out-link result-exports
nix run ./infra/tooling#generated -- result-exports/addition.json
```

## Shaka orchestration

[`project.cue`](project.cue) owns the generated justfile and validation workflow.
After changing their inputs, regenerate from the repository root:

```sh
nix develop ./infra/tooling#ci --command shaka project generate-justfiles
nix develop ./infra/tooling#ci --command shaka ci generate-workflows
```

Preflight validates project metadata and rejects generated drift and unaccounted
workflows. Do not edit generated orchestration by hand. The handwritten flake
and lockfile pin the build inputs separately.

## Default research artifacts and oracles

[`nix/demand-policies.nix`](nix/demand-policies.nix) owns the six-file source
set and four native policy exports used by research tests. Its separate
Go CUE verifier compares the exports and checks the producer’s build closure.

[`nix/default-oracles.nix`](nix/default-oracles.nix) defines the two test-only
oracle packages and their verification check. The flake supplies the oracle
source paths and the seed constructor. Only the verification check uses that
constructor, to check that neither oracle enters its build closure. The flake
still owns public outputs and chooses which test consumers receive the oracles.

`default-observer` and `default-trace` provide independent upstream evidence for
[public observations](../../docs/default-observer.md) and
[batch transitions](../../docs/default-lifetime-trace.md). The developer shell
provides `CUESTACEAN_DEFAULT_OBSERVER` and `CUESTACEAN_DEFAULT_TRACE`; neither
oracle is a compiler seed input. The observer check verifies this exclusion.

## Additional Jujutsu workspaces

From an additional workspace, explicitly root Nix at that workspace:

```sh
nix develop "path:$PWD?dir=infra/tooling" --command cargo test --manifest-path bootstrap/executor/Cargo.toml
```

The nested-flake shorthand can omit the surrounding checkout, leaving
`../../bootstrap` unresolved. Do not substitute another workspace's export
bundle. Run final integrated preflight and sandbox validation in the main checkout.
