# #401: executor Go-oracle survey

Cuestacean base `0fcace0c58cef1704e3483f927a1bb0370f81879`, `x86_64-linux`.
At this base the **only live public Go CLI caller in the normal executor
check is `bootstrap_closure`**. Its 12 public CLI calls passed their checked-in
assertions with both realized Go executables. One incomplete-value case gained
source positions on stderr. `bootstrap-research` uses the same reviewed
public CLI but has different test sources, native demand DATA, and two
separately built Go providers. This is a read-only derivation survey and a
host replay of public CLI subprocesses, not a Cargo, sandbox, or pin-change
receipt.

## Source, construction, checks, and installed output

| Boundary | Normal `bootstrap-executor` | `bootstrap-research` |
| --- | --- | --- |
| Staged Cuestacean source | [`executor-sources.nix`](../infra/tooling/nix/executor-sources.nix) removes the spikes, the [14 research targets](../infra/tooling/nix/executor-research-targets.nix), the shared research launcher, `spec-export`, and the Go oracle sources. The Rust `bootstrap_closure.rs` test and its CUE operands are present. | The alternate cut keeps the crate manifest/lock/`src`, the 14 targets, support and spikes, and the escaped-rule fixture used in regeneration. It does not contain `bootstrap_closure.rs` or either Go oracle's implementation. |
| Regeneration/build | [`executor-build.nix`](../infra/tooling/nix/executor-build.nix) clears staged generated artifacts and regenerates Rust with the joined six-binary seed and `CUESTACEAN_BOOTSTRAP_JSON`. Go CUE already ran in the [mixed export-bundle producer](../infra/tooling/nix/bootstrap-exports.nix); it is not the Rust generator. | Inherits the same regeneration hook, seed and reviewed bundle. [`executor-research-check.nix`](../infra/tooling/nix/executor-research-check.nix) sets `dontBuild`; its Cargo check steps still compile the selected tests. Native `CUESTACEAN_DEMAND_POLICIES` supplies DATA; its fresh Go comparisons are not fallback constructors. |
| Live checks | [`executor-base.nix`](../infra/tooling/nix/executor-base.nix) supplies `pkgs.cue` in `nativeCheckInputs`. Formatting, Clippy, two no-default-feature bin profiles, a no-default-feature **lib** test run and the default Cargo check hook are not separate Go test suites. `bootstrap_closure` is a default-hook integration target, not a lib test. Other fixture consumers and Rust subprocesses are not live Go calls. | Inherits `pkgs.cue`; runs the explicit integration list in both default and no-default-feature profiles. `CUESTACEAN_DEFAULT_OBSERVER` and `CUESTACEAN_DEFAULT_TRACE` are additional absolute executables, not alternate spellings of `cue`. |
| Installed output | The executor installs Rust binaries, not test executables. [`cli-package.nix`](../infra/tooling/nix/cli-package.nix) installs just `bin/cuestacean` from the executor. | Installs an empty marker, not a frontend, observer, trace, or test binary. |

The [observer and trace recipes](../infra/tooling/nix/default-oracles.nix)
consume the same reviewed upstream source and `goModules` as `pkgs.cue`,
but build different programs offline. The observer uses public APIs; the
trace uses an instrumented private evaluator. Neither is an input to normal
executor tests or to the seed. The separately qualified
[candidate observer](upstream-v0.18-candidate-observer.md) is not selected by
`bootstrap-research`. The [candidate executor](upstream-v0.18-candidate-executor.md)
swaps only the regeneration bundle (the instruction-meet route), **not** the
live `nativeCheckInputs` oracle. The reviewed bundle in the candidate build
closure is a comparison input of that route, not a fallback.

### Offline provenance observations

Used offline `nix eval` on `path:$(pwd -P)?dir=infra/tooling` with IFD and lock
updates/writes disabled, `nix derivation show --offline`, and
`nix-store -q --references` / `nix-store -q --requisites` with substitution,
`keep-outputs` and `keep-derivations` disabled.

