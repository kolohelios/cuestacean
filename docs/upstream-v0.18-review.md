# Go CUE v0.18.0 upgrade review

Review for [#401](https://github.com/kolohelios/cuestacean/issues/401) at
Cuestacean `5a96bc84cb38222e139b55da920602ed74903a8b`. **No pin change or
compatibility verdict.** This review checked release metadata, source bytes,
fixture discovery and local consumer wiring. Neither CUE executable was run;
no candidate code, upstream test scripts or builds were run. The
[v0.16.1 conformance contract](upstream-conformance.md) remains in force.
The follow-up [isolated candidate CLI](upstream-v0.18-candidate-cli.md) records
its own build and smoke receipts without promoting the pin. See the later
[qualification status](upstream-v0.18-qualification.md) for the verified
gates and remaining promotion decisions.

## Provenance and the pin boundary

- **In use:** `pkgs.cue` from locked Nixpkgs
  [`ac588ef1c914865dad517b337ea0eb9694a4021c`](https://github.com/NixOS/nixpkgs/blob/ac588ef1c914865dad517b337ea0eb9694a4021c/pkgs/by-name/cu/cue/package.nix)
  is v0.16.1 at CUE `6d609d768f1686f9a3a2a20197cacdbb70e5c79d`. The
  commit-addressed source archive, unpacked without its outer directory,
  matched `sha256-mTj3XMWByNrKjm+/MOQGLyUKIv4JJ8i6Oaphbzls84U=` (NAR) and
  the committed inventory. The package's `vendorHash` is
  `sha256-HXRrVPjPc10Q1MVr1d9vZBWgSVqNZ5J0UgvP/hTPfcg=`; this is recipe
  metadata, not a new vendor verification.
- **Candidate:** the [canonical release](https://github.com/cue-lang/cue/releases/tag/v0.18.0)
  is neither draft nor prerelease (published 2026-11-24). The upstream
  [tag ref](https://api.github.com/repos/cue-lang/cue/git/ref/tags/v0.18.0)
  points directly to commit `81b90d2963ed1d60b99306e45507fe6d73f37bb5`;
  the release's `target_commitish: master` is not a pin. The
  [commit-addressed archive](https://codeload.github.com/cue-lang/cue/tar.gz/81b90d2963ed1d60b99306e45507fe6d73f37bb5)
  had raw SHA-256 `9c66bb9284d09d0469f20ff9189e6219a5a658092adf2c5d65b822145b728111`
  and unpacked NAR `sha256-PRnJ3xNrS7Pn1RmqgHFcQK1CVwrlAbdNCaUik5Vc53c=`.
  All 4,129 archive file paths and Git blob hashes matched the
  [untruncated commit tree](https://api.github.com/repos/cue-lang/cue/git/trees/81b90d2963ed1d60b99306e45507fe6d73f37bb5?recursive=1).
  These are source receipts, not binary signatures or a candidate vendor hash.

Prefer an explicit source-built oracle from that commit while the locked
Nixpkgs package lags. Use one version/source/vendor pin for the CLI and both
research programs, and point inventory and runner reporting at that source.
The candidate `go.mod` requires Go 1.26.0 (previously 1.25.0); the locked
Nixpkgs defaults to Go 1.26, but the candidate dependency closure and build
are unverified. Do not reuse the old `vendorHash`. The candidate's
[`cue version` implementation](https://github.com/cue-lang/cue/blob/81b90d2963ed1d60b99306e45507fe6d73f37bb5/cmd/cue/cmd/version.go)
gets the module version from Go build info (via `internal/cueversion`),
not the old Nixpkgs `cmd.version` linker variable. A source archive build
can lack release version metadata. Prove both executable and language
versions, and bind the executable to the exact source by build provenance,
not by its version string alone. If using a distributed binary instead,
verify its platform digest, signature and source association; still obtain
the matching source and vendor inputs for observer/trace. No binary was
selected or verified here.

## Release, spec and CLI changes

The intervening stable releases are
[v0.17.0](https://github.com/cue-lang/cue/releases/tag/v0.17.0) (`0fc639bbe9819f08ed132d3981a13ac2e3bf330f`)
and [v0.17.1](https://github.com/cue-lang/cue/releases/tag/v0.17.1) (`fc6c0b2ecd3666da92f7053d13fcfbf009b7d7a3`).
The review compared the checked-in specs at
[v0.16.1](https://github.com/cue-lang/cue/blob/6d609d768f1686f9a3a2a20197cacdbb70e5c79d/doc/ref/spec.md),
[v0.17.0](https://github.com/cue-lang/cue/blob/0fc639bbe9819f08ed132d3981a13ac2e3bf330f/doc/ref/spec.md)
and [v0.18.0](https://github.com/cue-lang/cue/blob/81b90d2963ed1d60b99306e45507fe6d73f37bb5/doc/ref/spec.md)
(not the moving web spec); v0.17.1's spec is byte-identical to v0.17.0's.

| Source or release fact | Consequence to test or preserve |
| --- | --- |
| v0.17.0 removes undocumented infix `div`, `mod`, `quo`, `rem`; the functions remain. Language v0.17 adds comma elision in multiline lists and permits a newline or trailing comma in an index. The spec recognizes `$` as an identifier. | **Known source-check blocker:** the direct oracle loop in [`bootstrap-source-check.nix`](../infra/tooling/nix/bootstrap-source-check.nix) exports infix fixtures such as `div-euclidean.cue` verbatim. Keep native infix tests and compare equivalent upstream function-call fixtures for the same sign, boundary, conflict and incomplete cases. A Go parse failure is not evidence of the intended arithmetic failure. An older language setting is not a substitute for the removed syntax. |
| v0.17.0 changes comprehension scheduling and error deduplication; v0.17.1 fixes several resulting disjunction and comprehension panics, hangs and spurious closedness/cycle errors. v0.17.0 adds `-C`, module replacements and more flexible package/data operand order; v0.17.1 applies minimum-version selection to replacements. | Rerun default, order, cycle and package probes. No new native module replacement, registry or comprehension support follows. `shortcircuit` is still opt-in despite the spec's short-circuit description; keep the native eager-RHS tests. `try` (including `otherwise`, formerly `fallback`) is still experimental. |
| At language v0.18, strict embedding (`explicitopen`) and postfix aliases/`self` (`aliasv2`) are stable. The spec distinguishes conjunct-local `...` from postfix spread `#Def...`, describes recursive closedness through definition-valued selections, and replaces prefix alias grammar. Pattern constraints no longer allow `?`/`!` markers. | Test definition and comprehension embedding, closedness after selection, spread, aliases and pattern parsing under the intended language version. Keep the original v0.14.0 vacation module, and do not apply `cue fix` or `cue mod upgrade` as part of changing the executable. `functions` and `openlists` are opt-in; they do not change native call or fixed-list contracts. |
| The candidate makes integer add/subtract/multiply exact at arbitrary size, makes exact integer `/` produce an `int`, preserves float kind in output and some builtins, and compares nested int/float values numerically for equality. Some previously dropped constraint errors now surface. | Check exact i64 and boundary cases and keep number-kind assertions where kind matters. The runner compares JSON numbers by exact decimal value, not by CUE number kind. No native floats, arbitrary precision or general constraint solving are implied. |
| v0.18 adds `@version` for standalone files and `--language-version` as a fallback; declared module versions take precedence and dependencies are parsed at their own declared versions. The new formatter is on by default. File attributes after `package` now take effect. | Cover module-owned inputs and moduleless staged inputs separately, including generated CUE from `cue import`. Compare bytes where the contract is textual and values where it isn't. Don't assume lowering a module version undoes ungated evaluator or CLI changes. |
| v0.18 `-e` isolates the selected expression from unrelated errors. `vet` aggregates failures across data, honors multiple `-d` flags, and can mix packages and individual schema/data files. Concrete commands report incomplete values alongside conflicts. `-n` and `-s` have narrower command scopes. | Keep native whole-input selection and single-input/profile restrictions explicit. Test both selected and unselected failures at provider gates; if a gate requires whole-input validation, selecting its output cannot substitute for that check. Review diagnostic categories, locations, ordering and empty stdout rather than relaxing failures indiscriminately. |

## Read-only corpus delta

The initial review compared both unpacked commit archives. `--check` matched
the current manifest on v0.16.1; on v0.18.0 only `families` was used because
`inventory.py` attaches the **old** pin. The opt-in procedure below now
verifies both NARs and reproduces the family inventory, counts and family
delta with the correct labels. The table's path-level counts are from the
initial review; renames can appear as an addition and a removal. Inventory
counts are **families / files**.

| Disposition | v0.16.1 | v0.18.0 | Added / removed / modified paths |
| --- | ---: | ---: | ---: |
| Evaluator archive | 18 / 436 | 20 / 538 | 102 / 0 / 436 |
| CLI script | 1 / 376 | 1 / 519 | 151 / 8 / 153 |
| Go harness | 113 / 222 | 121 / 295 | 98 / 25 / 151 |
| Subsystem fixture | 60 / 964 | 66 / 2,094 | 1,162 / 32 / 314 |
| Upstream infrastructure | 2 / 8 | 0 / 0 | 0 / 8 / 0 |
| Total | 194 / 2,006 | 208 / 3,446 | 1,513 / 73 / 1,054 |

32 family names were added, 18 removed and 136 shared family rows changed.
Discovery found no unclassified `.txtar`. New families include
`cue/testdata/{functions,inlinetest}`, `internal/cuetxtar/testdata` and
`internal/core/compile/testdata` (538 archives plus a Markdown file). Both
`.github/workflows` and `internal/_e2e` are absent in the candidate commit
tree, not just missing from the download. The inventory is a path-and-content
receipt under today's discovery rules, not a count of upstream tests or native
passes. The evaluator's inline `@test` and `out/errors.txt` format is harness
data, not a portable CLI expectation by default.

### Reproduce the source-only inventory

From the repo root, in Bash, with the locked Nixpkgs tree, its Python and Nix
executables, and **both** fixed source outputs already realized in the local
`/nix/store` (verified on `x86_64-linux`):

```bash
(
  set -euo pipefail
  # Compute the locked Nixpkgs store path from the local lock, without fetching.
  hash=$(nix eval --impure --offline --read-only --raw --expr '
    let l = builtins.fromJSON (builtins.readFile ./infra/tooling/flake.lock);
        n = l.nodes;
    in n.${n.${n.${l.root}.inputs.kolohelios-nix}.inputs.nixpkgs}.locked.narHash')
  nixpkgs=$(nix-store --print-fixed-path --recursive sha256 "$hash" source)
  test -d "$nixpkgs" || { echo "Missing locked Nixpkgs: $nixpkgs" >&2; exit 1; }
  dir=infra/tooling/conformance
  paths=$(nix eval --impure --offline --read-only --option allow-import-from-derivation false \
    --raw --file "$dir/candidate-inputs.nix" --apply "f: f { nixpkgs = $nixpkgs; }")
  mapfile -t inputs <<< "$paths"
  "${inputs[0]}" -I -B "$dir/test_candidate_inventory.py" "${inputs[@]:1}"
  report=$(mktemp)
  "${inputs[0]}" -I -B "$dir/candidate_inventory.py" "${inputs[@]:1}" > "$report"
  printf 'Generated report: %s\n' "$report"
)
```

The local [input expression](../infra/tooling/conformance/candidate-inputs.nix)
selects Python, Nix, `pkgs.cue.src` and the existing candidate recipe's `src`.
It evaluates only output paths, without flake wiring, builds or fetches; missing
local inputs must be prepared separately. The [comparison helper](../infra/tooling/conformance/candidate_inventory.py)
reads trusted, immutable store trees on the host (not in a build sandbox),
recomputes both full-tree NAR hashes before producing any JSON, and checks the
reviewed tree against the committed manifest. Supplying the wrong release for
either role fails with empty stdout. Neither CLI, vendor tree, upstream test
nor workflow is executed.

`candidateInventory` uses the required manifest schema and discovery rules but
carries the verified candidate pin. `comparison` records the reviewed pin,
counts by disposition and sorted family names added, removed or changed.
Shared rows are changed if any field differs, including the digest of relative
paths and content. The candidate family array (sorted object keys, two-space
indentation, trailing newline) reproduces SHA-256
`5a1168158f37128929ed659183938ec8787765870b67a65faaf320c8f5113891`.
The generated report is for review only; do not commit it or promote it to a
required receipt, runner input or baseline.

### Explicit runner cases (static review)

All ten paths with explicit [v11 case rows](../infra/tooling/conformance/baseline.json)
survive. Four archives are byte-identical (`dotfile`, `issue174`, `issue425`,
`vet_trailing`); that doesn't prove the new executable satisfies their old
contracts. The separate [reconciliation ledger](upstream-v0.18-reconciliation.md)
accounts for each explicit row against the fixed v10 pilot without promoting
its observations to a baseline. The optional pilot's later
[filetypes extension](upstream-v0.18-conformance-pilot.md#remaining-explicit-cmd_filetypes-ledger-cases)
records live evidence for the eleven previously unmapped cases without changing
that ledger. At source level, six archives changed:

| Fixture | Static evidence; no candidate outcomes measured |
| --- | --- |
| `cmd_filetypes.txtar` | Absolute directory rejection became success for two forms; the absolute file-as-package rejection changed, and two nested-module boundary assertions were added. The two explicit-JSON assertions have new stderr text. Old case guards will not describe these rows; keep unsupported absolute operands explicit and preserve the existing relative and extensionless cases. |
| `encoding_jsonl.txtar`, `json_syntax_error.txtar` | Member bytes are unchanged, but asserted JSON diagnostics changed. v11 matches the old directives literally; the latter script now allows some offsets that differ by Go JSON implementation. Tie the live oracle expectation to the pinned Go build; retain independent native categories, exact locations, empty stdout and the explicit unsupported JSONL case. |
| `export/{000,003}.txtar` | `in.cue` bytes are unchanged; an inline-test exclusion preamble now conflicts with v11's empty-preamble guard. Re-review the exact marker and keep the literal export and silent vet checks. |
| `resolve/023_correct_error_messages.txtar` | Legacy preamble and dumps were replaced by inline `@test` on `in.cue` and `out/errors.txt`. The v11 guard rejects the new preamble before invocation. Decide with [#368](https://github.com/kolohelios/cuestacean/issues/368) whether the unchanged candidate member can still test the conflict; if not, document the lost adapter row and any separately attributed translation. Never count a syntax or setup failure as the conflict. |

## Go-backed consumers at the reviewed base

| Route | Pin coupling and isolation to preserve |
| --- | --- |
| **Construction**: [`bootstrap-exports.nix`](../infra/tooling/nix/bootstrap-exports.nix), its setup and input helpers, and [`executor-build.nix`](../infra/tooling/nix/executor-build.nix) | The mixed bundle uses Go `export`/`import` for remaining PROGRAMs (scanner and other controls), grammar/evaluation inputs, schema rejections and raw overrides. It copies six native compiler policies, native builders and five native delimiter PROGRAMs; some other native helper DATA feeds Go exports without replacing the enclosing schemas. Raw owners and complete provider tuples must still be chosen before context and gate evaluation. The final executor regenerates Rust from the mixed bundle using fresh compilers. The legacy bundle-backed seed and Go-data scanner feature tests are verification, not constructor inputs. |
| **Construction exclusions**: [`codegen-seeds.nix`](../infra/tooling/nix/codegen-seeds.nix) and the native `*-codegen` checks | Five constructors use native policy DATA and supply six compiler binaries, with exact joined membership and provenance. Keep verifiers, expected results and committed Rust goldens out of seed construction; verify recursive `.drv` closure exclusions for the Go CLI/source, export bundle and research tools. The packaged CLI runtime has a separate closure exclusion. |
| **Verification**: [`cli-checks.nix`](../infra/tooling/nix/cli-checks.nix), `bootstrap-source`, `bootstrap-values`, [`executor-base.nix`](../infra/tooling/nix/executor-base.nix), and the flake's `native-*` checks | Corpus checks bind `pkgs.cue.src`, package version and manifest/runner revision; the live CLI is passed by absolute path, but the runner's reported revision comes from `inventory.py`, not binary readback. The packaged CLI parity includes module/package, scalar/record linkage, original vacation and the AST atom probe. Executor/spec-export tests and native verifier families use pinned Go for schema, provider/raw-context, mutation/rejection, builder/delimiter and policy/codegen comparisons. `dev-shells.nix` places Go CUE in both shells; the default shell also exports the research tool paths. Benchmarks that accept a CUE executable are separate, historical evidence, not upgrade gates. |
| **Public observer**: [`default-oracles.nix`](../infra/tooling/nix/default-oracles.nix) and [`bootstrap/oracles/default-observer`](../bootstrap/oracles/default-observer) | Builds and tests inside `pkgs.cue.src` with `pkgs.cue.goModules`, using `pkgs.go` and offline vendor mode. It parses/builds a bounded AST with public APIs and observes selection, `Default`, `Unify`, `Subsume` and JSON/classification behavior. Public API availability does not prove the v1 and relation-mode observations still match. |
| **Internal trace**: the same Nix file and [`bootstrap/oracles/default-trace`](../bootstrap/oracles/default-trace) | Also builds in that source/vendor tree, but adds code inside `internal/core/adt` and ten guarded lines in `disjunct2.go`. Tests require exact hook matches and removal restoring pristine bytes; verification exercises trace, origins, history and equality modes, and records seed exclusions. [`bootstrap-research`](../infra/tooling/nix/executor-research-check.nix) consumes both providers in default and no-default-feature test profiles. Neither is required in the installed runtime or seed. |

**Specific research blocker:** the original-source trace anchors queried as
literal text are still unique in the candidate. That is not a port: candidate
`appendDisjunct` uses `IgnoreClosedness`/`IgnoreVacuous` for final equality and
has an early return when a more open candidate replaces an existing disjunct,
bypassing the old `// free vertex` acceptance hook. Partial equality/task
handling and scheduling also changed. Revalidate event meaning, identity,
order and default mode transitions, not just whether the hooks apply. Keep
v0.16.1 evidence historical; do not relabel old traces or allow an unnoticed
old tool to stand in for a failed candidate consumer.

## Staged upgrade gates (not run)

1. **Pin and attest.** Produce a sandbox-buildable candidate CLI and offline
   vendor closure from the reviewed source; record source NAR, vendor hash,
   Go toolchain, executable version and derivation provenance. Require the
   same pin in construction, the inventory, runner/CI and research. A missing
   executable revision/version receipt or an unresolved mixed pin blocks cutover.
2. **Separate language changes from parity.** Run `bootstrap-source`,
   `bootstrap-values` and `cuestacean-cli` first against independent
   expectations. Split infix syntax from arithmetic probes. In
   `cli-parity/package_check.py`, separate the native v0.16.1 admission ceiling
   from Go acceptance of v0.16.2/v0.17.0; don't raise the native ceiling to match
   the new oracle. Review version assertions in the vacation/scalar/record
   parity and default provenance, solver, contextual and transparent preference
   tests. Include old-module versus v0.18 fixtures, standalone fallback,
   closedness, selected-only errors, eager logic and exact-number controls.
3. **Rebuild construction and research independently.** Compare old and
   candidate `bootstrap-export` artifacts, raw/selected gates, invalid-schema
   categories, `bootstrap-codegen` Rust drift and `bootstrap-executor` feature
   results. Run the native constructor and oracle checks; inspect recursive
   build and installed runtime closures for leaks. Port and review trace hooks,
   prove the patch can be stripped to pristine candidate bytes, run the Go
   observer/trace tests, `default-observer` and `bootstrap-research`, and compare
   public observations with trace results and independent controls. A broken
   research consumer blocks promotion unless explicitly isolated with a named
   follow-up and separately labeled provenance; no silent fallback.
4. **Reconcile conformance and promote last.** Review inventory paths, adapter
   guards and each changed case with #368. Use the pinned sandbox
   `upstream-corpus-inventory` and `upstream-conformance` checks; compare
   `results.jsonl` by path/case and classify upstream semantic/diagnostic drift,
   harness breakage, native regression or a named unsupported boundary. Keep
   source license/notices and attribution for any translation. Approve changed
   expectations independently before changing the baseline; don't generate it
   from native output, convert errors/timeouts into unsupported rows, or claim
   coverage from file counts. Rerun both gates on the final paired receipt and
   run full Shaka preflight and real sandbox builds before publication.
