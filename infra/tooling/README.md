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
  canonical Pratt policy DATA and the file/vet overlays.
  [`nix/pratt-profile-check.nix`](nix/pratt-profile-check.nix) verifies both
  overlays against the independent Go oracle. Each overlay keeps its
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
  [`nix/instruction-canonical-checks.nix`](nix/instruction-canonical-checks.nix)
  runs the verification-only publication probes and compares the exact gate
  arguments without changing the production consumer.
  [`nix/instruction-operand-consumer-probes.nix`](nix/instruction-operand-consumer-probes.nix)
  checks that existing consumers reject missing right-field and operand
  providers even when a context could otherwise fill them in.
  [`nix/instruction-group-runtime-consumer-probes.nix`](nix/instruction-group-runtime-consumer-probes.nix)
  checks that missing Group and Runtime inputs stop before full export and
  that restoring the Runtime provider allows export to recover.
  [`nix/instruction-module-core-consumer-probes.nix`](nix/instruction-module-core-consumer-probes.nix)
  checks missing Module providers and a missing Core opcode through the
  existing consumers.
  [`nix/instruction-legacy-inverses.nix`](nix/instruction-legacy-inverses.nix)
  reconstructs legacy source for verifier comparisons only; the reconstructed
  source never feeds native construction.
  [`nix/instruction-override-fixtures.nix`](nix/instruction-override-fixtures.nix)
  defines the two raw context overrides shared by instruction verifiers.
  [`nix/instruction-consumer-gates.nix`](nix/instruction-consumer-gates.nix)
  defines the shared completeness gates separately from verification probes
  and native construction.
  [`nix/instruction-canonical-consumer.nix`](nix/instruction-canonical-consumer.nix)
  defines the zero-argument consumer and its ordered gate and export calls.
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
  [`nix/instruction-binary-tables-oracle.nix`](nix/instruction-binary-tables-oracle.nix)
  defines the binary verifier's Go routes and gates each table provider before
  full policy export. [`nix/instruction-binary-tables-mutations.nix`](nix/instruction-binary-tables-mutations.nix)
  checks key, method, and affix source mutations against independently predicted Rust.
  [`nix/instruction-binary-tables-gates.nix`](nix/instruction-binary-tables-gates.nix)
  checks raw refinement, provider completeness and gate ordering, and typed rejection.
  [`nix/instruction-binary-tables-check.nix`](nix/instruction-binary-tables-check.nix)
  runs these checks, compares the independent expected tree and Rust baselines,
  and checks the producer's build closure.
  [`nix/instruction-unary-tables-oracle.nix`](nix/instruction-unary-tables-oracle.nix)
  compares the native unary tables against the independent Go route and runs
  the provider probes. [`nix/instruction-unary-tables-controls.nix`](nix/instruction-unary-tables-controls.nix)
  retains the independent source-mutation and schema and compiler rejection checks.
  [`nix/instruction-unary-tables-check.nix`](nix/instruction-unary-tables-check.nix)
  runs these checks, compares generated baselines, and checks required slots and
  the native producer's build closure.
  [`nix/instruction-module.nix`](nix/instruction-module.nix) assembles the
  module from the independent text and control artifacts defined in
  [`nix/instruction-module-inputs.nix`](nix/instruction-module-inputs.nix).
  [`nix/instruction-module-controls-oracle.nix`](nix/instruction-module-controls-oracle.nix)
  defines the controls verifier's raw and selected Go routes and provider gates.
  [`nix/instruction-module-controls-rejection-checks.nix`](nix/instruction-module-controls-rejection-checks.nix)
  checks missing providers and opcode slots, and rejects malformed controls.
  [`nix/instruction-module-controls-mutations.nix`](nix/instruction-module-controls-mutations.nix)
  compares all four cursor states and control-source mutations against
  independently specified Rust.
  [`nix/instruction-module-controls-check.nix`](nix/instruction-module-controls-check.nix)
  runs these checks, compares canonical and reversed exports and generated
  Rust baselines, and records the producer's build closure.
  [`nix/instruction-module-text-oracle.nix`](nix/instruction-module-text-oracle.nix)
  defines the text verifier's raw and materialized Go routes and provider gates.
  [`nix/instruction-module-text-rejection-checks.nix`](nix/instruction-module-text-rejection-checks.nix)
  distinguishes missing or incomplete text from schema conflicts, and
  [`nix/instruction-module-text-mutations.nix`](nix/instruction-module-text-mutations.nix)
  checks header and footer mutations against independently specified Rust.
  [`nix/instruction-module-text-check.nix`](nix/instruction-module-text-check.nix)
  compares canonical and reversed exports and generated Rust baselines, and
  records the producer's build closure.
  [`nix/instruction-core-cases.nix`](nix/instruction-core-cases.nix) preserves
  the independent two-file core case producer.
  [`nix/instruction-module-oracle.nix`](nix/instruction-module-oracle.nix)
  defines the module verifier's Go export routes and provider placement.
  [`nix/instruction-module-materialize.nix`](nix/instruction-module-materialize.nix)
  defines independent module and Rust expectations and checks bounded
  whole-provider materialization in both input orders.
  [`nix/instruction-module-mutations.nix`](nix/instruction-module-mutations.nix)
  checks module and provider mutations against complete policy comparisons
  and exact unformatted Rust expectations.
  [`nix/instruction-module-canonical-checks.nix`](nix/instruction-module-canonical-checks.nix)
  verifies the zero-argument canonical consumer and the exact arguments to
  every gate and the full export.
  [`nix/instruction-module-rejection-checks.nix`](nix/instruction-module-rejection-checks.nix)
  checks missing providers and phase-specific rejection, including the
  verification-only backfill witness and recovery through the canonical route.
  [`nix/instruction-module-check.nix`](nix/instruction-module-check.nix)
  runs these checks, compares canonical artifacts, and records the producer's
  build closure.
  [`nix/instruction-core-cases-oracle.nix`](nix/instruction-core-cases-oracle.nix)
  defines the verifier's Go export route and its provider gates.
  [`nix/instruction-core-cases-shape-checks.nix`](nix/instruction-core-cases-shape-checks.nix)
  owns the independent expected tree and completeness and shape checks.
  [`nix/instruction-core-cases-controls.nix`](nix/instruction-core-cases-controls.nix)
  preserves the gate-bypass witness, cursor contexts, typed rejection, and
  independent Rust expectations for source mutations.
  [`nix/instruction-core-cases-check.nix`](nix/instruction-core-cases-check.nix)
  runs those controls, compares generated baselines, and records the producer's
  build closure.
  [`nix/instruction-operand-cases.nix`](nix/instruction-operand-cases.nix) and
  [`nix/instruction-binary-runtime.nix`](nix/instruction-binary-runtime.nix)
  retain their separate source sets and bounded adapters for native inputs.
  [`nix/instruction-binary-runtime-oracle.nix`](nix/instruction-binary-runtime-oracle.nix)
  defines the binary-runtime verifier's Go export routes and isolated provider gates.
  [`nix/instruction-binary-runtime-materialize.nix`](nix/instruction-binary-runtime-materialize.nix)
  compares bounded whole-provider materialization and both Go input orders
  against an independent runtime expectation.
  [`nix/instruction-binary-runtime-mutations.nix`](nix/instruction-binary-runtime-mutations.nix)
  checks owner mutations against independent policy subtrees and exact
  unformatted Rust output.
  [`nix/instruction-binary-runtime-rejection-checks.nix`](nix/instruction-binary-runtime-rejection-checks.nix)
  checks where invalid inputs are rejected and verifies recovery through the
  Go, typed compiler, and native exporter routes.
  [`nix/instruction-binary-runtime-check.nix`](nix/instruction-binary-runtime-check.nix)
  runs these checks, compares canonical outputs, and records the producer's
  build closure.
  [`nix/instruction-operand-cases-oracle.nix`](nix/instruction-operand-cases-oracle.nix)
  defines the operand-cases verifier's Go export routes and isolated provider gates.
  [`nix/instruction-operand-cases-materialize.nix`](nix/instruction-operand-cases-materialize.nix)
  checks bounded whole-provider materialization against an independent Group
  expectation and the Go oracle.
  [`nix/instruction-operand-cases-mutations.nix`](nix/instruction-operand-cases-mutations.nix)
  compares raw and materialized owner mutations and checks independently
  predicted Rust output.
  [`nix/instruction-operand-cases-rejection-checks.nix`](nix/instruction-operand-cases-rejection-checks.nix)
  checks which phase rejects invalid inputs and verifies recovery through the
  Go, typed compiler, and native exporter routes.
  [`nix/instruction-operand-cases-check.nix`](nix/instruction-operand-cases-check.nix)
  runs these checks, compares canonical outputs, and records the producer's
  build closure.
  [`nix/instruction-right-field.nix`](nix/instruction-right-field.nix) exports
  the field DATA used by [`nix/instruction-right-operand.nix`](nix/instruction-right-operand.nix).
  [`nix/instruction-right-operand-oracle.nix`](nix/instruction-right-operand-oracle.nix)
  defines the operand verifier's accepted, counterfactual, and legacy Go routes.
  [`nix/instruction-right-operand-materialize.nix`](nix/instruction-right-operand-materialize.nix)
  reconstructs the legacy source for comparison and verifies that the native
  adapter retains the whole Right value.
  [`nix/instruction-right-operand-mutations.nix`](nix/instruction-right-operand-mutations.nix)
  compares raw and materialized owner mutations against independent JSON and
  Rust expectations.
  [`nix/instruction-right-operand-rejection-checks.nix`](nix/instruction-right-operand-rejection-checks.nix)
  preserves isolated rejection, recovery, and the verification-only whole-body
  backfill witness.
  [`nix/instruction-right-operand-check.nix`](nix/instruction-right-operand-check.nix)
  runs these checks, compares legacy policy output, and records the producer's
  build closure.
  [`nix/instruction-right-field-oracle.nix`](nix/instruction-right-field-oracle.nix)
  defines the right-field verifier's Go routes and isolated provider gates.
  [`nix/instruction-right-field-expectations.nix`](nix/instruction-right-field-expectations.nix)
  defines the independent nine-site inventory and complete Rust expectations.
  [`nix/instruction-right-field-mutations.nix`](nix/instruction-right-field-mutations.nix)
  checks source mutations and raw refinements in both input orders.
  [`nix/instruction-right-field-rejection-checks.nix`](nix/instruction-right-field-rejection-checks.nix)
  preserves the verification-only bypass witness and tests rejection at the
  isolated provider gate, full schema, and typed compiler.
  [`nix/instruction-right-field-check.nix`](nix/instruction-right-field-check.nix)
  runs these checks, compares generated baselines, and records the producer's
  build closure.
  [`nix/pratt-tables.nix`](nix/pratt-tables.nix) supplies the independent
  two-file Pratt table export. [`nix/pratt-tables-oracle.nix`](nix/pratt-tables-oracle.nix)
  compares raw and materialized table routes, including the no-increment override.
  [`nix/pratt-tables-check.nix`](nix/pratt-tables-check.nix) runs those comparisons,
  closure checks, required-slot checks, and source mutation and rejection tests.
