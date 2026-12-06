# #401: Native minima verifiers on Go CUE v0.18.0

At Cuestacean `a51295808c051acc554b8f3e1da9ddf6ce1d74f2`, all three
rendered verifier recipes passed with the reviewed Go CUE v0.16.1 oracle.
The [fixed v0.18.0 candidate](upstream-v0.18-candidate-cli.md) stopped all
three at their **language-version guard**, not at a CUE export or an
expected rejection. The only change in each scratch recipe was the first
argument to the existing shell harness: the live Go CUE executable.

## Opt-in candidate verifiers

The historical first mismatch below was a harness assertion, not a failure of
Go CUE to export a PROGRAM. The opt-in `packages.x86_64-linux` variants are:

- `cue-v018-candidate-primary-minima`
- `cue-v018-candidate-primary-control-minima`
- `cue-v018-candidate-slice-lower`

They use the fixed v0.18.0 candidate for the live oracle calls. The
[script staging helper](../infra/tooling/nix/minima-verifier-script.nix)
requires exactly one reviewed language-version assertion and changes only that
line in a separate candidate script. It does not modify the version receipt,
providers, fixtures, or expectations. The reviewed branch uses the original
script path. The candidate audits retain the same producer closure roots,
inventories and receipts and additionally reject the candidate package, source
and vendor outputs and derivations from each producer closure.