| Root (under `/nix/store`) | Observed build edges |
| --- | --- |
| `8v4bjhjg8141ghxdp8gj17qwyclyh9i2-bootstrap-executor-0.1.0.drv` | `checks.x86_64-linux.bootstrap-executor` is the default executor. Direct seed, reviewed bundle and reviewed CUE; no research providers or candidate CUE in recursive derivation requisites. |
| `gf66ahcda4la9i3g9ll07hyk5zpcqzl4-bootstrap-research-0.1.0.drv` | Same three direct edges, plus native demand DATA, observer and trace; no candidate CUE. Not dependent on the normal executor output: it overrides that recipe. |
| `h011fa6scnyi9dnz2vwv980yb89ljk4x-bootstrap-executor-0.1.0.drv` | Same seed, source and live reviewed `cue` as normal; direct instruction-meet bundle. Both Go CLI derivations in recursive requisites, no observer/trace. |
| `rs87rqw6il7c10zfbdpgz5zy4yqkz54p-bootstrap-codegen-seed.drv` | No Go CLI, export bundle or research provider derivations in recursive requisites. This is not a claim about the executor graph. |

The normal and candidate `src` binding is
`7xn575zh4l5ffif38fxpps172gp9avg8-source`, the research binding
`g9j4ykafnisb6yr5r507gfrw14nzmcw8-source`. The source audit checked the staged
Rust call sites for literal `cue` and `PATH`-resolved `cue`, provider invocations,
and the build/check scripts for other launch routes. A staged `.cue` file or
an exported JSON fixture is not evidence of a live Go process.

Separately, `nix path-info --offline --recursive` on the realized installed
CLI roots `3cvjw1h4kzcn0vgf8vm4y6lg8bqi9lrd-cuestacean` and
`hrcz6s5xga7hdd8x0xqzzi1ms0qlfyzc-cuestacean` returned the same six non-root
paths (glibc, GCC runtime paths, libidn2 and libunistring). No Go binary or
Go source/vendor paths, bundle, seed, executor output, or research provider
is retained there. Both installed binaries hashed to
`d0823f362db59197c539861c1ac3da0e72d99b264a69666b2d0f7de6612a6743`.
This is installed-output evidence, not test evidence. Separate checks such as
`bootstrap-source`, `bootstrap-values`, `cuestacean-cli`, spec exporter and
policy verifiers are not part of this call inventory.

## Normal executor: all direct public CLI cases replayed

[`bootstrap_closure.rs`](../bootstrap/executor/tests/bootstrap_closure.rs)
spawns `cue export <bootstrap>/ast-schema.cue - --out json`. The second
operand is **stdin**, even for the existing negative fixtures. No package
operand, selector, module rewrite, or staged schema bridge is used. The
checked-in tests make 12 calls (11 distinct stdin byte strings):

| Case ID | Stdin from unmodified `ast-atom.cue` unless noted | Independent assertion in the test |
| --- | --- | --- |
| `atom`, `atom-repeat` | Unchanged, twice | Complete expected builder JSON, byte repeatability; source does not supply `formatVersion`. |
| `key-tag` | Replace `value: "kind"` with `value: "tag"` | Expected JSON with only the literal key value changed. |
| `empty-name` | First `name: "kind"` → `name: ""` | `invalid value` |
| `bool-parameter` | `type: "string"` → `type: "bool"` | `disjunction` |
| `extra-field` | `#BuildProgram & {` → `#BuildProgram & {extra: 1,` | `field not allowed` |
| `unknown-operation` | `op: "argument"` → `op: "unknown"` | `disjunction` |
| `abstract-name` | First `name: "kind"` → `name: string` | `incomplete` |
| `ast-key-type`, `ast-operation`, `ast-parameter-type` | Each named `bootstrap/tests/invalid/<id>.cue`, unmodified | Refusal, not a missing-schema failure. |
| `dsl-missing-name` | `op: "argument", name: "kind"` → `op: "argument", name: "missing"` | Expected JSON changes only the DSL argument name. The export does not execute that instruction. |

The full shape for `atom` is `formatVersion: 1`, a single string parameter
named `kind`, and `result` with `op: "object"` and one field:
`{"key":{"op":"string","value":"kind"},"value":{"op":"argument","name":"kind"}}`.
Each negative must fail with empty stdout and without `not found` or `undefined`.
Successful outputs are parsed as exact JSON values, not compared to generated
bundle artifacts.

Used the following already-realized public CLI outputs from the direct normal
check input and the opt-in `cue-v018-candidate` package, respectively:

| CLI | Executable (under `/nix/store`) | Binary SHA-256 |
| --- | --- | --- |
| Reviewed CUE at `6d609d768f1686f9a3a2a20197cacdbb70e5c79d` | `nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue` | `e67cd476bb3e54cab81b60a3a041fdc969377d659001984368bfe28a77ec294a` |
| [Fixed candidate](upstream-v0.18-candidate-cli.md) at `81b90d2963ed1d60b99306e45507fe6d73f37bb5` | `23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue` | `9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb` |

`cue version` is an identity control here, not a call in `bootstrap_closure`.
The reviewed build printed `cue version (devel)` and language v0.16.1; the
candidate printed executable and language v0.18.0. Both used Go 1.26.10.
The display is not commit attestation: CUE source and vendor identities come
from the locked derivations (`cxgwbvkhgrz3jzy702jhqwm2ysxidi5b-cue-0.16.1.drv`
and `7kcdn1rza8zrapmbq6n07yijcg37fja1-cue-v018-candidate-0.18.0.drv`).

Reproduce each row by writing its exact stdin bytes to a scratch file, using
separate scratch homes per CLI. The staged source operands match the checkout
byte for byte. With `src` set to the normal `src` above, `cue` set to one
absolute executable path, and `work`, `stdin`, `out`, `err` absolute paths:

```bash
status=0
(cd "$src/executor" && timeout -k 2s 10s env -i HOME="$work" TMPDIR="$work" \
  PATH=/nonexistent CUE_REGISTRY=none LC_ALL=C \
  "$cue" export "$src/ast-schema.cue" - --out json < "$stdin" > "$out" 2> "$err") \
  || status=$?
printf '%s\n' "$status"
```

The replay used the same argv, cwd and isolated environment via Python's
subprocess timeout. Both CLIs returned 0 on the four positive calls (470,
470, 469 and 473 stdout bytes, empty stderr), and 1 with empty stdout on all
eight negatives. All existing assertions held. The paired status/stdout/stderr
triples matched byte for byte except `abstract-name`: the first line was
`parameters.0.name: incomplete value !="":` for both. The reviewed stderr
listed `../ast-schema.cue:5:17`; the candidate added `../ast-schema.cue:5:8`
before that location and `-:4:22` after it (69 → 106 bytes). This is location
drift, not a change from incompleteness to conflict or a test failure. No
Cargo integration binary was compiled or run.

## Finite public CLI inputs for a follow-up replay

The following is an allowlist by checked-in target and case generator, **not**
a list of research tests to execute. Use the source expressions, selectors,
case order and expected branches from the linked target at this base.
“Export rows” counts calls per feature profile before conditional `eval` and
any `version` check; it is not the count of unique source strings. The same
public CLI replay need not be duplicated to simulate Cargo feature checks.

