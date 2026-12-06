# #401: Candidate Go verifier for Pratt file/vet overlays

## Opt-in verifier

`cue-v018-candidate-pratt-profile` uses the same file and vet profile recipes,
native sources and compiled inputs as the required verifier. It changes only
the live Go executable and the version assertion. The latter is replaced in a
build-only copy with a unique exact anchor; the required script is unchanged.
A host replay with this one assertion changed completed both raw-owner mutation
and collision checks. All outputs matched the reviewed run byte-for-byte except
the two provenance receipts `inputs` and `cue-version`.

The strict offline sandbox plan contained just the staged script and the gate
`/nix/store/04jhnqh00lmsl6fyqaflg9mck6m0adqa-cue-v018-candidate-pratt-profile.drv`.
The gate built with one local job and two cores. Its output reproduced the
reviewed files with only the same two receipt differences. The required
verifier derivation stayed unchanged. Neither overlay owner, schema, native
constructor, nor production oracle was changed.

## Unchanged verifier replay

On `8821f1cdb4f4d5420713b15e5ee0065065366f4b`
(`x86_64-linux`), Go CUE v0.18.0 matched both assembled overlay policies in both
operand orders in the outer recipe. The full recipe nonetheless exited 1 at
its existing v0.16.1 version assertion. This is a verifier version boundary,
not an observed schema or closedness failure. No candidate gate was added.

## Full recipe replay

Extracted `buildCommand` from the evaluated required
[`native-pratt-profile-policies`](../infra/tooling/nix/pratt-profile-check.nix)
check. The candidate replay replaced exactly three occurrences of the reviewed
CUE executable path: the two outer `export` invocations and the argument to
[`test-pratt-profile-overlays.sh`](../infra/tooling/test-pratt-profile-overlays.sh).
The stored shell script was byte-identical to the repository script. Everything
else came from the same realized graph: the schema, schema gate, file/vet owners,
canonical and assembled native DATA, source fileset, jq, native spec exporter,
standalone Pratt compiler, and the reviewed bundle's `file-pratt.json` and
`vet-primary.json`. No candidate PROGRAMs or bundle were used. Each replay ran from
fresh scratch with a cleared environment and private home; the script kept its
own `env -i` and unusable `PATH` for child tools.

| Replay | Exit | Stdout | Stderr |
| --- | ---: | --- | --- |
| Reviewed Go | 0 | `CUE language version v0.16.1` plus LF (29 bytes) | Empty |
| Candidate Go | 1 | Empty | Empty |

The outer `verify` function reached the script in both runs: each profile's
`schema gate owner base` export matched assembled bytes directly, and its
`base owner gate schema` export matched after the existing jq sort. Replaying
those same comparisons separately retained both profiles' files (the full
recipe reuses the filenames). The raw reverse exports also matched across
versions and, in this replay, did not differ from the forward bytes:

| Policy | Bytes | SHA-256 (both versions, forward/raw reverse/sorted reverse) |
| --- | ---: | --- |
| File | 15872 | `b5660e48c99dd6a71770bbecb20b7ea41394896402bbad273d54e15e79011606` |
| Vet | 15768 | `8372f8c3763ea0c92f38f5b8feb5eb8dd5d8477ceda21150410fd1d0ca08d45b` |

The candidate's `cue version` itself succeeded and wrote
`CUE language version v0.18.0` (and `Go version go1.26.10`) to `receipts/cue-version`.
The first divergence was the next command, which returned 1 without output:

```sh
grep -Ex 'CUE language version v0\.16\.1' receipts/cue-version
```

An inherited shell trace confirmed that this was the last command under
`set -e`. Candidate `out/` contained only `receipts/inputs` and
`receipts/cue-version`: not even the initial copy of canonical DATA was reached.
No downstream script check ran on the candidate, including mutation-schema
exports, exact Rust substitutions, sibling/base isolation or collision checks.
The version assertion was not changed or bypassed.

The reviewed lane completed the unchanged script. It reproduced the native
per-owner exports and composition in both orders, both raw-owner mutations
with exact complete Rust call-span substitutions, the baseline and mutation
Go schema checks in both orders, and the untouched sibling and base checks.
All ten collision negatives returned jq status 5, empty stdout and the
`overlapping module leaf` diagnostic. The five reviewed script receipts and
all eight baseline/mutated policy and Rust outputs compared byte-for-byte with
the realized reviewed check output
`/nix/store/mhm5jvb8qrlqcqawrrsmf8byfbj8w30y-cuestacean-pratt-profile-verification`.

## Exact receipts

Store names below are relative to `/nix/store`. The two binaries were
`nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue` (reviewed;
`cue version (devel)`, language v0.16.1) and
`23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue`
(candidate, CUE revision `81b90d2963ed1d60b99306e45507fe6d73f37bb5`).

