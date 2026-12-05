# #401: opt-in v0.18 candidate executor and closure probe

Base `7b278e3fb8d301adfecf75963e96f02fc5d13c81`. This is not a pin
change or a Go-free build. The only executor input replacement is `jsonExports`:
`cue-v018-candidate-executor` passes [#523's complete instruction-meet bundle](upstream-v0.18-candidate-build.md#opt-in-instruction-meet-follow-up)
to the normal regeneration/build recipe. It keeps the same Rust source,
Cargo/feature checks, pinned v0.16.1 test oracle and joined seed (six binaries,
five constructors). The candidate Go CLI reaches construction through the bundle;
the reviewed bundle remains a **comparison** input of that bundle, not a fallback.
The seeds do not take either bundle. No candidate observer or trace is routed here.

The ordinary `cli-package.nix` installs just `bin/cuestacean` as
`cue-v018-candidate-cuestacean`. `cue-v018-candidate-codegen` separately replays
regeneration with the exact joined seed and candidate bundle against the
committed Rust goldens, including the raw Pratt and both raw instruction overrides.
Goldens are verifier inputs, not seed inputs. The required `bootstrap-codegen`
check still uses the reviewed bundle and the compiled production executor.
All three new targets are explicit packages, not new defaults, apps or CI checks.

## Build provenance: local queries, no realization

From the workspace root, in Bash with Nix 2.34 and jq. Keep the scratch directory
for the remaining gates. `.drv` requisites are **recursive build dependencies**;
they are not evidence about what the installed CLI retains.

```bash
set -euo pipefail
export LC_ALL=C
flake="path:$(pwd -P)?dir=infra/tooling"
work=$(mktemp -d)
opts=(--offline --option allow-import-from-derivation false
      --no-update-lock-file --no-write-lock-file)
drv() { nix eval "${opts[@]}" --raw "$flake#$1.drvPath"; }
q() { nix-store --option substitute false --option keep-outputs false --option keep-derivations false -q "$@"; }
out() { q --outputs "$1"; }
pinned=$(drv default)
candidate=$(drv cue-v018-candidate-executor)
reviewed=$(drv exports)
bundle=$(drv cue-v018-candidate-exports-instruction-meet)
cli=$(drv cue-v018-candidate-cuestacean)
codegen=$(drv cue-v018-candidate-codegen)
seed=$(q --references "$pinned" | grep -E -- '-bootstrap-codegen-seed\.drv$')
oldcue=$(q --references "$pinned" | grep -E -- '-cue-0\.16\.1\.drv$')
newcue=$(drv cue-v018-candidate)

# Substitute just the reviewed bundle's input edge and its output path in the
# rendered environment. Compare the entire remaining derivation, including hooks.
nix derivation show --offline "$pinned" "$candidate" > "$work/executors.json"
jq -e --arg p "${pinned##*/}" --arg c "${candidate##*/}" \
  --arg r "${reviewed##*/}" --arg b "${bundle##*/}" \
  --arg from "$(out "$reviewed")" --arg to "$(out "$bundle")" '
  .derivations[$p] as $old | .derivations[$c] as $new |
  ($old.inputs.drvs | has($r)) and ($new.inputs.drvs | has($b)) and
  ($old.env.CUESTACEAN_BOOTSTRAP_JSON == $from) and
  ($new.env.CUESTACEAN_BOOTSTRAP_JSON == $to) and
  (($old | .inputs.drvs[$b] = .inputs.drvs[$r] | del(.inputs.drvs[$r])
    | .env |= map_values(split($from) | join($to)) | del(.env.out, .outputs.out.path))
   == ($new | del(.env.out, .outputs.out.path)))' "$work/executors.json"

q --references "$candidate" > "$work/executor.direct"
q --references "$seed" > "$work/seed.direct"
q --requisites "$seed" | sort -u > "$work/seed.build"
q --requisites "$candidate" | sort -u > "$work/executor.build"
q --references "$cli" | grep -Fx -- "$candidate"
q --references "$codegen" > "$work/codegen.direct"
for path in "$seed" "$bundle"; do grep -Fx -- "$path" "$work/codegen.direct"; done
for path in "$seed" "$oldcue" "$bundle"; do grep -Fx -- "$path" "$work/executor.direct"; done
for path in "$newcue" "$reviewed"; do grep -Fx -- "$path" "$work/executor.build"; done
for name in native-codegen-core native-{scan,unify,pratt,instruction}-codegen; do
  constructor=$(drv "$name")
  grep -Fx -- "$constructor" "$work/seed.direct"
  test -d "$(q --binding src "$constructor")"
  test ! -e "$(q --binding src "$constructor")/generated"
done

# Include exact source identities even when the path name is just "source".
# Capture Go source/vendor drv roots as well as their output paths.
for path in "$oldcue" "$newcue"; do
  q --references "$path" | grep -E -- '-(source|go-modules|vendor)\.drv$'
done | sort -u > "$work/go-inputs"
while IFS= read -r path; do printf '%s\n' "$path"; out "$path"; done \
  < "$work/go-inputs" > "$work/forbidden"
for path in "$oldcue" "$newcue" "$reviewed" "$bundle" "$pinned" "$candidate"; do
  printf '%s\n' "$path"; out "$path"
done >> "$work/forbidden"
research='-(default-observer|default-trace|bootstrap-research|cue-v018-candidate-observer)'
not_found() {
  local status=0
  grep "$@" || status=$?
  test "$status" -eq 1
}
not_found -Fx -f "$work/forbidden" "$work/seed.build"
not_found -E -- "${research}|-(bootstrap-legacy-codegen-seed|cuestacean-bootstrap-json)|-verification(\.|$)" "$work/seed.build"
not_found -E -- "$research" "$work/executor.build"
printf '%s\n' bootstrap-ast-codegen bootstrap-codegen bootstrap-lower-codegen \
  bootstrap-pratt-codegen bootstrap-scan-codegen bootstrap-unify-codegen > "$work/seed.expected"
ls -1 "$(out "$seed")/bin" > "$work/seed.actual"
cmp "$work/seed.expected" "$work/seed.actual"
```

## Serialized sandbox and installed-output gates

Dry-run all three packages before realizing any. Stop if anything beyond the
candidate executor, its one-binary package and the golden replay needs building
(or if anything needs fetching). Budget **one local Nix job, two advertised
cores**, 900 s per derivation, 300 s silent, 20 min wall for the series on a warm
store. These are proposed limits, not measured runtimes or hard CPU/RAM quotas.
Keep logs for provenance and run one series at a time, including any later
`--rebuild`. A timeout is not a parity result.

```bash
build=("${opts[@]}" --no-substitute --max-jobs 1 --cores 2 --option builders ''
       --option sandbox true --option sandbox-fallback false
       --option timeout 900 --option max-silent-time 300 --no-link)
targets=("$flake#cue-v018-candidate-executor" "$flake#cue-v018-candidate-cuestacean"
         "$flake#cue-v018-candidate-codegen")
nix build "${build[@]}" --dry-run "${targets[@]}"
# Coordinator only, after reviewing the plan:
timeout -k 15s 20m nix build "${build[@]}" -L "${targets[@]}" 2>&1 | tee "$work/sandbox.log"
```

Require the normal executor Cargo/build/test gates and the independent replay
of the formatted Rust against the goldens to pass. Recheck the complete bundle
bytes and record output hashes. For runtime, require the same recursive
references as the reviewed installed CLI modulo their roots; also explicitly
exclude build/Go inputs. Run the installed binary, not `nix run` or a binary
from the executor's build directory. The file fixtures below have independent
expected results and do not consult either Go executable.

```bash
diff -r "$(out "$reviewed")" "$(out "$bundle")"
installed=$(out "$cli")
reviewed_cli=$(out "$(drv cuestacean)")
out "$seed" >> "$work/forbidden"
for root in "$installed" "$reviewed_cli"; do
  nix path-info --offline --recursive "$root" | sort -u > "$work/${root##*/}.runtime"
  grep -Fx -- "$root" "$work/${root##*/}.runtime"
  grep -Fxv -- "$root" "$work/${root##*/}.runtime" > "$work/${root##*/}.deps"
done
diff -u "$work/${reviewed_cli##*/}.deps" "$work/${installed##*/}.deps"
not_found -Fx -f "$work/forbidden" "$work/${installed##*/}.runtime"
cmp "$(out "$candidate")/bin/cuestacean" "$installed/bin/cuestacean"
mkdir "$work/home"
printf '40 + 2\n' > "$work/ok.cue"
printf '1 & 2\n' > "$work/conflict.cue"
printf '42\n' > "$work/expected"
run_cli() (
  cd "$work"
  timeout -k 2s 10s env -i PATH=/nonexistent HOME="$work/home" "$installed/bin/cuestacean" export "$@"
)
run_cli ok.cue > "$work/stdout" 2> "$work/stderr"
cmp "$work/expected" "$work/stdout"
test ! -s "$work/stderr"
status=0
run_cli conflict.cue > "$work/stdout" 2> "$work/stderr" || status=$?
test "$status" -eq 1
test ! -s "$work/stdout"
grep -F 'conflicting integer values 1 and 2' "$work/stderr"
nix hash path "$(out "$candidate")" "$installed" "$reviewed_cli"
sha256sum "$installed/bin/cuestacean" "$reviewed_cli/bin/cuestacean"
```

An optional reproducibility run can rebuild just the candidate executor with
those same caps after its first successful build. Neither runtime parity nor
an executor success would clear the separate [upgrade gates](upstream-v0.18-review.md#staged-upgrade-gates-not-run).

## Observed on x86_64-linux

- Offline no-IFD evaluation preserved all 47 existing package identities,
  49 non-snapshot checks, three apps, two devshells and the formatter on each
  of `x86_64-linux`, `aarch64-linux` and `aarch64-darwin`. The
  `markdown-links` and `shell-quality` snapshot derivations see the edits;
  neither recipe changed.
- The rendered executor comparison succeeded. Both use
  `rs87rqw6il7c10zfbdpgz5zy4yqkz54p-bootstrap-codegen-seed.drv`: five
  constructor edges, six installed seed names, and no forbidden paths in the
  1,750-path recursive `.drv` requisites. The candidate executor's build
  requisites include both Go CUE derivations, as intended. The already
  realized #523 bundle matched reviewed `exports` in a recursive diff and
  both NARs hashed to `sha256-cxWmj/eAQieiTvGkfVpL2CFYrnzvYlcqgUiCKAzjnRE=`.
- The strict offline dry run listed only these derivations (under `/nix/store`):

  | Target | Planned derivation |
  | --- | --- |
  | Candidate executor | `h011fa6scnyi9dnz2vwv980yb89ljk4x-bootstrap-executor-0.1.0.drv` |
  | Installed candidate CLI | `1zp4apwvzshwcpdv022m5hpb70w038z2-cuestacean.drv` |
  | Seed golden replay | `dc6xa8m1mzishkr46zh7ckfld1brv354-cuestacean-bootstrap-codegen.drv` |

  No fetch or substitution was planned. A strict offline build of exactly
  these three derivations completed with one job and two cores. The normal
  executor regeneration and Cargo gates passed, and the independent seed
  replay matched the committed Rust goldens. The candidate bundle still
  matched the complete reviewed bundle.
- The installed CLI had exactly the reviewed recursive runtime dependencies
  after excluding each closure's own root. It retained none of either Go
  toolchain input set, the bundles, or the seed. The installed binary matched
  the candidate executor's CLI and the reviewed installed CLI byte for byte
  (SHA-256 `d0823f362db59197c539861c1ac3da0e72d99b264a69666b2d0f7de6612a6743`).
  Both installed CLI NARs hashed to
  `sha256-AJ4+ly5bUgnF8uSYU118v8Xc0B1FQ3RT2+FBtGwGBQk=`. The
  candidate installed CLI exported `42` and rejected `1 & 2` with empty
  stdout in an empty environment with no executable search path. These are
  construction and runtime-isolation results, not candidate oracle or trace
  qualification.
