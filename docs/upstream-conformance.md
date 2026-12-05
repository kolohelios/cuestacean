# Upstream CUE conformance inventory

[#367](https://github.com/kolohelios/cuestacean/issues/367) freezes the upstream
inputs for the [runner (#368)](https://github.com/kolohelios/cuestacean/issues/368)
and [CI reporting (#369)](https://github.com/kolohelios/cuestacean/issues/369).
Inventory does not mean execution or compatibility. The first runner must keep
unsupported and harness-incompatible rows visible.

The [v0.18.0 upgrade review](upstream-v0.18-review.md) records the candidate
source, corpus delta and validation gates for #401. The opt-in
[conformance pilot](upstream-v0.18-conformance-pilot.md) compares both pinned
Go CLIs and native on three unchanged-archive rejections, four positive
export/vet cases from two changed evaluator archives, five
`json_syntax_error.txtar` cases, three existing ordinary-JSON
`encoding_jsonl.txtar` adaptations, and four existing typed relative-file
`cmd_filetypes.txtar` cases. It keeps the native JSONL refusal visible as
`unsupported` and does not count candidate diagnostic drift as a pass. The
pilot does not change the required v0.16.1 pin, adapter, or baseline.

## Source and reproduction

The tooling flake uses Nixpkgs `pkgs.cue.src` directly. The pinned source is
[cue-lang/cue v0.16.1](https://github.com/cue-lang/cue/tree/6d609d768f1686f9a3a2a20197cacdbb70e5c79d),
NAR `sha256-mTj3XMWByNrKjm+/MOQGLyUKIv4JJ8i6Oaphbzls84U=`. From the repo root:

```sh
nix build --no-link "path:$PWD?dir=infra/tooling#checks.x86_64-linux.upstream-corpus-inventory"
```

The required `inventory.py` entry point labels output with the v0.16.1 pin;
it is not a source authenticator. Use it with the reviewed source only. Add
`--check infra/tooling/conformance/upstream-v0.16.1.json` to compare against the
receipt. For #401, use the separate [source-only comparison](upstream-v0.18-review.md#reproduce-the-source-only-inventory),
which verifies both fixed NARs before emitting the candidate receipt or delta.
The [manifest](../infra/tooling/conformance/upstream-v0.16.1.json) records each
family's repository path, disposition, file count, extensions and digest of
ordered relative paths plus content hashes. File counts are not test case
counts; one Go test or archive may contain many subcases. Matching the manifest
detects redistributions and replacements as well as additions and removals.

The discovery walk covers every `_test.go`, every file inside recognized test
and fixture directories, all `.txtar` anywhere, and upstream CI workflows.
A `.txtar` outside a recognized family is an error. When a new upstream harness
uses different naming, inspect the source diff and extend discovery explicitly.
No upstream fixture bytes are copied into this repo. When adapters copy or
translate files, retain the upstream Apache-2.0 license and applicable notices,
record the revision and original paths, and mark modifications.

## Families and adapter boundaries

| Disposition | Families / files | Expectations and adapter | Dependencies |
| --- | ---: | --- | --- |
| `evaluator-archive` | 18 / 436 | `cue/testdata`: source members and evaluator-specific dumps or errors; includes benchmarks and documentation. Reuse standalone source members, not debug renderings as JSON goldens. | Upstream evaluator modes and a Go test harness; handle package and fixture context explicitly. |
| `cli-script` | 1 / 376 | `cmd/cue/cmd/testdata/script`: testscript status, stdout/stderr assertions, file output and embedded fixtures. Translate only a declared verb and condition subset; retain everything else as a row. | Some scripts require Go harness commands, external tools, simulated registries, platform or environment conditions. Do not run the scripts as shell. |
| `go-harness` | 113 / 222 | `_test.go` files across Go API, evaluator, parser, CLI, tooling and library packages. Internal assertions have no direct CLI equivalent. | Go compiler, test harness, build tags, and package-specific providers. Running them against Go CUE is not native conformance. |
| `subsystem-fixture` | 60 / 964 | Parser, formatter, module loading, encodings, standard library, tooling and other test trees. Fixture formats include txtar, CUE, JSON, protobuf, WASM and assorted inputs. Adapt only where the harness and expected result are understood. | Some need module/registry fixtures, generators, native tooling, embedded WASM, or Go-specific APIs. |
| `upstream-infrastructure` | 2 / 8 | `internal/_e2e/testdata` and upstream workflow definitions. Infrastructure evidence, not standalone Cuestacean tests. | External repositories or registries, credentials, Docker, and upstream CI infrastructure. Do not run as part of the offline runner. |

## Current runner (adapter v11)

```sh
nix build --no-link --print-out-paths "path:$PWD?dir=infra/tooling#checks.x86_64-linux.upstream-conformance"
```

The output directory contains deterministic `results.jsonl` and `summary.json`.
The sandboxed check runs adapter self-tests and compares both packaged CLIs.
It has no effect on native runtime or seed dependencies. Run against the pinned
source in the Nix sandbox; a temporary working directory alone is not an OS
sandbox. Neither tool inherits the caller's environment or gets a registry or
stdin. Each invocation has a five-second timeout and 1 MiB per output file.

- `encoding_jsonl.txtar`: run the two independent ordinary-JSON export assertions
  unchanged. The preceding script blocks only read fixtures; no preceding
  command supplies state to the selected assertions. Check the original JSON
  golden and negative diagnostic category, including empty stdout on failure.
  The malformed input must fail specifically for a trailing top-level value.
  Also run the original `export json: input-none.none` negative assertion with
  unchanged argv and the intact archive. Earlier export blocks only read these
  members; the later `import` and `rm` commands have not run. This must reject
  trailing top-level JSON, not the filename suffix or an unknown filetype.
- `cmd_filetypes.txtar`: run the four original relative file and package export
  assertions with the entire archive staged. Package variants preserve the
  unversioned module declaration and exercise implicit `@v0`. Three `cue:`
  assertions also run, including the two relative extensionless paths after
  reproducing the upstream file copy. Run the original negative
  `export json: somefile.cue` and `export json: somefile` assertions too: the
  latter stages exactly `cp somefile.cue somefile` before execution. Both reject
  the CUE field as malformed JSON at line 1 column 1 with empty stdout, not as
  unsupported syntax or a setup failure. No path or argv normalization is used.
  Two absolute-file exports also run. The adapter expands only the exact
  `${WORK}${/}` file operands in those assertions, separately inside each
  tool's staged fixture directory. It does not invoke a shell. The empty
  argument and unknown filetype assertions verify distinct diagnostics and
  empty stdout. The original `./somefile` assertion checks that both tools
  reject the copied file as a package directory. All export commands in this
  script now have individual rows: the three absolute package-path diagnostic
  cases and the bare standard-library lookup case remain unsupported.
- [`issue174.txtar`](https://github.com/cue-lang/cue/blob/6d609d768f1686f9a3a2a20197cacdbb70e5c79d/cmd/cue/cmd/testdata/script/issue174.txtar)
  (Apache-2.0): run its sole `export ./issue174` rejection assertion with all
  archive members unchanged, including the enclosing module and source. Go CUE
  must match `expect-stderr` byte-for-byte. Cuestacean must report the missing
  package declaration at byte zero in `issue174/issue174.cue`; only the temporary
  work directory prefix varies. Both must exit 1 with empty stdout. This checks
  directory-mode package admission, not import parsing or resolution.
- [`json_syntax_error.txtar`](https://github.com/cue-lang/cue/blob/6d609d768f1686f9a3a2a20197cacdbb70e5c79d/cmd/cue/cmd/testdata/script/json_syntax_error.txtar)
  (Apache-2.0): translate all five read-only rejection assertions to fixed
  `export FILE` argument lists; stage the complete, unchanged archive. Both
  tools must exit 1 with no stdout. The ordinary JSON cases distinguish a
  missing object comma, a colon after a top-level string, an unquoted key,
  and unexpected EOF on empty input. Diagnostics are checked by tool, including
  location: for the empty file Go CUE reports `1:1`, while Cuestacean reports
  line 1 column 0. Only the temporary directory prefix is variable in the Go
  diagnostic. For the `.jsonl` case, Go CUE must report the bad token at `8:12`;
  Cuestacean's explicit file-format refusal earns `unsupported`, not credit for
  parsing JSON Lines. A different diagnostic, acceptance, abnormal exit or
  timeout cannot satisfy that row.
- `vet_trailing.txtar`: execute the two original `vet schema.cue data.json`
  forms with their unchanged arguments and archive members. Both must fail
  for trailing input in ordinary JSON, not for a schema conflict. JSONL and
  other command blocks remain unadapted.
- `cue/testdata/export/{000,003}.txtar`: publish the unchanged `in.cue` through
  `export` using the literal expectation and live upstream executable. This
  also checks silent `vet -c in.cue` on those inputs. The unchanged
  `resolve/023_correct_error_messages.txtar` source must fail concrete vet with
  a string–integer conflict, not a parser or setup error. These commands are
  adaptations of language fixtures, not original upstream CLI script blocks,
  and do not claim parity with internal evaluator dump modes.
- `dotfile.txtar` and `issue425.txtar` name specific unsupported directory-export
  and vet forms.

Every inventoried file gets a row, with explicit subcase rows and a remainder
row for partially adapted scripts. The v11 baseline requires 29 passes, 7 known
unsupported cases and 1,998 harness-incompatible rows. Unadapted files have not
been expanded into individual Go subtests or script blocks. These are accounting
counts, not an upstream coverage percentage. For diagnostic characterization,
unchanged member bytes were separately staged under a `.json` control path to
reach the existing native strict-JSON decoder: `a: 5` gives `expected value at
line 1 column 1`, while the multi-value input gives `trailing characters at
line 2 column 1`. Those renamed paths are probes only, never runner inputs or
conformance credit. Pinned CUE was probed with the original explicit `json:`
arguments and produced the corresponding invalid-JSON categories.
Native mismatch, unexpected oracle results, setup errors and timeouts make the
check fail.

## Required baseline gate

The `upstream-conformance` check runs in the pinned Shaka validation workflow.
It compares every file's observed case IDs and outcomes with
[`baseline.json`](../infra/tooling/conformance/baseline.json). Files not listed
there must produce exactly one `file: harness-incompatible` result. The separate
corpus inventory detects unaccounted upstream changes. Missing, extra, duplicate
or reclassified results fail with the path and case ID; unexpected failures
cannot be baselined. The build output contains the full report.

On `main`, the separate **Upstream conformance report** workflow publishes
`results.jsonl` and `summary.json` as the `upstream-conformance` artifact for
30 days and shows the outcome counts in the run summary. It uses the same Nix
check, not a second baseline. It runs on pushes to `main` and can be dispatched
on `main` to republish. PRs still use the generated `cuestacean validate` gate;
publication is not a new required check and failed builds do not publish a
passing report.

When adding coverage, review the baseline diff alongside adapter and fixture
changes. Explain every classification change in the PR and link any deliberate
loss of coverage to a follow-up. For a new upstream pin, verify source provenance,
review inventory changes and affected expectations, and rerun both sandbox checks
before updating the baseline revision or adapter version. Do not regenerate the
baseline from native results as a way to make a failed run pass.

## Runner result contract

1. Enumerate the pinned inventory. Start with offline, self-contained CLI
   export/vet scripts. Decode only supported directives into typed arguments;
   never execute arbitrary upstream testscript commands. Add portable evaluator
   source via a separately documented adapter after CLI results are stable.
2. Run both pinned Go CUE and the packaged native executable on the same inputs
   with isolated directories, no ambient CUE or registry access, and explicit
   timeouts. Compare exit category and stdout/stderr according to the test's
   contract. Compare JSON after decoding with exact integers, rejecting duplicate
   keys; never round numbers through floating point or equate booleans to numbers.
3. Emit JSON Lines records with `formatVersion: 1`, `revision`, `family`, `path`,
   `case` (stable subcase identifier), `outcome` and `reason`. `outcome` is one of:
   `pass`, `mismatch`, `unsupported`, `harness-incompatible`, `error`, `timeout`.
   Keep unexpected exit failures and timeouts explicit. `unsupported` requires a
   named native boundary, not merely a failed command. Only `pass` contributes
   native conformance credit. Expose each outcome in CI separately from coverage.