- `exports` assembles build-only JSON. [`nix/bootstrap-exports.nix`](nix/bootstrap-exports.nix)
  runs the export loop, compares repeated exports, and checks invalid fixtures.
  [`nix/bootstrap-export-fixtures.nix`](nix/bootstrap-export-fixtures.nix)
  defines the ordered fixture inventory used for source filtering and export.
  [`nix/scanner-builder-fixtures.nix`](nix/scanner-builder-fixtures.nix)
  keeps the scanner and AST builder inventories shared across export,
  regeneration, and checks without merging their fixture sets. Add a normal
  AST builder fixture to `regenerate` and its CUE source under `bootstrap/`;
  the export and verifier inventories include it automatically. Use
  `alternatePolicy` for fixtures that are exported and verified but not part
  of ordinary regeneration. Keep policy-specific expected results and compiler
  invocations handwritten in the verifier. The
  [`builder inventory validator`](nix/builder-fixture-inventory.nix) rejects
  empty groups, duplicate paths or basenames, and missing sources.
  [`nix/lowering-fixtures.nix`](nix/lowering-fixtures.nix) keeps the ordered
  Pratt, unification, and lowering inventories, with separate file and vet
  Pratt fixture lists.
  [`nix/bootstrap-export-sources.nix`](nix/bootstrap-export-sources.nix)
  defines its exact filtered Go CUE input tree.
  [`nix/bootstrap-export-setup.nix`](nix/bootstrap-export-setup.nix) sets up the
  Go consumer, places native DATA, and loads the existing provider scripts.
  [`nix/bootstrap-export-native-copies.nix`](nix/bootstrap-export-native-copies.nix)
  routes canonical policies and builder artifacts directly into the bundle.
  [`nix/bootstrap-export-fixture-selection.nix`](nix/bootstrap-export-fixture-selection.nix)
  selects the schema and fragments for each Go fixture and copies the native
  file and vet Pratt overlays.
  [`nix/bootstrap-export-inputs.nix`](nix/bootstrap-export-inputs.nix) selects
  the providers and assembles the ordered Go export arguments, keeping raw
  overrides distinct from materialized defaults.
  Six canonical compiler-policy DATA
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
  [`nix/bootstrap-source-check.nix`](nix/bootstrap-source-check.nix) compares
  source execution and rejection with pinned Go CUE, preserving exact integers.
  [`nix/bootstrap-values-check.nix`](nix/bootstrap-values-check.nix) compares
  interpreted and generated values and diagnostics against the pinned Go oracle.
  [`nix/bootstrap-codegen-check.nix`](nix/bootstrap-codegen-check.nix) checks
  repeatability and compares emitted Rust against committed drift baselines.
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
  staged generated artifacts before regenerating Rust. The executor and legacy
  seed share [`nix/clear-staged-artifacts.nix`](nix/clear-staged-artifacts.nix)
  for this cleanup. Committed generated Rust is a drift baseline, never a seed
  input. Follow the
  [regeneration runbook](../../bootstrap/generated/README.md) when changing it.
