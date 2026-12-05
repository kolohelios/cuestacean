# Go CUE v0.18.0 public observer: bounded API port

## Port and decision

[#401](https://github.com/kolohelios/cuestacean/issues/401), Cuestacean base
`5478a5f8bb4da8b8f7f29c9758198d598b97f61f`. Use the public
`ast.File.ImportSpecs()` iterator shared by v0.16.1 and v0.18.0 in place of the
removed `ast.File.Imports` field. The first spec still fails setup with
`imports are outside the profile`, after parsing and before declaration
admission or `BuildFile`. The remaining admission checks, selected error
classification, evaluation calls, and v1/v2 wire formats are unchanged.

Both complete repository-authored Go observer suites passed against their
respective pins, using the same observer and tests. The original Go tests are
byte-identical before the additive controls; no old case, input, or expectation
was filtered or regenerated. The new controls pin exact v1/v2 bytes for plain
and packaged files with a nested selector and an unrelated conflict; they also
check exact rejection of ordinary, aliased/grouped and unused external imports,
and distinguish that rejection from a non-import declaration error. The #176
API and inline observations still give `incomplete` in both orders but keep
opposite `defaultSelected` flags (`false` forward, `true` reverse).

The `cue-v018-candidate-observer` package is now available **only by opt-in**.
It is not a required check, devshell provider, construction input, or substitute
for the pinned observer. This clears the public observer compile blocker and
establishes only the observations tested here. The Rust research checks, trace
port, evaluator, policies, production pin, and broader upgrade gates are not
changed or certified by this run.

## Sandbox receipts and reproduction

One local `x86_64-linux` series used strict Nix sandboxing (no fallback),
`--offline`, one job, two cores, at most 420 seconds per build and 900 seconds
for the series. No upstream tests, scripts, workflows, or full preflight ran.
The production observer recipe reused the exact v0.16.1 source/module and
vendor of the historical probe. The candidate used the exact source and
vendor derivations of the [candidate CLI](upstream-v0.18-candidate-cli.md)
(their NAR hashes below were rechecked) and reproduced its temporary module
name, requirement and replacement. Both used locked Go 1.26.10. The candidate
runs only `go test ./observer` in offline vendor mode with fresh caches and
without reusing cached test results. The package build checks the executable's
Go version, package path, `cuelang.org/go v0.18.0` dependency and `./upstream`
replacement using `go version -m`; source identity comes from Nix inputs, not
from Go's dependency version alone.

| Observer | Derivation (under `/nix/store`) | Output (under `/nix/store`) |
| --- | --- | --- |
| Pinned v0.16.1 | `l6s2rkmqg64s25yxdn707cwlq5g401cp-cuestacean-default-observer.drv` | `8ccmy8akfphyc2whalnay6jyvc0k0q7w-cuestacean-default-observer` |
| Candidate v0.18.0 | `9k90z8va2ac376h4bvlpkfnkl2v0h00c-cue-v018-candidate-observer-0.18.0.drv` | `lqa72w30yr3wm4lkjrd83vz1d29g4f43-cue-v018-candidate-observer-0.18.0` |

Both outputs contain `bin/cuestacean-default-observer`. Executable SHA-256,
pinned then candidate:

```text
f695f41dc0235c88834737c79625a785d4e3a9ec89798c57bc87fb5cd290b42a
bc023d24cffcbcf1bae7841c8c2ba256503742fcf0d3cd7cf368916cf26dbb8a
```

The first candidate setup attempt (`97nm9a60ymd3jpg2dl5syv60hrmm8czy`
derivation prefix) exited before compilation because Go ignores a module at
the sandbox temporary root. Replaying the CLI's `work` subdirectory fixed the
setup; only the candidate was retried within the same series cap. The tested
candidate derivation is identical to the one exposed by the opt-in package.

The historical witnesses below were also replayed against both sandbox-built
executables in fresh host processes with cleared environments, unusable
`PATH`, temporary home and a 10-second timeout. Both matched the handwritten
v1 and v2 stdout bytes including LF, with empty stderr; the `math` import
exited 1 with empty stdout and exactly the diagnostic plus LF. These runs are
separate from the in-sandbox Go suites.

Reproduce from the repository root with the locked inputs already realized:

```sh
flake="path:$(pwd -P)?dir=infra/tooling"
timeout -k 5s 900s nix build --offline --max-jobs 1 --cores 2 \
  --no-update-lock-file --no-write-lock-file --option build-timeout 420 \
  --option sandbox true --option sandbox-fallback false --option builders '' \
  --option netrc-file /dev/null --no-link -L --print-out-paths \
  "$flake#default-observer" "$flake#cue-v018-candidate-observer"
```

Use `nix log` on the two successful derivation paths above for the test and
build metadata receipts, and `nix-store --query --references` to inspect the
input paths.

## Paired replay of the Rust public-observer consumer

At Cuestacean `322fa3faf0355306da6653c6a9b8d4c0504ee48d`, compiled the
unchanged, standard-library-only
[`default_observer.rs`](../bootstrap/executor/tests/default_observer.rs)
with the locked Rust 1.95.0 toolchain and ran the same test binary twice.
The reviewed run used the reviewed public observer and Go CLI; the candidate
run changed both to their paired v0.18.0 outputs. Both completed with the
same 14 tests passing, no filtered tests and empty stderr. The tests retained
the handwritten exact v1/v2 observations, forward/reverse relations, separate
Go `export`/`eval` assertions, source/selector caps, and broken-provider
controls. The `cue` process was resolved only from the paired CLI's `bin`,
while observer calls retained the existing absolute-path, cleared-environment
launcher. No expectations came from captured output.

This replay compiles one integration test file directly; it is not a Cargo
feature matrix, a candidate research-provider routing change, or a sandbox
rebuild. It does not run a trace test or a holdout. From the repository root,
with the exact store inputs realized, use the following commands on Linux:

```bash
set -euo pipefail
work=$(mktemp -d)
rustc=/nix/store/wjc392lc9964vh7qiaz5gng3rz1lrdf2-rustc-wrapper-1.95.0/bin/rustc
cc=/nix/store/0592hadxldzhhd3ppc6nskslzd39fwlz-gcc-wrapper-15.3.0/bin/cc
src=bootstrap/executor/tests/default_observer.rs
old=/nix/store/8ccmy8akfphyc2whalnay6jyvc0k0q7w-cuestacean-default-observer/bin/cuestacean-default-observer
new=/nix/store/lqa72w30yr3wm4lkjrd83vz1d29g4f43-cue-v018-candidate-observer-0.18.0/bin/cuestacean-default-observer
oldcue=/nix/store/nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue
newcue=/nix/store/23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue
sha256sum --check <<EOF
2649577bbf6d5a9f1766ce96b5d1079a71e0db727bf7720642adc9a1dd0d1662  $src
f695f41dc0235c88834737c79625a785d4e3a9ec89798c57bc87fb5cd290b42a  $old
bc023d24cffcbcf1bae7841c8c2ba256503742fcf0d3cd7cf368916cf26dbb8a  $new
e67cd476bb3e54cab81b60a3a041fdc969377d659001984368bfe28a77ec294a  $oldcue
9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb  $newcue
EOF
"$rustc" --edition=2024 --test -C "linker=$cc" --remap-path-prefix "$PWD=." \
  "$src" -o "$work/observer-test"
run() {
  local label=$1 observer=$2 cue=$3
  mkdir "$work/$label"
  timeout -k 2s 80s env -i HOME="$work/$label" TMPDIR="$work/$label" LC_ALL=C \
    CUE_REGISTRY=none PATH="${cue%/*}" CUESTACEAN_DEFAULT_OBSERVER="$observer" \
    "$work/observer-test" --test-threads=1 > "$work/$label.out" 2> "$work/$label.err"
  test ! -s "$work/$label.err"
}
run reviewed "$old" "$oldcue"
run candidate "$new" "$newcue"
printf 'Observer test receipts: %s\n' "$work"
```

## Standalone sandbox consumer check

The [opt-in verifier](../infra/tooling/nix/cue-v018-public-observer-replay.nix)
repeats both Rust consumer runs in a strict sandbox. It verifies the five
input hashes above, compiles just the unchanged test target using the locked
Rust and C linker, and requires successful exit and empty stderr for both
process-isolated runs. It emits only a pass receipt, not a binary or captured
observations. No trace, executor, seed, or research-check routing changes.

On `x86_64-linux` the verifier alone built at one job and two cores:
`/nix/store/iy7p8ra0dczzpjm2gz6sdrsyhqmsn562-cue-v018-public-observer-replay.drv`.
Both sets of exact assertions passed. Its output is
`/nix/store/7kazpspywbx4wxbybax513i34ijr6krp-cue-v018-public-observer-replay`.
The provider and Go CLI pairs were already realized; no dependency was
rebuilt. This still does not qualify a trace provider or the full research
suite. Reproduce from the repository root with all locked inputs realized:

```bash
nixpkgs=/nix/store/7sa2x9c9566lfxkaxs36n3z4yayl5cy4-source
expr=infra/tooling/nix/cue-v018-public-observer-replay.nix
opts=(--offline --no-substitute --no-link --max-jobs 1 --cores 2
      --option sandbox true --option sandbox-fallback false --option builders ''
      --option allow-import-from-derivation false --option netrc-file /dev/null)
nix build "${opts[@]}" --dry-run --file "$expr" --arg nixpkgs "$nixpkgs"
# Stop if any dependency needs realization; the only allowed builder is the verifier.
timeout -k 5s 180s nix build "${opts[@]}" -L --file "$expr" --arg nixpkgs "$nixpkgs"
```

## Historical compile blocker (before the port)

[#401](https://github.com/kolohelios/cuestacean/issues/401), Cuestacean base
`a7c8c2bc89d315fe6330b6aaa2e521a5797162da`. The unchanged public observer
**does not compile** against the [candidate CLI's fixed inputs](upstream-v0.18-candidate-cli.md).
This is public Go API drift, not evidence of semantic drift. No candidate test
binary or observer executable was produced. Neither v1 observations nor v2
relations were measured against the candidate. The existing
[public observer](default-observer.md) and [relation](default-subsumption-observer.md)
contracts remain in force.

## Isolated compile receipt

One focused `x86_64-linux` Nix build targeted an opt-in scratch derivation, not
an oracle provider or required check. It used one local job, two cores, a
420-second build cap, strict sandboxing without fallback, `--offline`,
`netrc-file=/dev/null`, and the existing lock without lock updates. Both
fixed-output inputs were already realized; neither preparation nor compile
needed a fetch. Their realized NAR hashes were checked independently with
`nix hash path`:

| Input | Identity |
| --- | --- |
| CUE source | `81b90d2963ed1d60b99306e45507fe6d73f37bb5`; `sha256-PRnJ3xNrS7Pn1RmqgHFcQK1CVwrlAbdNCaUik5Vc53c=` |
| Candidate CLI vendor tree | `sha256-zjZnSMNSqphwQcPFZbuI0D/Xj/Pns+/ow5mI0HH9V9E=` |
| Go toolchain | Locked `pkgs.go_1_26`, Go 1.26.10 |

The derivation used the CLI recipe's `src` and `vendor` directly. It linked
both read-only trees into scratch, copied upstream's `go.mod` and `go.sum`,
and replayed the CLI's build-only module setup (`example.invalid/cuestacean/cue-candidate`,
`require cuelang.org/go v0.18.0`, `replace cuelang.org/go => ./upstream`). It
copied just the repository's [`main.go`](../bootstrap/oracles/default-observer/main.go)
and [`main_test.go`](../bootstrap/oracles/default-observer/main_test.go)
into `observer/`; both derivation file inputs byte-match the original files.
With fresh build/module caches, `CGO_ENABLED=0`, `GOTOOLCHAIN=local`, and Go
proxy, sum DB, workspace config, authentication and VCS access disabled, the
first build command was:

```sh
go test -c -p "$NIX_BUILD_CORES" -mod=vendor -trimpath -buildvcs=false \
  -o observer.test ./observer
```

It exited 1 before executing any tests. No upstream scripts or tests ran. The
local log (`nix log` with the derivation path below) records:

```text
/nix/store/2ssr0v8v597ngcqsgd3jnk10bdzmlkmf-cue-v018-candidate-observer-probe-0.18.0.drv
# example.invalid/cuestacean/cue-candidate/observer [example.invalid/cuestacean/cue-candidate/observer.test]
observer/main.go:146:16: parsed.Imports undefined (type *"cuelang.org/go/cue/ast".File has no field or method Imports)
```

The derivation directly references the same source and vendor `.drv`s as the
candidate CLI plus Go 1.26.10. The vendored `cuelang.org/go/cue/ast/ast.go`
byte-matches the candidate source file.
[`ast.File` in v0.16.1](https://github.com/cue-lang/cue/blob/6d609d768f1686f9a3a2a20197cacdbb70e5c79d/cue/ast/ast.go#L1087-L1095)
has the deprecated `Imports` field; the
[v0.18.0 declaration](https://github.com/cue-lang/cue/blob/81b90d2963ed1d60b99306e45507fe6d73f37bb5/cue/ast/ast.go#L1261-L1273)
does not. Both versions expose the public `File.ImportSpecs()` iterator. This
identifies a possible future compatibility edit, not a tested port. The
existing guard rejects imports before `BuildFile`; dropping the guard or
weakening admission is not a way to claim compatibility.

## Independent v0.16.1 witnesses (not candidate output)

Separately invoked the already-built pinned observer, without a rebuild, from
`/nix/store/kziagf7r5z1vzjymrxsfwsqm5h1qimzl-cuestacean-default-observer/bin/cuestacean-default-observer`
(production `default-observer` derivation `303m6ck2yx0dx5p2ljs1pxypxyds5nzn`).
Each call used a fresh process in a temporary directory, a 10-second timeout,
and `env -i` with a temporary home, unusable `PATH` and `CUE_REGISTRY=none`.
These were host invocations of the sandbox-built pinned binary, not runs in
the failed candidate build. Complete stdout bytes (including field order,
explicit nulls, exact integer and final LF) matched literal expectations from
the [Go tests](../bootstrap/oracles/default-observer/main_test.go) and
[#176 Rust controls](../bootstrap/executor/tests/default_observer.rs#L250-L257).
All successful calls had empty stderr.

| Input and observation | Operand flags | `defaultSelected` | `status` | `value` |
| --- | --- | --- | --- | --- |
| `a: *1\|2`, `inspect a` | null / null | true | concrete | 1 |
| `a: 9223372036854775807`, `inspect a` | null / null | false | concrete | 9223372036854775807 |
| Opposite defaults (`a: *1\|2`, `b: 1\|*2`), `unify a b` | null / null | false | incomplete | null |
| Same opposite defaults, `default-unify a b` | true / true | false | conflict | null |
| #176 (`a: (*1\|2)\|*3`, `b: *2\|1`), `unify a b` / `unify b a` | null / null | false / true | incomplete / incomplete | null / null |
| #176 inline source conjunctions below, `inspect forward` / `inspect reverse` | null / null | false / true | incomplete / incomplete | null / null |

```cue
forward: (((*1|2)|*3)&(*2|1))
reverse: ((*2|1)&((*1|2)|*3))
```

The v2 `raw-subsume` control on `a: 1|2` and `b: *1|2` returned
`accepted:false` for `a b` and `accepted:true` for `b a`, each matching the
complete three-field wire expectation. The separate setup witness
`import "math"` followed by `a: 1`, with `inspect a`, exited 1 with empty
stdout and exactly `imports are outside the profile` plus LF on stderr.

## Historical decision

That slice stayed docs-only: the scratch package and flake wiring were removed.
No test was filtered, patched or rebaselined; no fallback pinned output counts
as candidate evidence. Production observers and tests, trace, pin, corpus,
CLI parity and seed graph are untouched. A separately reviewed port must
preserve import/setup rejection, the complete v1 wire and default-flag
semantics, and the v2 relation expectations, then run the unchanged suites
and the witnesses against the fixed candidate. This result clears no upgrade
gate. No full preflight was run.
