# Mixed bootstrap construction probe with Go CUE v0.18.0

[#401](https://github.com/kolohelios/cuestacean/issues/401), based on
`edc3120a95295daa42004df81d3e85d2ee9f2119`. **The pinned bundle rebuilds;
v0.18.0 fails at the first raw Pratt lowering override.** This is a bundle
construction result, not a pin change, a completed candidate bundle, or an
executor compatibility verdict. See the [upgrade review](upstream-v0.18-review.md)
and [fixed candidate CLI](upstream-v0.18-candidate-cli.md) for provenance.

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