- `bootstrap-executor` checks the compiler and runtime; `bootstrap-codegen`
  checks reproducible Rust generation and committed-module drift.
  `cuestacean-cli` checks the bounded public CLI, including the original vacation
  module. The separate [upstream conformance check](../../docs/upstream-conformance.md)
  runs adapted cases against pinned Go CUE and records unsupported and unadapted
  inputs separately. None of these checks certifies full CUE compatibility.
  [`nix/cli-package.nix`](nix/cli-package.nix) installs only the public CLI
  executable from the bootstrap executor build.
  [`nix/cli-checks.nix`](nix/cli-checks.nix) owns these three check recipes:
  CLI parity, corpus inventory and conformance. The flake supplies the package
  set, packaged CLI and tooling source path; neither the reports nor the oracle
  become runtime inputs.
- [`nix/markdown-links-check.nix`](nix/markdown-links-check.nix) checks relative
  links using Markdown contents and a separate inventory of target paths.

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

## Shell quality

From the repository root (including additional `jj` workspaces):

```sh
nix develop "path:$PWD?dir=infra/tooling#ci" --command bash infra/tooling/shell-quality.sh check
nix develop "path:$PWD?dir=infra/tooling#ci" --command bash infra/tooling/shell-quality.sh format
```

`check` is read-only. Both commands use the current `jj` working-copy revision
(including newly tracked files) and the same `shfmt` settings: two spaces for
indentation and a space after redirections. Empty discovery is an error.

