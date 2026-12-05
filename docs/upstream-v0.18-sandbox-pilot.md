# #401: Opt-in v0.18 conformance sandbox verifier

[`cue-v018-sandbox-pilot.nix`](../infra/tooling/nix/cue-v018-sandbox-pilot.nix)
replays the [fixed v11 pilot](upstream-v0.18-conformance-pilot.md) and
[source-only candidate inventory](upstream-v0.18-review.md#reproduce-the-source-only-inventory)
on `x86_64-linux`. It is a standalone derivation, not a flake attribute,
required check, producer, or input to the required runner. The
[historical reconciliation](upstream-v0.18-reconciliation.md), required runner,
reviewed manifest and baseline stay unchanged. The verifier gives no new
conformance credit and does not approve an upstream upgrade. To account for
candidate paths using the already-realized receipts without replaying fixtures,
see the [read-only coverage report](upstream-v0.18-candidate-coverage.md).

## Inputs and failure boundary

Use the already-realized Nixpkgs from the tooling lock. The verifier has direct
Nix output dependencies on both Go CUE CLIs, both fixture source roots, the
historical native `cuestacean` output, and locked Python and Nix. In particular,
its native dependency carries `xzz1amz1d47fs43w48fgw5m1bswxqv3j-cuestacean.drv`'s
`out` context; it does not select the current checkout's native package. The
helper rejects unexpected paths and swapped roles. The narrow staged fileset
contains the existing adapters, reviewed receipts and renderer, not the whole
checkout. No fixture command is read from an upstream script and executed.

Each replay begins with the inventory's full-tree NAR checks and reviewed
manifest comparison. The locked `nix hash path` reads both declared source
inputs directly, offline, with `NIX_REMOTE=dummy://`, no inherited Nix config,
and no store database or daemon socket. An unavailable source, hash command
failure, or NAR mismatch stops setup before any fixture launch. The pilot
independently verifies the exact source roots/NARs and all three executable
SHA-256 receipts, then applies its unchanged role-specific contracts. The
existing pilot and renderer preserve unsupported, drift, and candidate-only
observations without turning them into passes.

The helper runs the two reports twice in distinct physical working directories
and temporary parents with private homes. It compares exact bytes, not just
counts or parsed values. It also renders the fixed v11 ledger and separately
projects the first 27 rows back to format v10 for the unchanged historical
renderer. The renderer verifies the fixed pilot and baseline digests and case
mapping. Nothing is written to the output directory until all checks pass.

| Output | SHA-256 |
| --- | --- |
| `pilot-v11.json` | `d4fd78df7587d0d3ec6ebba5a154f1b2cafebe8e82fa460c00a037da04db1c6d` |
| `candidate-inventory.json` | `7ffafe0a0a31711ed819dc5f2d9537e375f9ad7afcda1704ca74324b00fcedf6` |
| `reconciliation-v10.json` | `70b83a928cf712b0d7810154c4489e4b45b83e3ade18172ff27a9d89dcc19bf9` |
| `reconciliation-v11.json` | `48df1c47c53a28346bf7e3a1364cfe54dfddb04d91570e9bfd7694de23b1967f` |

The full inventory receipt is from the unchanged source-only host helper at
these two pins; no CLI output supplies it. The v10 projection is checked
against the existing `1525d6f2e74cc1d3bbcfc37a5212322390a7d0f247d13af33afca2da63fd8da0`
receipt and is not emitted as a separate output.

## Offline planning and coordinator-only realization

From the repository root, in Bash, with the locked store inputs **already
realized**:

```bash
hash=$(nix eval --impure --offline --read-only --option allow-import-from-derivation false --raw --expr '
  let l = builtins.fromJSON (builtins.readFile ./infra/tooling/flake.lock);
      n = l.nodes;
  in n.${n.${n.${l.root}.inputs.kolohelios-nix}.inputs.nixpkgs}.locked.narHash')
nixpkgs=$(nix-store --print-fixed-path --recursive sha256 "$hash" source)
test -d "$nixpkgs" || { echo "Missing locked Nixpkgs: $nixpkgs" >&2; exit 1; }
expr=./infra/tooling/nix/cue-v018-sandbox-pilot.nix
common=(--offline --option allow-import-from-derivation false
  --option sandbox true --option sandbox-fallback false --option builders ''
  --option substitute false --option netrc-file /dev/null)
nix eval "${common[@]}" --impure --read-only --raw --file "$expr" \
  --apply "f: (f { nixpkgs = $nixpkgs; }).drvPath"
nix build "${common[@]}" --dry-run --no-link --file "$expr" --arg nixpkgs "$nixpkgs"
```

Stop if the dry run lists anything other than the verifier to build, or lists
any fetches. In particular, a missing fixed-output source or vendor can require
network access to realize; `--offline` is not a network sandbox for those
builders. Do not use this verifier to prepare those dependencies. For the
coordinator's serialized sandbox run only, repeat the final command without
`--dry-run`, adding `--print-out-paths`. A reused output is not evidence of a
fresh sandbox run.

## Validation at introduction

Offline no-IFD evaluation and dry-run succeeded. The derivation recorded all
seven direct tool/source edges (two Go CLIs, two source roots, native, Nix and
Python), plus ordinary builder inputs. The dry run listed only the verifier.
An unexpected Nixpkgs path was rejected. The host-only replay with the declared
inputs reproduced all four output digests above on both passes. Focused helper,
pilot, runner, inventory and reconciliation tests covered role/path swaps,
NAR/hash-process failure before launch, receipt drift, reviewed manifest bytes
and fixed v10/v11 ledger accounting.

A strict offline sandbox build and separate forced rebuild of
`wrf2rfil6w385nbp8ygs43898vhf5wym-cue-v018-sandbox-pilot.drv` then passed
with one local job and two cores. Only the verifier built; no sources or
other dependencies were fetched or rebuilt. The realized output
`/nix/store/d8yqipwz5cx8n02sbjiw0p51xd699s6s-cue-v018-sandbox-pilot` contains
exactly the four JSON files above with those digests. The pilot and expanded
reconciliation also compared byte for byte with the host receipts. This
validates the opt-in verifier, not a candidate baseline or pin.

## Standalone #540/#541 adapter receipt verifier

[`cue-v018-adapter-sandbox.nix`](../infra/tooling/nix/cue-v018-adapter-sandbox.nix)
verifies the unchanged [literal](upstream-v0.18-candidate-literal.md) and
[package-path](upstream-v0.18-candidate-paths.md) helpers on `x86_64-linux`.
It excludes the diagnostic cohort, is not wired into any flake or production
check, and supplies no parity credit or baseline/pin approval.

The expression lists the eight exact `.drv`/`out` pairs: locked Python and
Nix, the reviewed and candidate source roots, both Go CLIs, the historical
native CLI, and the realized #532 output
`/nix/store/d8yqipwz5cx8n02sbjiw0p51xd699s6s-cue-v018-sandbox-pilot`.
The builder invokes locked Python by absolute path so its own path check
works without a search path. No #532 replay is needed. The only staged source
input is the narrow fileset of the wrapper,
the unchanged report helpers and their imports, the required baseline, and
the reviewed manifest. The wrapper checks the declared paths against the
helpers' fixed roles; the literal helper checks all four historical #532
receipt hashes. Both helpers retain their own input and fixture guards.

Both reports run in each of two fresh physical roots, with a separate cwd,
home, and temporary parent for each helper on each pass. The reused #532
launcher closes stdin and supplies only `HOME`, `TMPDIR`, `LC_ALL=C`,
`PATH=/nonexistent`, `CUE_REGISTRY=none`, `NIX_REMOTE=dummy://`,
`NIX_CONF_DIR=/nonexistent`, and `NIX_USER_CONF_FILES=/dev/null`. No ambient
Nix config, store database, daemon socket, registry, or upstream script is
needed. Nonzero exit, stderr, timeout, or digest drift fails verification.
The two raw stdout streams for each report must also compare byte for byte
across roots. Only then are these two files written, with no rewritten
fields or new summary (including no change to the literal's `host-only` field):

| Output | SHA-256 (both passes) |
| --- | --- |
| `candidate-literal.json` | `5253dd9a3f566ff0552a707efccd3eca9074a793e3cfe5819f446db0c65aa068` |
| `candidate-paths.json` | `cc791cc2bed227198e5e0359ece414b9cf977511f1013994abe1e79adcaee0c2` |

Use the [offline planning commands above](#offline-planning-and-coordinator-only-realization)
with `expr=./infra/tooling/nix/cue-v018-adapter-sandbox.nix`. Stop if the dry
run needs any dependency built or fetched, including the old #532 verifier.
The coordinator alone runs the strict local sandbox build and a separate
`--rebuild`, with no extra sandbox mounts; an existing output is not evidence
of a fresh run. The strict settings are required on the builder, not enforced
by an ordinary host invocation of the Python wrapper.

Offline no-IFD evaluation and dry-run listed only
`/nix/store/dc14y5vbkaair89vh5c16h1h1zl0v31q-cue-v018-adapter-sandbox.drv`.
A strict offline build at one local job and two cores produced only the two
files above, with the recorded digests, at
`/nix/store/p7f35jgpwc93ab59zlp1lak7n2viq6cy-cue-v018-adapter-sandbox`.
The focused literal (live), package-path, and #532 launcher checks passed;
an incorrect Nixpkgs pin, wrong receipt directory, and swapped source
arguments were rejected. An initial direct Python builder failed the locked
interpreter check before running fixtures; the final builder invokes the
same interpreter by absolute path rather than weakening that check.