| Item | SHA-256 |
| --- | --- |
| Reviewed Go binary | `e67cd476bb3e54cab81b60a3a041fdc969377d659001984368bfe28a77ec294a` |
| Candidate Go binary | `9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb` |
| Reviewed `buildCommand` | `424759ddcc9799aede51c7a871e8dfb5c7b5207a1399ad7c6aef2c73119afa36` |
| Candidate `buildCommand` after path substitution | `4039212a80c03853f7d9098d4b1d6909c7795b5d32a4b660f4a8da3314910f9d` |
| Overlay shell script | `2ea76f601dd167f119da5a33a1598dad4338454a24827111a3a9decba0cbff49` |
| Canonical `pratt-lowering.json` | `39f72b603872cd912340738540edddaea7af240077fef8f0433a45907d22adf4` |
| Reviewed `file-pratt.json` PROGRAM | `5ae4816460c4cd10f23388640e3ac51c4826902b14ca8a797ab8f1caa45ec55e` |
| Reviewed `vet-primary.json` PROGRAM | `19e558415082f7b7cbb18267c6bc3834db1338c9a9c8203173bde7b8d4543bf4` |
| Reviewed `receipts/cue-version` | `c88003cdf6e0ca8c06d21c7465f23685750b157a19742e1fd51d8b3f4edefb9d` |
| Candidate `receipts/cue-version` | `c7ffbe80b00ae4607e058446f728e45c6571bc76da8bd86d775122d9738f065d` |
| Reviewed `receipts/mutations` | `5769b4ff8d0ac03fe3f8a8ce1f7ae4ebc134632954c8454b039ad7af5ae3267b` |
| Reviewed `receipts/collisions` | `2ddaf9bc500764400a1225b14db58042a3c0652467e1d62d7ae53def4d076a91` |
| Reviewed `receipts/result` | `829cd2ea8663f0e4a9a05af77c020c0fdc8ae0f333ae79077647a9b472f63624` |

### Reproduction with existing store inputs

From the repository root in Bash (Nix 2.34.9):

```bash
set -euo pipefail
flake="path:$(pwd -P)?dir=infra/tooling"
check="$flake#checks.x86_64-linux.native-pratt-profile-policies"
opts=(--offline --option allow-import-from-derivation false --no-write-lock-file)

drv=$(nix eval "${opts[@]}" --raw "$check.drvPath")
test "$drv" = /nix/store/104z9cd77fr177kpkzydqh1byv6chy6p-cuestacean-pratt-profile-verification.drv
nix build --dry-run --no-link "${opts[@]}" "$check" "$flake#cue-v018-candidate"

root=$(mktemp -d)
old=/nix/store/nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue
new=$(nix eval "${opts[@]}" --raw "$flake#cue-v018-candidate.outPath")/bin/cue
nix derivation show --offline "$drv" | jq -j '.derivations[].env.buildCommand' > "$root/reviewed.sh"
test "$(grep -oF "$old" "$root/reviewed.sh" | wc -l)" -eq 3
recipe=$(< "$root/reviewed.sh")
printf '%s\n' "${recipe//"$old"/"$new"}" > "$root/candidate.sh"

shell=/nix/store/13czpvp88x852739v5xi04s871pn35b5-bash-interactive-5.3p9/bin/bash
hostpath=/nix/store/kwc34h21my8mf7xbqm9gxs1xfx07xb4i-coreutils-9.11/bin
hostpath+=:/nix/store/1y3zm9j2w0za51ckdy6qzx4ygvvw50yv-findutils-4.10.0/bin
hostpath+=:/nix/store/j94gqsd625lr89i34h2dhhvi7x8yjjdb-diffutils-3.12/bin
hostpath+=:/nix/store/pbxald1gihb1bl9l30j764q0ibb55421-gnugrep-3.12/bin
for lane in reviewed candidate; do
  mkdir -p "$root/$lane/"{home,cache}
  rc=0
  (cd "$root/$lane"; env -i PATH="$hostpath" HOME="$PWD/home" LC_ALL=C \
    XDG_CACHE_HOME="$PWD/cache" CUE_REGISTRY=none out="$PWD/out" \
    BASH_XTRACEFD=9 SHELLOPTS=xtrace "$shell" "$root/$lane.sh" \
    9>trace >stdout 2>stderr) || rc=$?
  printf '%s\t%s\n' "$lane" "$rc"
done
printf 'Scratch receipts: %s\n' "$root"
```

Offline no-IFD eval and dry-run succeeded before and after the docs-only
change; the dry-run had empty stdout/stderr and needed no realization. The
reviewed check and its reviewed bundle, native DATA and tool derivations stayed
identical. The candidate executable, existing candidate source package, and
separate delimiter verifier were unchanged as well:

| Control | Derivation (relative to `/nix/store`) |
| --- | --- |
| Reviewed Go | `cxgwbvkhgrz3jzy702jhqwm2ysxidi5b-cue-0.16.1.drv` |
| Reviewed bundle | `hijw46lgyp90fs51bhfxg8j190qf44r4-cuestacean-bootstrap-json.drv` |
| Candidate Go | `7kcdn1rza8zrapmbq6n07yijcg37fja1-cue-v018-candidate-0.18.0.drv` |
| Candidate source package | `blhaj1s6gzz4d5jy4bq67nj91m6x4vm3-cue-v018-candidate-source.drv` |
| Delimiter round trip | `9349pqyqyffrk9a5znzx72w00z3m5qz4-cuestacean-delimiter-scanner-round-trip-0.1.0.drv` |

This unchanged-script replay did not change the flake, recipe, schema,
admission, constructor, or production pin. It was host execution, separate
from the later opt-in sandbox gate above.