Shaka preflight runs `just validate` → `nix flake check`. The `shell-quality`
check scans the required workflow's tracked Git snapshot and runs separate
formatter and linter failure controls. To run just this sandbox check locally,
build `checks.<system>.shell-quality`; an explicit `path:` snapshot can include
untracked files, so use `check` above for the exact `jj` inventory.

Use `#!/usr/bin/env bash` for Bash entrypoints and `.sh` or `.bash` for Bash
helpers without a shebang. `.envrc` is sourced by Bash. Use `#!/bin/sh` (or
`dash`) to select POSIX syntax; `.dash` helpers also use that dialect. Shell
shebangs are checked even on files without shell suffixes. Bats files (`.bats`)
use shfmt's Bats grammar and ShellCheck's Bash analysis. Recognized unsupported
shell dialects are rejected rather than linted as Bash.

For variable `source` paths, annotate the actual checked-in helper with
`# shellcheck source=...`; ShellCheck resolves paths relative to the script
using `SCRIPTDIR`. Keep suppressions on the affected statement and explain why.
There are no generated shell files to exclude. Shell bodies embedded in Nix and
workflow YAML are not standalone shell files; extracted `.sh` helpers enter
coverage as soon as they are tracked, without editing an allowlist.

### Provider unit tests

Run the sandboxed [slice-lower provider Bats suite](slice-lower-provider.bats)
from the repository root, without building the executor:

```sh
system=$(nix eval --impure --raw --expr builtins.currentSystem)
nix build --no-link "path:$PWD?dir=infra/tooling#checks.$system.slice-lower-provider-bats"
```

The check is part of `nix flake check` in required validation. It uses pinned
Bats (also in the developer shell), CUE and jq, with fixtures and scratch files
created per test. Extend Bats for shell routing, quoting and failure handling;
keep PROGRAM comparisons, producer/closure proofs and runtime behavior in
integration checks such as `native-slice-lower`.

[`slice-lower-provider.sh`](slice-lower-provider.sh) is sourced in Bash with
`cue` and `jq` wrappers supplied by the caller. Call
`slice_lower_provider FIXTURE NATIVE_JSON RAW_OWNER` with a private, writable
`TMPDIR`; calls in one shell are serial. `slice-control` imports the selected
JSON; `tests/valid/slice-control-lower-one` and `tests/valid/slice-control-tail`
validate the raw CUE owner in isolation and retain its original path. Success
returns 0 and sets `slice_provider` to the validated path; unrelated fixtures
return 0 with an empty slot. Wrong arity, validation and tool failures return 1
without publishing a path. Read `slice_provider` only after success: files
such as `candidate.json` and `provider.cue` under `TMPDIR/slice-lower.N` are
scratch and may remain after failure. The caller owns cleanup.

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

## Exporter test source isolation

[`nix/executor-sources.nix`](nix/executor-sources.nix) excludes the independent
`bootstrap/spec-export` crate from the staged executor and legacy seed source.
Both still depend on their explicit generated inputs; the exporter and its
required `native-spec-tests` check retain their own source cuts. Nothing in
this split removes tests or changes cache policy.

In tracked-only snapshots based on `641a50b4`, appending a comment to
`bootstrap/spec-export/src/scanner_syntax_tests.rs` used to change the exporter
verifier, executor, and CLI derivations on all three systems. With the cut, only
the exporter verifier changes among those roots. A comment in the executor
parser still changes executor and CLI identities; one in the production
exporter parser still changes the exporter and its downstream consumers. Keep
probe-only edits in test files where possible: `#[cfg(test)]` in a shared Rust
source file does not stop Nix from hashing that file into the production source.
These are derivation identity observations, not hosted timing measurements.

## Additional Jujutsu workspaces

From an additional workspace, explicitly root Nix at that workspace:

```sh
nix develop "path:$PWD?dir=infra/tooling" --command cargo test --manifest-path bootstrap/executor/Cargo.toml
```

The nested-flake shorthand can omit the surrounding checkout, leaving
`../../bootstrap` unresolved. Do not substitute another workspace's export
bundle. Run final integrated preflight and sandbox validation in the main checkout.
