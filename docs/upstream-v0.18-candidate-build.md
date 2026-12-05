# Mixed bootstrap construction probe with Go CUE v0.18.0

[#401](https://github.com/kolohelios/cuestacean/issues/401), based on
`edc3120a95295daa42004df81d3e85d2ee9f2119`. **The pinned bundle rebuilds;
v0.18.0 fails at the first raw Pratt lowering override.** This is a bundle
construction result, not a pin change, a completed candidate bundle, or an
executor compatibility verdict. See the [upgrade review](upstream-v0.18-review.md)
and [fixed candidate CLI](upstream-v0.18-candidate-cli.md) for provenance.
The original failing route remains intact. The [Pratt meet follow-up](#opt-in-pratt-meet-follow-up)
passes that fixture and stops at `decimal`. The [decimal meet follow-up](#opt-in-decimal-meet-follow-up)
passes both decimal-family fixtures and stops at `string-literal`. The
[string closedness follow-up](upstream-v0.18-string-literal-closedness.md)
isolates that failure. The [string meet follow-up](#opt-in-string-meet-follow-up)
passes all five string tuples and stops at `tests/valid/lowering-left-twice`.
The [instruction meet follow-up](#opt-in-instruction-meet-follow-up) completes
construction and matches the entire reviewed bundle; the pin stays unchanged.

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
language settings) and checks a two-site repair in scratch. The Pratt-only
route does not use that repair. The post-Pratt bundle exited 1,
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

## Opt-in decimal meet follow-up

Base `daf74cd90bbe109ca9b632a9b4fc8a01b2a567f6`, Linux x86-64. The additional
`cue-v018-candidate-exports-decimal-meet` route retains the Pratt meet and adds
only [#511's two `#ScanIf &` source meets](upstream-v0.18-decimal-closedness.md#scratch-repair-at-two-statement-owners).
For `decimal` and `integer-literal`, the same stager used by the source replay
checks the ordered `(scanner-schema, decimal-fragments, selector)` paths and
all three reviewed file hashes. It refuses to write if the tuple has drifted.
Only the fragment operand is replaced, with a fresh CUE file that types the
sign step and the inner zero-run check before the enclosing definitions close.
The original schema, selector, explicit unsigned `else`, and recursive types
stay in place. There is no source opening, language flag or stored PROGRAM
operand. Each fixture still exports twice, compares `jq -S .` bytes for
determinism, and now compares those bytes to its own pinned bundle file.

Independent of the bundle, fresh unsorted exports match each fixture's own
unchanged v0.16.1 export (4154 and 15864 bytes, respectively). The [source replay](upstream-v0.18-decimal-closedness.md#replay-and-remaining-gates)
also verifies both live `else` refinements, schema negatives, the unchanged
candidate failures and the stager's fail-closed tuple checks.

One strict offline sandbox series planned only these three bundle builders,
with all dependencies already realized. Each exited 1 at the following
fixture; none registered an output:

| Candidate suffix after `cue-v018-candidate-exports` | Derivation under `/nix/store` | First failing fixture / first diagnostic |
| --- | --- | --- |
| None | `5pjj7g5vbx1bf5mdjnr92j2dp3d600s7-cuestacean-bootstrap-json.drv` | `tests/valid/pratt-lowering-no-increment` / `aliases: field not allowed:` |
| `-pratt-meet` | `raaywjbw6nx6r93bzzg1c8m6gs8rflpx-cuestacean-bootstrap-json.drv` | `decimal` / `#DecimalSpellingScanner.body.0: 8 errors in empty disjunction:` followed by `.else: field not allowed` on that path |
| `-decimal-meet` | `nb1c3rnya5227w1habh0nifl5zn3b9n7-cuestacean-bootstrap-json.drv` | `string-literal` / `#StringLiteralScanner.body.0: 7 errors in empty disjunction:` |

The new route logged `Pratt override matches reviewed bundle bytes`, then
`decimal matches reviewed bundle bytes` and `integer-literal matches reviewed
bundle bytes`. It got through `identifier` and stopped at the first export
of `string-literal`. The next line was `#StringLiteralScanner.body.0.op:
conflicting values "advance" and "if":`, with locations including
`string-literal-fragments.cue:88:24` and `:92:7`. This records the observed
CUE evaluation failure, not its root cause. This route does not include the
[scratch string repair](upstream-v0.18-string-literal-closedness.md#bounded-two-site-scratch-repair).
There is no full bundle comparison, and later fixtures and the final
invalid-schema loop remain untested on this route.

Offline evaluation compared all existing package, app, devshell, formatter
and check identities on `x86_64-linux`, `aarch64-linux` and `aarch64-darwin`.
Only the repository snapshots in `shell-quality` and `markdown-links` changed;
their recipes did not. The pinned route and both prior candidate recipes keep
their derivations. No decoder/limit, golden, native, conformance, trace or pin
change was made; no compiler/decoder run, Rust build or preflight was needed
for these construction receipts.

To replay, use the settings below with `max-silent-time=90`. Dry-run just the
three candidate attrs; stop unless exactly the three derivations in the table
are planned and nothing needs fetching. Run each separately with
`timeout -k 5s 255s nix build "${opts[@]}" -L "$flake#<attr>"` and check that it
exits 1 for the recorded diagnostic, not a cap or setup failure. Read the
comparison markers and first diagnostics with `nix log --offline` on the listed
derivations. Do not rebuild the reference bundle for this series.

## Opt-in string meet follow-up

Base `eab8971f08f64ce25413ffe03bcfc8d46ce75d72`, Linux x86-64. The additional
`cue-v018-candidate-exports-string-meet` route retains the Pratt and decimal
meets and stages only [#515's two `#ScanIf &` source meets](upstream-v0.18-string-literal-closedness.md#bounded-two-site-scratch-repair).
The [shared bundle stager and replay](../infra/tooling/string-literal-closedness-probe.py)
check the exact ordered `(scanner-schema, string-literal-fragments, selector)`
tuple, all three original source hashes, both unique edit anchors and the staged
fragment hash before creating a fresh file. The string branch changes only the
fragment operand, keeping the original schema and selector for `string-literal`
and each of `string-no-unicode`, `string-no-wide`, `string-nested`, and
`string-unrolled` under `tests/valid/`. The stager refuses drift or an existing
output. No CUE source is opened, no language version is forced, and no exported
PROGRAM becomes a CUE operand. The same loop exports each fixture twice,
compares the sorted results, and compares those bytes to that fixture's own
reviewed bundle file before publication. Independent CLI replay checks fresh raw
bytes against the original v0.16.1 tuples and retains both live `else`
refinements, their frozen counterexamples, and the schema negatives.

The strict offline plan contained only
`/nix/store/6krfa30mn8avskzqw08jlgyiybxxwn4d-cuestacean-bootstrap-json.drv`;
no fetches or dependency builds were needed. Its sandbox log confirms the
Pratt override, both decimal-family fixtures and all five string byte comparisons.
The first later failure is the first export of `tests/valid/lowering-left-twice`:

```text
#InstructionLowering.aliases.length: field not allowed:
    …/lowering-fragments.cue:60:27
    …/schema.cue:111:12
```

The builder exited 1, not on a timeout. The expected output
`/nix/store/7wkqv5bzfb3p7j64qn6nq1zv8rgcj9qv-cuestacean-bootstrap-json` is
not registered as valid; there is no complete bundle diff. That sandbox run
attempted no subsequent fixture, final invalid-schema loop, or instruction
repair. The [instruction closedness follow-up](upstream-v0.18-instruction-closedness.md)
replays the unchanged tuple and clears only the alias blocker in scratch;
the independent cases failure remains.

Offline evaluation matched all 45 existing package identities (including
`exports` and the three earlier candidate routes), 49 non-snapshot checks,
three apps, two devshells and the formatter on `x86_64-linux`, `aarch64-linux`
and `aarch64-darwin`. Only the repository snapshots in `markdown-links` and
`shell-quality` changed; their recipes are untouched.

To replay only this probe from the workspace root, use the existing local Nix
cache for locked inputs but an empty home, no user Nix config and no credentials.
Stop unless the plan lists only the one bundle builder above (and no fetches).
If a later run succeeds, compare the whole tree to the reviewed bundle, not
just the eight fixture markers.

```bash
flake="path:$(pwd -P)?dir=infra/tooling"
attr=cue-v018-candidate-exports-string-meet
drv=/nix/store/6krfa30mn8avskzqw08jlgyiybxxwn4d-cuestacean-bootstrap-json.drv
work=$(mktemp -d)
mkdir "$work/home"
clean=(env -i HOME="$work/home" PATH=/run/current-system/sw/bin LC_ALL=C TZ=UTC
       XDG_CACHE_HOME="${XDG_CACHE_HOME:-$HOME/.cache}" NIX_USER_CONF_FILES=/dev/null)
opts=(--offline --no-substitute --max-jobs 1 --cores 2 --option builders ''
      --option builders-use-substitutes false --option sandbox true --option sandbox-fallback false
      --option netrc-file /dev/null --option access-tokens '' --option extra-sandbox-paths ''
      --option timeout 240 --option max-silent-time 90
      --no-update-lock-file --no-write-lock-file --no-link)
timeout -k 2s 45s "${clean[@]}" nix build "${opts[@]}" --dry-run "$flake#$attr" > "$work/plan" 2>&1
if printf 'this derivation will be built:\n  %s\n' "$drv" | cmp - "$work/plan"; then
  if timeout -k 5s 255s "${clean[@]}" nix build "${opts[@]}" -L "$flake#$attr"; then
    out=$("${clean[@]}" nix-store --query --outputs "$drv")
    diff -r --no-dereference \
      /nix/store/h42ijq275fl447i8h7aml2fpz3rhcnw6-cuestacean-bootstrap-json "$out"
  fi
fi
"${clean[@]}" nix log --offline "$drv"
```

## Opt-in instruction meet follow-up

Base `54d281c88e48850230b2ab4e0532067794d8935c`, Linux x86-64. The additional
`cue-v018-candidate-exports-instruction-meet` route retains the Pratt, decimal
and string meets and uses [#521's closed aliases and cases projection](upstream-v0.18-instruction-cases.md)
for exactly two raw instruction selectors: `tests/valid/lowering-left-twice`
and `tests/valid/lowering-reverse`. The latter is a distinct Module override,
not the left-twice tuple in reverse operand order. The shared replay compares
both selectors in both operand orders with fresh, unchanged v0.16.1 exports
and their own reviewed bundle fixtures. The natural selector on the raw tuple
remains a replay control only. Canonical `lowering.json` is still a native copy.

The [shared stager](../infra/tooling/instruction-closedness-probe.py) checks the
14 ordered paths and all 14 input byte hashes, including the live selector,
Unary DATA, and the imported Text and Binary Tables CUE bytes. It requires
unique edit anchors, the reviewed staged fragment hash, and a fresh output
path. Reordered or missing operands, a provider or selector substitution,
mutation of any input's bytes, and writing over an existing output all reject.
Only operand 2 of each full export changes. The rendered builder differs
from the string route only by the staging and comparison hooks, with identical
input derivations. In particular, both repeats run the original ten gates
with the original bridge. Raw Module/First/Step, Core and Right → R → Group
and Runtime remain source. The reviewed JSON is a byte oracle only; there
is no fallback, forced language, schema opening, or provider swap.

The strict offline dry run planned only the new bundle derivation, with all
inputs already realized. One sandbox build under the caps below exited 0,
logged all ten staged fixture comparisons and finished the unchanged final
invalid-fixture rejection loop. Both instruction fixtures matched their own
reviewed normalized bytes:

| Selector in `tests/valid/` | Bytes | SHA-256 |
| --- | ---: | --- |
| `lowering-left-twice` | 15,552 | `81b29cbbff20c10458dc560281e70709185204a63c5e226b9dd9386acfa241b1` |
| `lowering-reverse` | 15,556 | `197c4d35e06203dbbb314fab378da1eb3929750f9c434a2468f7dafab461007b` |

| Receipt | Store path (under `/nix/store`) |
| --- | --- |
| Derivation | `8k0ygl1s374ydl1dx7sb3zdc24g4718x-cuestacean-bootstrap-json.drv` |
| Candidate output | `0bj7j2c60m1hk4ng9fq20j995m6bdalw-cuestacean-bootstrap-json` |
| Reviewed `exports` | `h42ijq275fl447i8h7aml2fpz3rhcnw6-cuestacean-bootstrap-json` |

The complete recursive tree diff exited 0 with no output (266 files in each
bundle). Both NARs hash to `sha256-cxWmj/eAQieiTvGkfVpL2CFYrnzvYlcqgUiCKAzjnRE=`.
The `nix log --offline` stdout SHA-256 was
`72521dd3d8a02fbd3d9e8c39d87efb34e469c8862e0972cca0aa337be61ae573`.

Offline evaluation matched all 46 existing package identities (including
`exports` and all four earlier candidate bundle routes), 49 non-snapshot
checks, three apps, two devshells and the formatter on `x86_64-linux`,
`aarch64-linux` and `aarch64-darwin`. The `markdown-links` and `shell-quality`
repository snapshots see the edits; their recipes are unchanged. No additional
builds or full preflight ran. Construction parity for this route does not
validate generated Rust, executor, conformance, trace, or a pin change.

To replay only this sandbox probe, use the settings in the string meet
section above with the new attr and derivation from this section and add
`--option allow-import-from-derivation false` to `opts`. Require the dry run
to contain only that builder and no fetches or substitutions. If the output
is already valid, compare it to the reviewed tree without another build.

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