| Source of public calls | Finite export rows and argv | What to keep separate |
| --- | --- | --- |
| [`solver_spike`](../bootstrap/executor/tests/solver_spike.rs) | 9 concrete `upstream_concrete` and 5 unresolved `upstream_unresolved` selectors from `spikes/solver/probes.cue` (`-e <selector> --out json` on export); 1 unselected `export spikes/solver/abstract-operand.cue`. `diamond` is sent once, not once per native permutation. `blocked` is exported a second time to exclude a cycle diagnostic. | 5 `eval` checks (run before their exports); preserve exact JSON, cycle vs. incomplete and abstract-operand refusal. Separate pin check. |
| [`preference_projection`](../bootstrap/executor/tests/preference_projection.rs) | 4 inline `value` exports from `both_operand_orders_preserve_flat_support_and_native_semantic_oracle`; the tuple has 2 exact `1` outputs and 2 incomplete refusals. | No CLI `eval` for these rows. Native policy assertions in that target are not replayed by `cue`. |
| [`demand_policy`](../bootstrap/executor/tests/demand_policy.rs) | 2 raw `export <demand-policy-schema.cue> <program> --out json` calls (`demand-policy` and `demand-policy-defer`); separately the 6 inline `value` exports in `counterexample_and_coverage_cost_remain_evidence_in_both_operand_orders`. | Raw export compares against independent native demand DATA. Inline scalar rows add `eval` only for incomplete. Do not replace missing native artifacts with exports. |
| [`default_provenance`](../bootstrap/executor/tests/default_provenance.rs), [`default_readiness`](../bootstrap/executor/tests/default_readiness.rs) | 40 and 34 inline `value` exports, respectively. Use only callers of `oracle` and `both_orders`/`both_oracles`, including the written six permutations and both operand orders. | `eval` only on incomplete, not conflict. Separate pin checks; preserve i64 endpoints as integers. Do not collapse asymmetries or count the native IR loops as CLI cases. |
| [`context_preferences`](../bootstrap/executor/tests/context_preferences.rs), [`transparent_preferences`](../bootstrap/executor/tests/transparent_preferences.rs) | Context: 3 renamings × 9 cases × 2 orders and 9 additional inline exports. Transparent: 6 renamings × 5 cases × 2 orders and 1 extra conflict. Use the checked-in `Case::sources` for each matrix. | Both run `eval` for incomplete and conflict (success only for incomplete). Separate pin checks. Retain forward and reverse as different cases even when source text or outcomes coincide. |
| [`default_observer`](../bootstrap/executor/tests/default_observer.rs) | In `handwritten_public_api_observations_and_separate_inline_exports`, 24 `case!` rows × `sourceExpr` and `sourceReverse`: `export probe.cue -e <selector>`; `eval` for incomplete/conflict. | Extract only those public CLI calls if needed. `inspect`, `unify`, `default-unify` and relation modes are provider API evidence, not public CLI calls. The prior paired observer receipt is separate. |

For inline `value` exports, retain the two explicit `package probe` files
(`schema.cue`, `program.cue` with `value: <expression>`) and `-e value`.
Append `--out json` on **export only** for provenance, readiness and
transparent; context, projection and demand's inline helper omit it.
The `solver_spike`, provenance and readiness `version` assertions require
language v0.16.1; context and transparent check for the v0.16.1 substring.
Record this known identity mismatch separately rather than bypass a pin check,
stop before behavioral rows, or rewrite a behavior expectation.

**Exclude trace-coupled tests.** `batch_defaults`, `default_trace`,
`flat_default_sources`, `recursive_default_scheduling` and
`default_equality_trace` contain public inline `cue export` comparisons
(`eval` on nonconcrete outcomes where specified), but the test paths also invoke
the trace and public observer. `native_coalescing_audit` is a trace consumer
without a separate direct `cue` call site. None belongs in the executable
allowlist above. A successful standalone CLI result cannot replace an API or
trace assertion, or prove anything about private event/identity history.

### Bounded solver CLI follow-up

Replay just the explicit public Go calls of `solver_spike` using the two
unchanged files under `bootstrap/spikes/solver`, the original typed selectors
and the argument modes above. Both fixed executables satisfy all nine complete
JSON expectations, the five successful eval / refused export pairs, the
repeated `blocked` export (incomplete, not a cycle), and the `invalid operand`
refusal. No native solver or research integration binary runs in this replay.

The trace is 21 behavioral calls plus one `version` per pin. The `mutual`,
`blocked` (both calls) and `noInverse` exports differ in stderr bytes, not
status, stdout or the required incompleteness category. The other behavioral
receipts, including both cycle diagnostics, match exactly. The reviewed
`version` test still expects v0.16.1; the v0.18 identity is a separate control,
not a passing replay of that version guard. The [demand and projection
follow-up](upstream-v0.18-public-demand-replay.md) separately covers 15 paired
behavioral calls from those two targets without running either research suite.

The remaining allowlisted calls have separate host receipts: [provenance and
readiness](upstream-v0.18-public-default-readiness.md), [context and transparent
preferences](upstream-v0.18-public-context-preferences.md), and [the observer
test's inline CLI comparisons](upstream-v0.18-public-observer-cli.md). All 364
paired behavioral calls preserve the written result and phase; 112 retain the
same result and differ in diagnostic locations. Version assertions remain
separate. Together with the solver and demand/projection rows above, this
accounts for the finite allowlist, not the research suite. Retain target,
case, renaming, operand order, command and selector when comparing any future
receipts; timeouts, tool absence and missing schema are not valid negatives.
The trace-coupled tests and sealed #293 holdout were not replayed.
