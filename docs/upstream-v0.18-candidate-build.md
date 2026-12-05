# Mixed bootstrap construction probe with Go CUE v0.18.0

[#401](https://github.com/kolohelios/cuestacean/issues/401), based on
`edc3120a95295daa42004df81d3e85d2ee9f2119`. **The pinned bundle rebuilds;
v0.18.0 fails at the first raw Pratt lowering override.** This is a bundle
construction result, not a pin change, a completed candidate bundle, or an
executor compatibility verdict. See the [upgrade review](upstream-v0.18-review.md)
and [fixed candidate CLI](upstream-v0.18-candidate-cli.md) for provenance.
The original failing route remains intact. The [Pratt meet follow-up](#opt-in-pratt-meet-follow-up)
passes that fixture and stops at `decimal`.

## What switches

`cue-v018-candidate-exports` calls the same `makeJsonExports` as `exports`, with
only `goCue` changed from `pkgs.cue` to the packaged v0.18.0 candidate. That
argument supplies both the `PATH` tool for the two setup imports and the
absolute `cue()` wrapper for provider import/eval/export, instruction gates,
the repeated fixture exports and the final invalid-schema loop. This is not
an overlay of `pkgs`, and it does not replace the CUE used by separate
verifiers. The diagnostic package feeds no production root, seed, executor,
corpus, observer or trace. The existing `exports` and required
`checks.<system>.bootstrap-export` still point to the same pinned derivation.

The [bundle recipe](../infra/tooling/nix/bootstrap-exports.nix) retains the
original schemas, fixtures, provider scripts, argument order, determinism
checks and rejection diagnostics. It copies the same six native policies,
AST builders, five delimiter scanner PROGRAMs and file/vet Pratt overlays.
The [slice](native-slice-lower-default.md), [primary](native-primary-minima.md),
[primary control](native-primary-control-minima.md) and [Pratt](native-pratt-minima.md)
provider routes still choose either materialized native DATA or the original
raw owners before composition. The [instruction boundary](native-instruction-lowering-policy.md#actual-canonical-publication-and-conserved-go-verification)
still copies canonical lowering and keeps the raw override gates. There is no
fallback from the candidate to pinned Go CUE, or from raw to selected DATA.

On `x86_64-linux`, the two derivations share all 29 other direct derivation
inputs and all 11 source inputs. After accounting for the output path and the
CUE package input/path, the derivation records, including the rendered build
script, are identical. All pre-existing package, app, devshell, formatter
and check roots compare equal to the base except `shell-quality` and
`markdown-links`: those checks snapshot repository content and see the edits.
Neither check recipe changed.

## Sandbox result

One strict offline series used `max-jobs=1`, `cores=2`, local builders only,
and no substitution or sandbox fallback. The fixed candidate executable and
native producer outputs were already realized; no Rust or Go compilation was
needed. The pinned rebuild completed all fixture exports and schema rejections
and reproduced the existing output. The candidate builder exited 1 on the first
export of `tests/valid/pratt-lowering-no-increment`, after both setup imports.
The first diagnostic was `aliases: field not allowed:` with locations in
`pratt-lowering-fragments.cue:5:2`, `pratt-lowering-tables.cue:6:2` and
`schema.cue:111:2`. The next diagnostic group was `cases.add: 12 errors in
empty disjunction:`, starting with `cases.add.field: field not allowed:`.
These are evaluation/closedness diagnostics on the unchanged provider
composition, not a missing-tool, missing-reference or Rust build failure.
The [closedness follow-up](upstream-v0.18-pratt-closedness.md) isolates the
language v0.18 strict embedding rule and tests closed repair shapes separately.
The bundle probe stops before later fixtures and the invalid-schema loop;
there is no candidate output registered in the store and no complete bundle diff.

| Route | Derivation under `/nix/store` | Result |
| --- | --- | --- |
| Pinned `exports` | `hijw46lgyp90fs51bhfxg8j190qf44r4-cuestacean-bootstrap-json.drv` | `h42ijq275fl447i8h7aml2fpz3rhcnw6-cuestacean-bootstrap-json`, NAR `sha256-cxWmj/eAQieiTvGkfVpL2CFYrnzvYlcqgUiCKAzjnRE=` |
| Candidate `cue-v018-candidate-exports` | `5pjj7g5vbx1bf5mdjnr92j2dp3d600s7-cuestacean-bootstrap-json.drv` | Failed, no output |

Use `nix log /nix/store/<derivation>` for the build logs. The candidate tool
is `7kcdn1rza8zrapmbq6n07yijcg37fja1-cue-v018-candidate-0.18.0.drv`; the
pinned tool is `cxgwbvkhgrz3jzy702jhqwm2ysxidi5b-cue-0.16.1.drv`.

## Opt-in Pratt meet follow-up

Base `a32f7e7d3e264c77e29deb157f40d4839f21cdb3` (#507), Linux x86-64.
`cue-v018-candidate-exports-pratt-meet` runs the same bundle recipe with the
same candidate CLI and fixture order. Only `tests/valid/pratt-lowering-no-increment`
opts into the [proved raw projection](upstream-v0.18-pratt-raw-proof.md). The
stager checks the exact ordered six-file input tuple, preserves the original
body, add and table owners as source, and stages their explicit closed meet
with the original override. CUE receives the unchanged `schema.cue` and that
staged source. The bundle still exports twice and checks determinism; it then
compares the normalized repaired bytes to the reviewed bundle fixture.
The reviewed bundle is a comparison dependency only, not an exporter retry,
CUE operand, or substitute provider. Canonical/file/vet Pratt DATA copies,
all other fixture routes and the final rejection loop are unchanged.

One capped strict offline sandbox series planned only the two candidate bundle
builders; the CLI, Python and all native outputs and the reviewed bundle were
already realized. The original candidate failed at raw Pratt as above. The new
candidate logged `Pratt override matches reviewed bundle bytes` after both
exports and comparisons; the matched `jq -S .` bytes have SHA-256
`38ce0aa58e2293a956e00d5a5c666900aea820cfff41dc3635ef132941aa3c55`.
It completed 49 subsequent fixture steps and first failed at **`decimal`**:

```text
#DecimalSpellingScanner.body.0: 8 errors in empty disjunction:
#DecimalSpellingScanner.body.0.else: field not allowed:
    …/scanner-schema.cue:31:2
```

A separate moduleless direct export of `scanner-schema.cue`,
`decimal-fragments.cue`, and `decimal.cue` in that order matched the reviewed
`decimal.json` under v0.16.1. The v0.18.0 export exited 1 with zero stdout
and the same first diagnostics. The [decimal closedness follow-up](upstream-v0.18-decimal-closedness.md)
isolates the closed statement projection (including on the candidate's older
language settings) and checks a two-site repair in scratch only. No scanner
source, schema or bundle route was changed. The post-Pratt bundle exited 1,
did not register an output and did not reach the final rejection loop. Later
gates remain untested.

| Candidate route | Derivation under `/nix/store` | First failing fixture |
| --- | --- | --- |
| Direct (`cue-v018-candidate-exports`) | `5pjj7g5vbx1bf5mdjnr92j2dp3d600s7-cuestacean-bootstrap-json.drv` | `tests/valid/pratt-lowering-no-increment` |
| Closed meet (`cue-v018-candidate-exports-pratt-meet`) | `raaywjbw6nx6r93bzzg1c8m6gs8rflpx-cuestacean-bootstrap-json.drv` | `decimal` |

Offline evaluation before and after matched all 43 pre-existing package
`.drvPath`s (including the native constructors and both original bundle routes),
49 non-snapshot check `.drvPath`s, three app programs, two devshell `.drvPath`s
and the formatter `.drvPath`. `shell-quality` and `markdown-links` snapshot
repository content; their recipes are untouched. No Rust, preflight,
conformance, runtime, trace or pin work was run.

To repeat just this series, use the offline options below, changing the builder
timeouts to 180 and 90 seconds respectively. Dry-run the two candidate attrs
only and stop unless the plan contains exactly the two bundle derivations above
and no fetches. Build each separately with `timeout -k 5s 195s nix build
"${opts[@]}" -L "$flake#<attr>"` so the direct failure does not prevent the meet
probe. Both should exit 1 for the recorded diagnostics, not for a timeout or
unavailable input. `nix log --offline /nix/store/<derivation>` shows the first
failure and, for the latter route, the Pratt comparison marker.

## Reproduce with locally realized dependencies

From the workspace root in Bash. Both CLIs must already be available. Inspect
the dry run first; stop if a producer or the candidate CLI would need rebuilding.
An ordinary dry run may not list the pinned CLI if `exports` already exists,
but `--rebuild` needs it to check reproducibility of the existing output. The candidate command is
expected to fail on this revision. If a later candidate succeeds, compare
relative filenames and file bytes against the pinned output before moving on.

```bash
flake="path:$(pwd -P)?dir=infra/tooling"
opts=(--offline --no-substitute --max-jobs 1 --cores 2 --option builders ''
      --option sandbox true --option sandbox-fallback false
      --option timeout 240 --option max-silent-time 120
      --no-update-lock-file --no-write-lock-file --no-link)
nix build "${opts[@]}" --dry-run "$flake#exports" "$flake#cue-v018-candidate-exports"
nix build "${opts[@]}" --rebuild -L "$flake#exports"
nix build "${opts[@]}" -L "$flake#cue-v018-candidate-exports"
```

### Independent CLI control

No bundle runner, native producer or generated input is needed to reproduce
the failing row. Directly export the same six staged sources in the same order
with each CLI. The original two-file `literal` control yields
`{formatVersion: 1, entry: {kind: "integer", value: 42}}` under both tools.
For the Pratt override, pinned CUE exits 0 with no stderr, exports
`cases.add = {op: "lower", field: "left"}` and
`aliases.parseIndex = "parseMinimum"`, and matches the pinned bundle file
byte for byte after the same `jq -S` normalization. The candidate exits 1
with zero stdout bytes and the same first diagnostic as the bundle. This
isolates the divergence from Nix setup, provider imports and JSON sorting.
The control runs the existing store executables directly, with a clean home,
registry disabled and a timeout, not another Nix build.

```bash
(
  set -euo pipefail
  src=/nix/store/88cwgh5vsv8flyfwlps6bl3ks8b68l08-source
  pinned=/nix/store/h42ijq275fl447i8h7aml2fpz3rhcnw6-cuestacean-bootstrap-json
  old=/nix/store/nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue
  new=/nix/store/23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue
  fixture=tests/valid/pratt-lowering-no-increment
  files=("$src/schema.cue" "$src/pratt-lowering-fragments.cue" "$src/$fixture.cue"
         "$src/pratt-lowering-body.cue" "$src/pratt-add-policy.cue"
         "$src/pratt-lowering-tables.cue")
  work=$(mktemp -d)
  trap 'rm -rf -- "$work"' EXIT
  cd "$work"
  mkdir old-home new-home
  run_cue() {
    timeout -k 2s 15s env -i HOME="$PWD/$1" PATH=/nonexistent CUE_REGISTRY=none \
      LC_ALL=C TZ=UTC "${@:2}"
  }
  for label in old new; do
    run_cue "$label-home" "${!label}" export "$src/schema.cue" "$src/literal.cue" \
      --out json | jq -S . | cmp - "$pinned/literal.json"
  done
  run_cue old-home "$old" export "${files[@]}" --out json > old.json
  jq -S . old.json | cmp - "$pinned/$fixture.json"
  status=0
  run_cue new-home "$new" export "${files[@]}" --out json > new.json 2> new.stderr || status=$?
  test "$status" -eq 1
  test ! -s new.json
  test "$(head -n 1 new.stderr)" = 'aliases: field not allowed:'
  grep -Fx 'cases.add: 12 errors in empty disjunction:' new.stderr
)
```
