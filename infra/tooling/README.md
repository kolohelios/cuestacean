# Development tooling

This infrastructure project owns Cuestacean's pinned CUE, Rust, and Shaka
environment and the disposable [bootstrap executor](../../bootstrap/executor/README.md)
package. The crate remains bootstrap scaffolding, not a CUE implementation.

From the repository root:

```sh
nix develop ./infra/tooling
shaka preflight
```

CI uses `nix develop ./infra/tooling#ci --command shaka preflight`.
The same named shell runs the project's `just validate`. It provides tools
for orchestration and linting; the flake checks still build with their own
sandbox inputs. The default shell remains the developer environment.

`project.cue` owns the generated `justfile` and GitHub Actions validation
workflow. Regenerate them from the repository root with:

```sh
shaka project generate-justfiles
shaka ci generate-workflows
```

The flake is intentionally handwritten: Shaka's infrastructure flake template
does not yet expose packaged Shaka as a development-shell dependency. Its
lockfile pins both FlakeHub inputs and upstream CUE through Nixpkgs.

Within this directory, `just validate` checks Nix formatting, flake evaluation,
whitespace, and the [bootstrap export](../../bootstrap/README.md). The flake's
`bootstrap-export` check builds the `exports` output. Its 12 AST builder
specifications come from the independent `native-ast-builders` producer, which
exports each raw program with `ast-schema.cue` twice in separate native processes.
The bundle copies those checked artifacts and never retries them through Go CUE.
All SIX canonical compiler-policy DATA inputs are independently native, including
[instruction lowering](../../docs/native-instruction-lowering-policy.md). Its old
canonical Go probes now run in the policy verifier; raw overrides remain Go-backed.
FIVE compiler binaries construct independently, not the remaining compiler or
schema/PROGRAM/joined-seed closure.
Scanner fixtures export twice through Go CUE using `scanner-schema.cue` and
only their required fragments; other positive fixtures keep `schema.cue` and
their existing fragment closure. See the [scanner extraction](../../docs/scanner-schema-closure.md). Malformed expression trees and evaluation rules
must still fail; JSON stays build-only. `native-builder-family` separately checks
upstream equality, every regenerated builder golden and the family's full native
build dependency graph, preserving the original `native-ast-atom` cut/proof.
See the [family contract](../../docs/native-builder-family.md) and
[closure inventory](../../docs/bootstrap-closure.md) for the exact boundaries. CI export processes were killed (exit 137). Narrowed closures alone did not
resolve this: the recursive expression schema also needed its identical binary shapes
factored into one tagged definition, retaining constructor aliases and closed
fields. Both changes were checked against the previous complete JSON output
and retained identical bytes. When adding a fixture that references a fragment,
update that table. Invalid fixtures explicitly load expression, AST and scanner
schemas; AST-negative fixtures also have isolated small-schema checks.
Missing-reference diagnostics fail fixture setup rather than count as schema
rejections. Both repeated exports and all negative-schema checks remain mandatory. The
`bootstrap-executor` check builds handwritten evaluator/scanner/AST/Pratt/unification compiler seeds
without intermediate artifacts or the default `source` feature. It then uses
the fresh exports to regenerate Rust before compiling the final package with
the source frontend enabled. The final
stage runs formatting, Clippy, the complete library/CLI tests,
compiled generated evaluators, interpreter/generated CLI parity, and integer
boundary cases in the Nix sandbox. The [scanner DSL](../../bootstrap/scanner.md)
adds interpreted/compiled control-flow comparisons and cursor/fuel guard tests.
[AST builder](../../bootstrap/ast.md) checks cover typed expression lowering,
argument ownership, escaped names, and parser tree parity. [Pratt control](../../bootstrap/pratt.md)
checks compare both execution modes over the source corpus and exercise alternate
associativity, frame state, arithmetic and fuel guards. [Primary control](../../bootstrap/primary.md)
adds alternate dispatch/grouping policies, phase guards and shared-budget checks.
[Unification control](../../bootstrap/unify.md) adds independent value expectations,
meet laws, lexical-scope checks and alternate semantic policy. `source` enables
`semantics`; compiler-only seeds exclude both generated dependencies.
The `bootstrap-codegen` check verifies deterministic Rust generation and rejects
committed-module drift. `nix build ./infra/tooling` from the
repository root builds that same package without a separate publishing job.
Build example JSON with `nix build ./infra/tooling#exports --out-link result-exports`.
`nix run ./infra/tooling#generated -- result-exports/addition.json` runs the
generated evaluator; the default entry point still runs the interpreter.
The devshell supplies the same export output as `CUESTACEAN_BOOTSTRAP_JSON`
for Cargo tests, the embedded grammar and reference primary program; a clean checkout needs no manual
regeneration. Re-enter the shell after editing CUE specifications.
`nix run ./infra/tooling#source -- bootstrap/source/valid/nested.cue` uses the
small source frontend. Its `bootstrap-source` Nix check differentially compares
all supported source fixtures against upstream CUE, requires both tools to
reject conflicts and incomplete exports, and checks unsupported-input cases.
Repo-wide `shaka preflight` also validates the CUE project schema and rejects
drift in generated files or unaccounted GitHub Actions workflows. `taplo.toml`
excludes direnv and Cargo caches from formatting, not project TOML sources.

## Default research oracles

`default-observer` retains the [public API profile](../../docs/default-observer.md).
The separate `default-trace` package records [pinned upstream batch transitions](../../docs/default-lifetime-trace.md)
without changing native construction or authorizing defaults. The devshell and
executor provide mandatory `CUESTACEAN_DEFAULT_OBSERVER` / `CUESTACEAN_DEFAULT_TRACE`
paths; neither provider belongs to the base compiler seed. The existing
`default-observer` check now verifies both providers' exclusion from seed graphs.
Trace output is diagnostic evidence, never a native artifact-construction input.

## Additional Jujutsu workspaces

From the root of an additional `jj workspace`, explicitly root Nix's source at
that workspace rather than the nested flake directory:

```sh
nix develop "path:$PWD?dir=infra/tooling" --command cargo test --manifest-path bootstrap/executor/Cargo.toml
```

The shorthand `nix develop ./infra/tooling` can copy only the nested directory
outside the main Git checkout, making `../../bootstrap` resolve to the missing
`/nix/bootstrap`. The explicit source root preserves the workspace's own CUE
exports; do not substitute another workspace's exports after changing specs.
Final integrated preflight and sandbox regeneration still run in the main checkout.
