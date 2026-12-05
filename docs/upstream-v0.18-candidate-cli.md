# Isolated Go CUE v0.18.0 candidate CLI

This [#401](https://github.com/kolohelios/cuestacean/issues/401) slice implements
only the CLI part of the [upgrade review](upstream-v0.18-review.md). The
[`cue-v018-candidate` recipe](../infra/tooling/nix/cue-v018-candidate.nix) is an
explicit opt-in package. It does not replace `pkgs.cue` (v0.16.1), feed any
seed or production export constructor, change a baseline or corpus manifest, or
run as a required check. The [diagnostic construction probe](upstream-v0.18-candidate-build.md)
uses it to replay the mixed bundle separately. The [public observer port](upstream-v0.18-candidate-observer.md)
reuses these fixed source and vendor inputs in the separate opt-in
`cue-v018-candidate-observer` package. Neither package replaces a production
provider; there is no candidate trace package.

## Fixed inputs

- **Source:** the reviewed CUE commit `81b90d2963ed1d60b99306e45507fe6d73f37bb5`.
  The [commit-addressed archive](https://codeload.github.com/cue-lang/cue/tar.gz/81b90d2963ed1d60b99306e45507fe6d73f37bb5)
  was checked against the review's raw SHA-256
  `9c66bb9284d09d0469f20ff9189e6219a5a658092adf2c5d65b822145b728111`.
  Nix fixes the unpacked tree (stripping the archive root) at NAR hash
  `sha256-PRnJ3xNrS7Pn1RmqgHFcQK1CVwrlAbdNCaUik5Vc53c=`.
- **Toolchain:** `pkgs.go_1_26` from [`flake.lock`](../infra/tooling/flake.lock)
  (Nixpkgs `ac588ef1c914865dad517b337ea0eb9694a4021c`) is Go **1.26.10**
  on the verified `x86_64-linux` build. The reviewed `go.mod` requires Go
  1.26.0; `GOTOOLCHAIN=local` prevents toolchain downloads.
- **Vendor tree:** `sha256-zjZnSMNSqphwQcPFZbuI0D/Xj/Pns+/ow5mI0HH9V9E=`
  (recursive/NAR). The fixed-output vendor step runs `go mod vendor` with
  the reviewed module requirements and sums, a fresh temporary module cache,
  the public Go proxy and checksum database, and no authentication or VCS
  fallback. It requires the copied `go.sum` to remain byte-identical to the
  source. This hash fixes both the dependency files and the vendored copy of
  CUE in the build-only module. It is not the old Nixpkgs `vendorHash` or a
  drop-in `pkgs.cue.goModules` for the research programs.

## What the executable version means

Both Nix steps copy upstream's `go.mod` and `go.sum`. In that temporary copy,
`go mod edit` renames the module to `example.invalid/cuestacean/cue-candidate`,
adds `require cuelang.org/go v0.18.0`, and adds
`replace cuelang.org/go => ./upstream`. `./upstream` points to the fixed
archive, not a checkout or a proxy download of the CUE module. The copied
`tool` directive for `cuelang.org/go/cmd/cue` makes the actual CLI package a
root for `go mod vendor`. The offline build targets that package by import
path with `-mod=vendor` against the resulting read-only Nix store tree. It
also compares the vendored CLI entry point and version implementation with
the fixed source. No upstream Go source is patched.

Go writes `path cuelang.org/go/cmd/cue` and `mod cuelang.org/go v0.18.0` into
the executable's build info, followed by the replacement `=> ./upstream
(devel)`. Upstream `internal/cueversion` uses `debug.ReadBuildInfo()` and
returns `Main.Version` when `Main.Path` is `cuelang.org/go`; it does not use
the replacement's `(devel)` version. The release number therefore comes from
the build-only module requirement. It is not a VCS or linker stamp and not a
signature. With `-buildvcs=false` there is no embedded `vcs.revision`: commit
identity comes from the Nix derivation's fixed source and vendor inputs, not
from the printed version. The language version is a separate constant in the
reviewed CUE source.

The package build checks those embedded `go version -m` fields as well as
the exact executable, language and Go version lines from `cue version`. Its
authored, import-free `self` probe exports exactly `42` at language v0.18.0
and requires the `self` language gate diagnostic and empty stdout at v0.17.0.
Each invocation is time-bounded; CUE runs with an empty environment apart
from a temporary home, an unusable `PATH`, and `CUE_REGISTRY=none`. No upstream
scripts, workflows or tests run. These receipts do not establish parity or
clear the other upgrade gates.

## Reproduce the focused build

From the repository root, use the explicit workspace path and existing lock.
Only fixed-output source/dependency preparation needs network access. The
compile and smoke are in the ordinary strict Nix sandbox with Go network access
disabled, `CGO_ENABLED=0`, and no host cache or credentials. With the required
Nix inputs and tools available locally, run the second command with `--offline`
as shown; Nix may otherwise need to substitute locked build tools on a cold
host. Do not disable sandboxing to work around a build failure.

```sh
flake="path:$(pwd -P)?dir=infra/tooling"
nix build --max-jobs 1 --cores 2 --no-update-lock-file --no-write-lock-file \
  --option sandbox true --option sandbox-fallback false \
  --option netrc-file /dev/null --no-link -L --print-out-paths \
  "$flake#cue-v018-candidate.src" "$flake#cue-v018-candidate.vendor"
nix build --offline --max-jobs 1 --cores 2 --no-update-lock-file --no-write-lock-file \
  --option sandbox true --option sandbox-fallback false \
  --option netrc-file /dev/null --no-link -L --print-out-paths \
  "$flake#cue-v018-candidate"
```

On `x86_64-linux`, the vendor hash was obtained from the fixed-output hash
check and confirmed with `nix hash path` on the realized vendor tree. The
offline compile and smoke passed. The CLI derivation references both fixed
inputs and Go 1.26.10; inspect it with `nix-store --query --references` and
retrieve the in-build version and smoke receipt with `nix log`:

```text
/nix/store/7kcdn1rza8zrapmbq6n07yijcg37fja1-cue-v018-candidate-0.18.0.drv
/nix/store/23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue
```

Executable SHA-256: `9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb`.