In the [staged host replay](https://github.com/kolohelios/cuestacean/issues/401#issuecomment-7452876824),
all three candidate harnesses passed. A host replay of the opt-in recipes
also passed, with all 866 retained JSON and Rust files and the producer
closure and derivation receipts matching the reviewed artifacts. This is
not sandbox evidence, a repin, or evidence that native code now constructs
the full PROGRAMs. The reviewed `checks`, export bundle, producers and
separate runtime checks are unchanged. In particular, `native-slice-lower`
under `packages` remains the native DATA producer.

## First mismatch (historical)

The [flake's check set](../infra/tooling/flake.nix) exposes
these attributes under `checks.x86_64-linux`. In particular,
`packages.x86_64-linux.native-slice-lower` is the producer, not the verifier.

| Check attribute suffix | First failing candidate command |
| --- | --- |
| `native-primary-minima` | [`test-primary-minima.sh:32`](../infra/tooling/test-primary-minima.sh#L31-L32): language guard |
| `native-primary-control-minima` | [`test-primary-control-minima.sh:31`](../infra/tooling/test-primary-control-minima.sh#L30-L31): language guard |
| `native-slice-lower` | [`test-slice-lower.sh:36`](../infra/tooling/test-slice-lower.sh#L35-L36): language guard |

All three execute the same assertion:

```bash
grep -Ex 'CUE language version v0\.16\.1' "$OUT/receipts/cue-version"
```

`cue version` succeeds in both lanes. The reviewed receipt starts with
`cue version (devel)` and contains `CUE language version v0.16.1`; the
candidate receipt starts with `cue version v0.18.0` and contains
`CUE language version v0.18.0`. Both report `Go version go1.26.10`.
The reviewed `grep` exits 0 and prints `CUE language version v0.16.1\n`;
the candidate `grep` exits 1 with **empty stdout and stderr**. The whole
recipe therefore exits 1 with `set -e`. Its stdout is **not empty**: the
preceding provenance checks print the same bytes in both lanes. Reviewed
recipe stdout is exactly candidate stdout followed by the 29-byte matched
language line; recipe stderr is empty in both lanes. Each candidate
`cue-argv` receipt (also `all-cue-argv` for slice lower) contains exactly
`version \n`, including the space. No `cue export`, `cue eval` or import
was reached, and none of the candidate lanes wrote a `receipts/result`.

## Which controls ran

Before calling the harness, both lanes completed the unchanged recorded
native-closure membership and exclusion checks, source inventories and
producer provenance checks. The two primary recipes also copied their
provenance trees before the version guard; slice lower copies its final
provenance receipts after the harness, so those are absent on candidate
failure. The existing denylist still names the reviewed Go executable
package, derivation and source; the historical replay did not extend it or
certify a new construction closure.

The reviewed lane completed the following controls. They remain in the
candidate recipes but are **unreached** behind the intact guard:

| Check | Reviewed controls |
| --- | --- |
| [Primary minima](native-primary-minima.md) | Record and conjunction owner/root exports in both orders; original, raw and selected PROGRAMs and independent Rust/goldens; opposing-default incomplete export vs frozen success and high-minimum conflict; missing/invalid/wrong-owner fail-stop, backfill and recovery; one-owner-at-a-time genuine source mutations. |
| [Primary control minima](native-primary-control-minima.md) | Complete bound/call/list tuple, including vet routing and simultaneous call/list override; original, raw and selected PROGRAMs and Rust/goldens in both orders; exact incomplete leaves vs frozen success/conflict; per-slot fail-stop, backfill and recovery; independent source-mark mutations without leakage into alternate selectors. |
| [Slice lower](native-slice-lower-default.md) | Canonical, lower-one and tail matrices in both orders with independent PROGRAM/Rust and goldens; mixed and opposing defaults, frozen conflict; missing/invalid provider fail-stop, isolated incompleteness vs backfill, closed extra field; genuine source-mark reversal and restored canonical route. |

No guard, provider, schema, fixture, golden, expectation or production pin
was adjusted. This establishes the first mismatch only: no candidate
behavior on any raw or selected PROGRAM, provider negative, or Rust check
is inferred. The separate Rust runtime checks, builds, sandbox/preflight
and publishing were outside this survey.

## Receipts

On Linux x86-64 (Nix 2.34.9), the reviewed `pkgs.cue` executable was
`/nix/store/nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue`
(SHA-256 `e67cd476bb3e54cab81b60a3a041fdc969377d659001984368bfe28a77ec294a`).
The candidate was
`/nix/store/23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue`
(SHA-256 `9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb`),
from upstream commit `81b90d2963ed1d60b99306e45507fe6d73f37bb5`.
The reviewed bundle, native DATA, spec exporter, Pratt driver, jq, rustfmt,
and all source and closure inputs stayed fixed.

The store path prefixes below expand to `/nix/store/<prefix>-cuestacean-<check>-verification`,
with `.drv` appended for the derivation. All three reviewed outputs were
already realized. Offline re-evaluation with this document present returned
the same three derivations and byte-identical reviewed recipes.

| Check | `.drv` prefix | Reviewed output prefix | Exit reviewed / candidate | Stdout bytes reviewed / candidate | Stderr bytes reviewed / candidate |
| --- | --- | --- | --- | --- | --- |
| `native-primary-minima` | `zh3vfq1v6j5rxm7qy762vlpaygq1k99g` | `cm3q5mpv0bh198c8p4jzkg4rfs4qrcp3` | 0 / 1 | 10546 / 10517 | 0 / 0 |
| `native-primary-control-minima` | `wbnigz8p56wvvmqkbgbyrkb34s2f78yz` | `6djrxwv828f8pf2fqj56n4pisbqihdsd` | 0 / 1 | 15954 / 15925 | 0 / 0 |
| `native-slice-lower` | `b6iqa6imm1rhwlfiknfhp1y09n7iwf21` | `90k3qb9wb8rxara8xp74xfk8hdjf8zfn` | 0 / 1 | 5224 / 5195 | 0 / 0 |

| Check | Reviewed recipe SHA-256 | Candidate recipe SHA-256 |
| --- | --- | --- |
| `native-primary-minima` | `5ca0ab0f4c43d0e3ec8ceea69daea5f6836f61cde7c7b67b8adca45c1c3e2c35` | `053bb12956c1b0a18294b116e6e07048e7712528a6c479d9b83474d906e49d69` |
| `native-primary-control-minima` | `c821ed82b285ea9aafd80c81d94c4d0735cf4a6032eb70442bef48028aaac794` | `eec07e403284af802e5f184be14fc9e0a5b4b57ac48b4d23e22100800940435a` |
| `native-slice-lower` | `4769fd8af93a4b2894819e17f080490755507cc996344e38c4ecf4c1639f1533` | `c0e95eeacf2bda0758500d4d20e14899f8a1200835472950f9e3cfe35d60b99c` |

| Check | Reviewed stdout SHA-256 | Candidate stdout SHA-256 |
| --- | --- | --- |
| `native-primary-minima` | `e2727cca21fd0d3e861172cba8fcf63681e4b282f25dbe9ea523680cc2c89f2e` | `c1e83a41f429b4c767523f3603f139fc2b22bbf0661f32a99ef01ec2110befe2` |
| `native-primary-control-minima` | `274bb8abf89c955a9c1e5639b2b66258efa584191d8f77a3f4e6cb3ab477fb7e` | `3a80cbeba062fb268872c5bcbbd86d6caaa6890a1bfbe11daf95da641ca0dac6` |
| `native-slice-lower` | `4d02424b6dd0232a25f71377584935b7ac82cae7c6221d0f681508f5656a2ce5` | `69eb7340d99c80d2c7f45ddcca8ea030cd3ae8a24dd7ceb57c6f488f6bb1485b` |

`cue-version` was byte-identical across checks within each lane: 317 bytes
(reviewed, SHA-256 `c88003cdf6e0ca8c06d21c7465f23685750b157a19742e1fd51d8b3f4edefb9d`)
and 220 bytes (candidate, `c7ffbe80b00ae4607e058446f728e45c6571bc76da8bd86d775122d9738f065d`).
Separate captures of `cue version` and the exact `grep` confirmed the
command statuses and streams without rerouting the harness.
The reviewed host outputs had the same file inventories as their realized
reviewed outputs; all differing files were path-bearing argv/route receipts
or expected failure `.err` files. The generated Rust and the terminating
`receipts/result` files matched byte-for-byte.

## Replay the first mismatch without builds

Run from the base workspace root in Bash with Nix, jq, Python 3 and Linux
user/network namespaces. This renders `buildCommand` from the existing
checks and verifies local store inputs before launching their pinned Bash
with the original builder arguments and stdenv. Each lane has a fresh
private home, cache, tmp and `out`, no inherited credentials, and no
network. This is a host replay, not a Nix sandbox run.

```bash
set -euo pipefail
umask 077
root=$(mktemp -d /tmp/minima-verifier-survey.XXXXXXXX)
flake="path:$(pwd -P)?dir=infra/tooling"
mkdir "$root"/nix-{home,tmp}
sys=/run/current-system/sw/bin  # adjust to host system tool directory
opts=(--offline --no-write-lock-file --option allow-import-from-derivation false
      --option access-tokens '' --option substituters '' --option max-jobs 0)
clean_nix() {
  env -i PATH="$sys" HOME="$root/nix-home" TMPDIR="$root/nix-tmp" NIX_REMOTE=daemon nix "$@"
}
old=/nix/store/nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue
new=$(clean_nix eval "${opts[@]}" --raw "$flake#packages.x86_64-linux.cue-v018-candidate.outPath")/bin/cue
nix-store --check-validity "${old%/bin/cue}" "${new%/bin/cue}"
sha256sum "$old" "$new"
for name in native-{primary-minima,primary-control-minima,slice-lower}; do
  drv=$(clean_nix eval "${opts[@]}" --raw "$flake#checks.x86_64-linux.$name.drvPath")
  j="$root/$name.drv.json"
  clean_nix derivation show --offline "$drv" > "$j"
  a="$root/$name.reviewed.sh" b="$root/$name.candidate.sh"
  jq -j '.derivations[].env.buildCommand' "$j" > "$a"
  python3 -I -B - "$a" "$b" "$old" "$new" > "$root/$name.inputs" <<'PY'
from pathlib import Path
import re
import sys

src, dst, old, new = sys.argv[1:]
body = Path(src).read_bytes()
a, b = (cue.encode() for cue in (old, new))
assert body.count(a) == 1 and b not in body
assert re.search(rb'/bin/bash \S+-test-(?:primary-minima|primary-control-minima|slice-lower)\.sh \\\n +'
                 + re.escape(a) + rb' \S*/bin/jq ', body)
changed = body.replace(a, b)
assert changed.count(b) == 1 and changed.replace(b, a) == body
Path(dst).write_bytes(changed)
for path in sorted(set(re.findall(rb'/nix/store/[a-z0-9]{32}-[a-zA-Z0-9+._?=-]+', body))):
    print(path.decode())
PY
  mapfile -t inputs < "$root/$name.inputs"
  realized=$(nix-store --query --outputs "$drv")
  nix-store --check-validity "$drv" "$realized" "${inputs[@]}"
  shell=$(jq -er '.derivations[].builder' "$j")
  stdenv=$(jq -er '.derivations[].env.stdenv' "$j")
  mapfile -t builder_args < <(jq -r '.derivations[].args[]' "$j")
  read -ra initial < <(awk -F '"' '/^initialPath=/{print $2; exit}' "$stdenv/setup")
  nix-store --check-validity "${shell%/bin/bash}" "$stdenv" "${builder_args[@]:1}" "${initial[@]}"
  printf '%s\n' "$drv" "$realized"
  sha256sum "$a" "$b"
  for lane in reviewed candidate; do
    run="$root/$name.$lane"
    mkdir -p "$run"/{home,tmp,cache}
    rc=0
    (
      cd "$run"
      env -i "$sys/unshare" -Urn "$sys/env" -i PATH=/nonexistent HOME="$PWD/home" \
        TMPDIR="$PWD/tmp" XDG_CACHE_HOME="$PWD/cache" LC_ALL=C NIX_REMOTE=dummy:// \
        stdenv="$stdenv" NIX_BUILD_TOP="$PWD" outputs=out out="$PWD/out" \
        BASH_XTRACEFD=9 SHELLOPTS=xtrace buildCommandPath="$root/$name.$lane.sh" \
        "$shell" "${builder_args[@]}" 9>trace >stdout 2>stderr
    ) || rc=$?
    printf '%s\n' "$rc" > "$run/status"
    wc -c "$run"/{stdout,stderr,out/receipts/cue-version}
    sha256sum "$run"/{stdout,stderr,out/receipts/cue-version}
  done
done
printf 'Private receipts: %s\n' "$root"
```
