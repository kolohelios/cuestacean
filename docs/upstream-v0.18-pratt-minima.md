# #401: Pratt minima on Go CUE v0.18.0

`packages.x86_64-linux.cue-v018-candidate-pratt-minima` is an opt-in verifier
for the [native index and slice minima](native-pratt-minima.md). It uses the
[fixed candidate CLI](upstream-v0.18-candidate-cli.md) only as the live Go
oracle in the functional evidence. The native minimum owner/root pairs,
spec exporter, Pratt driver, reviewed JSON bundle, provider and independent
expectations stay fixed. In particular `file-pratt` still compiles with its
reviewed file-specific lowering policy. This does not promote a production
pin or qualify a candidate executor.

## Guard and functional replay

At Cuestacean `27ec8506a80ceaad0f26b94dc2916651676b84a6`, the candidate with
unchanged [`test-pratt-minima.sh`](../infra/tooling/test-pratt-minima.sh)
exits 1 at the exact language-version guard, with empty stdout and stderr.
`cue-version` reports `CUE language version v0.18.0`; the only `cue-argv`
entry is `version ` (with a trailing space), and no `receipts/consumer`
is produced. No export or provider negative ran in this lane.

The candidate stages a copy of the same script, requiring exactly one
matching guard line and replacing only `v0\.16\.1` with `v0\.18\.0` on
that line. There is no version fallback or change to schemas, selectors,
provider routing, or diagnostic predicates. On the host, reviewed and staged
candidate both exit 0 with empty stderr. The original harness still checks:

- All eight PROGRAM routes in both orders, including the reconstructed inline
  minima, raw-owner composition, selected native minima, independent whole-JSON
  and whole-Rust expectations, and committed goldens. The reviewed bundle-byte
  and source-identity checks remain active.
- High-minimum and opposing-preference raw/frozen distinctions, missing,
  invalid and wrong-owner fail-stop, closed extra-field rejection, backfill
  and recovery. The negative runner must reject a wrong exit status and
  leaked stdout. Matching rejection categories do not imply byte-identical
  CUE error messages.
- Each owner preference reversed separately and checked by live Go export and
  the native exporter, then restored. Base, index-100 and slice-100 JSON/Rust
  pairs are staged for `pratt` and `file-pratt`; restored output must match
  base and the six alternate routes must not consume the selected mutations.

The two functional evidence trees have the same file inventory. All 611
`.json` and 34 `.rs` files match byte-for-byte, including all 12 staged
runtime files. The 62 diagnostic category witnesses and the completion receipt
also match. Raw diagnostics, CUE eval text and temporary path-bearing source
and route receipts are not parity assertions.

## Full native producer attestation

The opt-in wrapper reuses both full attestations, one per producer. It keeps
all reviewed exclusions and adds the candidate CLI, source and vendor outputs
and derivations, and the candidate evidence and staged script identities.
The producer and exporter roots, recursive closure checks, exact inventories,
source-byte comparisons and copied registrations are unchanged. The host
wrapper produces byte-identical `provenance/` for both lanes (48 files),
including both native derivations and closures. The candidate evidence is
copied only after both attestations succeed; neither lane supplies a
construction input.

Offline, no-IFD evaluation preserves the required `native-pratt-minima` and
`cuestacean-pratt-minima-evidence` derivations and their rendered recipes.
The separate `pratt-minima-runtime-{base,index,slice}` checks still consume
reviewed evidence and retain their derivations; the staged runtime files
above are functional evidence, not candidate runtime test results.

## Receipts and replay boundary

| Receipt | SHA-256 |
| --- | --- |
| Staged `test-pratt-minima-v018.sh` | `e6828a11b868d3037f34f5f45c3431ee132e7b59f6abe834bffdfb25d597e14f` |
| Matching JSON/Rust manifest | `5f7bec44a42e605a37c4dd62c0d3d7baa650902749d8879236442adbd1d4d333` |
| `receipts/categories` | `2d20b150e0a1db973f9681ebc818a2034270a3535db2b1fd542770e333b5d133` |
| `receipts/consumer` | `2726e1b607d4c5741f81aed52c0c53b2b523b66e37826c25996eda1a02c9c85f` |
| Matching `provenance/` manifest | `02faac7083e72931ed862d70b8ecae47a34e1d4f35c953675a0086402db25d95` |

Each manifest has one `sha256sum` line per file, sorted by relative path
in `LC_ALL=C`, without a leading `./`. Paths are relative to the functional
evidence root (excluding `provenance/`) or to `provenance/` for the attestation.

To inspect the two top-level recipes without building, use an explicit
workspace root and render the returned derivations with
`nix derivation show --offline`:

```bash
flake="path:$(pwd -P)?dir=infra/tooling"
opts=(--offline --no-write-lock-file --option allow-import-from-derivation false
      --option substituters '' --option max-jobs 0)
nix eval "${opts[@]}" --raw "$flake#checks.x86_64-linux.native-pratt-minima.drvPath"
nix eval "${opts[@]}" --raw "$flake#packages.x86_64-linux.cue-v018-candidate-pratt-minima.drvPath"
```

For a host replay, follow the [realized-input procedure](upstream-v0.18-minima-verifier-survey.md#replay-without-builds)
with private directories, pinned Bash/stdenv and no network. First render the
functional evidence derivation listed by each wrapper. Use the candidate
script stage's rendered `text` in a scratch file, verifying the single-line
guard diff; substitute only its path in the candidate evidence invocation.
In the candidate wrapper substitute only the final copy's evidence path with
that completed host output. Leave the denied store identities and every
native attestation operand unchanged. This is offline evaluation and host
replay against realized inputs on Linux x86-64, not a Nix sandbox build,
preflight, a runtime check execution, or a pin decision.
