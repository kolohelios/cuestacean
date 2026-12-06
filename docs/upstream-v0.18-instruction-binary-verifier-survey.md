# #401: Binary instruction verifier survey on Go CUE v0.18.0

Base: `3d787e83848894549b06d99b45b145468dcac962` (`main` at survey time).
This replays the rendered `checks.x86_64-linux` recipes for
[`native-instruction-binary-tables`](../infra/tooling/nix/instruction-binary-tables-check.nix)
and [`native-instruction-binary-runtime`](../infra/tooling/nix/instruction-binary-runtime-check.nix),
not the similarly named native DATA producers. It follows the
[#549 verifier survey](upstream-v0.18-instruction-verifier-survey.md), not the
[opt-in instruction-meet bundle](upstream-v0.18-instruction-cases.md).
Both full replays pass on reviewed v0.16.1. The fixed v0.18.0 candidate passes
both sets of isolated provider gates but fails the first full-policy export
in each original recipe. The [opt-in closed-bridge replay](#opt-in-closed-bridge-verifiers)
qualifies those same checks with a narrowly staged bridge.

## What stayed fixed

In each recipe, only the single `oracle=…/bin/cue` assignment changes. It
covers all live Go CUE commands, including import, isolated provider gates,
full exports and any negative controls reached. The construction denylists
still use the **reviewed** Go output, derivation, source and source derivation;
they still inspect the existing native closure receipts. Runtime also retains
its schema exclusion. Neither lane changes those lists or certifies a new
closure. The two-file native source and eleven-file exporter checks are intact.

The reviewed `jsonExports` bundle stays an independent comparison/codegen
input; it does not replace any live Go export or provider. The native DATA,
spec exporter, executor codegen, standalone driver, jq, rustfmt, sources and
Rust comparison inputs all come from the same realized paths in both lanes.
No gate is bypassed and no retry, fixture edit, or workaround is added.

| Input (relative to `/nix/store`) | Path |
| --- | --- |
| Reviewed live Go CUE | `nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue` |
| [Fixed candidate](upstream-v0.18-candidate-cli.md) | `23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue` |
| Reviewed `jsonExports` | `h42ijq275fl447i8h7aml2fpz3rhcnw6-cuestacean-bootstrap-json` |
| Binary Tables DATA | `2d69bviy82nnb6ncv1h3hg6f4fl8lih9-cuestacean-native-instruction-binary-tables/instruction-binary-tables.json` |
| Binary Runtime DATA | `wgm7i9lr7d9bncagpzi2l9967kjckrcy-cuestacean-native-instruction-binary-runtime/binary-runtime.json` |

Both binaries report `go1.26.10`. The reviewed binary reports executable
`(devel)` and language `v0.16.1`; its SHA-256 is
`e67cd476bb3e54cab81b60a3a041fdc969377d659001984368bfe28a77ec294a`.
The candidate reports executable and language `v0.18.0`; its SHA-256 is
`9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb`.
The candidate derivation `7kcdn1rza8zrapmbq6n07yijcg37fja1-cue-v018-candidate-0.18.0.drv`
fixes upstream revision `81b90d2963ed1d60b99306e45507fe6d73f37bb5`.

## Candidate: first unhandled failure in each recipe

Both traces reach `probe/full-export-started` exactly once. It follows the
standalone Core shape export, Right/R/Group, Binary Tables, Binary Runtime,
and Module Text/First/Step/Module gates. Each gate uses the providers from
that lane's first policy route, with no help from the policy context. The
marker shows gate completion, not a successful full export.

| Required check | Evidence before the failure | First failing export |
| --- | --- | --- |
| Binary Tables | The native `tables.json` matches the realized 1,429-byte DATA and the independent 11-row expectation. The live Go import `placed.cue` is 1,225 bytes and byte-identical across lanes. | `consume_right > right-backfill-positive.json`, i.e. `policy placed.cue right-backfill.cue` with selected Binary Tables and raw Right/R/Group/Runtime. This is the **positive Right backfill control**, not natural `lowering.cue` or an expected rejection. The file is empty. |
| Binary Runtime | Native Right/R/Group/Binary/Runtime materialization completed in both orders and repeats. The 1,652-byte native Runtime matches the independent tree after sorting; both orderings of the 2,286-byte standalone Go export against `canonical/runtime-adapter.cue` are byte-identical across pins and match that tree after sorting. The placed Binary import `canonical/binary.cue` also matches across pins. | First canonical `policy forward \| json > "$variant/raw-$order.json"`: natural `lowering.cue` with raw canonical Right/R/Group/Runtime owners and **placed Binary Tables**. The file `canonical/raw-forward.json` is empty. This is before the selected Runtime route, the package/bundle comparisons, mutations and rejection controls. |

In both cases the first diagnostic is exactly
`#InstructionLowering.aliases.length: field not allowed:`, with locations
`schema.cue:111:12` and `lowering-fragments.cue:60:27`. This is the same
[full-policy alias embedding boundary](upstream-v0.18-instruction-closedness.md)
as in #549, not a missing provider or a standalone Runtime adapter failure.
Both candidate recipes exit 1 with zero recipe stdout and empty `out/`.
Tables never reaches the later provider negatives, selected-vs-raw policy
comparisons or Rust checks. Runtime stops before the reverse canonical
full-policy export as well.

## Reviewed: complete replays

Both reviewed recipes exit 0 with zero stderr. Tables completes the provider
fail-stop/recovery checks, canonical and override comparisons in both orders,
the 35-slot completeness and type checks, the explicit backfill counterfactual,
the schema-versus-typed rejections, and the key/method/affix Rust predictions
and committed goldens. Runtime completes the canonical and six mutated
raw/selected policy comparisons in both orders, independent unformatted Rust
predictions, bundle comparison, missing Runtime fail-stop and recovery, and
the separate schema and typed negatives (including the long R selector).
Tables' output tree matches its realized reviewed output byte-for-byte.
Runtime's output tree matches except for six Go `.err` files, where only
relative store path prefixes and source location ordering differ.

## Opt-in closed-bridge verifiers

`cue-v018-candidate-instruction-binary-tables` and
`cue-v018-candidate-instruction-binary-runtime` use the same
[closed bridge as Unary](upstream-v0.18-instruction-verifier-survey.md#opt-in-unary-verifier).
Only full instruction policy exports substitute that operand. The isolated
provider gates, fail-stop markers, argument order and native inputs do not
change. The Tables reverse export and explicit bypass retain their original
operand tuples. Runtime retains separate live-source and placed-DATA routes
for the canonical and six mutated variants, in both orders.

Both keep byte-for-byte Rust comparisons and the original provider, schema
and typed rejection controls. The candidate denylists additionally exclude
both Go builds and their source inputs from the native construction closures.
The strict offline Linux plan required only the two opt-in checks. All 33
Binary Tables outputs match the reviewed bytes. The staged Runtime bridge is
verifier setup, not part of its retained evidence inventory. Raw Runtime
evidence is not claimed byte-identical: 24 placed CUE
imports have different formatting but equal independently re-exported values,
two JSON exports agree after disregarding object member order, and two Go
stderr files differ in source locations with the same diagnostic headings.
The other 342 of 370 files match byte-for-byte, including Rust and closure
receipts. These opt-in results do not alter the production pin or baseline.

## Replay receipts

All paths in the next table are relative to `/nix/store`.

| Check | Required derivation prefix | Realized reviewed output prefix |
| --- | --- | --- |
| Binary Tables | `9xmg1` | `2hs532krhy60` |
| Binary Runtime | `84ns6c035c36` | `zj599yvn6zws` |

The replay below prints the full derivation paths; query an output with
`nix-store --query --outputs "$drv"`.

| Check | Reviewed recipe SHA-256 | Candidate recipe SHA-256 |
| --- | --- | --- |
| Binary Tables | `ac5d719eecb94c9abe49cd9be0710cca124789c8732013617e3972f173d34583` | `6ca537af28c8363c10d6694c532c8f5f3d415df1210d770da1320e4ca0e88926` |
| Binary Runtime | `61bb181e55580c4fd00dde4ca0d364fed88f583ad17183dd68e8a64f0b393c10` | `a76a5ad83f7dd9cf246e16bfe527b3a58834ca4455e179a4cbe9e83e9d60a021` |

| Check | Reviewed recipe stdout (bytes) | Candidate stderr (bytes) | Candidate stderr SHA-256 |
| --- | ---: | ---: | --- |
| Binary Tables | 2,684 | 76,812 | `f28936a9733ac1032009b8975140024859270871dee614ef73981e3d9225ea47` |
| Binary Runtime | 46 | 88,594 | `cd62b2d578e1a41dc69d7ea0e941571ff1515b42f75083ebc48d873f56feda3e` |

Reviewed stdout is expected output from negative-control diagnostic checks.
Raw stderr hashes are host receipts, not golden assertions: Go CUE's relative
source prefixes can depend on scratch depth and location order can vary.

## Reproduction with realized inputs

Use the [#549 replay procedure](upstream-v0.18-instruction-verifier-survey.md#reproduction-with-realized-inputs)
with these two changes: replace its `flake=` line with the following exact
local revision selection, and set the check loop to
`for name in native-instruction-binary-{tables,runtime}; do`. Run from a `jj`
workspace backed by the local repository containing this `main` revision.

```bash
base=3d787e83848894549b06d99b45b145468dcac962
gitroot=$(jj git root)
flake="git+file://${gitroot%/.git}?rev=$base&dir=infra/tooling"
```

The survey used Nix 2.34.9 on `x86_64-linux` (kernel 6.18.60). Evaluation is
local and offline, with lock writes, substituters, and import-from-derivation
disabled. Check the derivation and store paths already exist; do not realize
missing inputs for this replay. The version probes and original pinned Bash
builder run with `unshare -Urn`, no inherited environment, private
mode-0700 scratch space, and a per-lane HOME, TMPDIR, and cache. The recipe
starts with `PATH=/nonexistent`, then uses the rendered stdenv's store-only
`PATH` for shell utilities. Each recipe's own `env -i` tool wrappers still
use absolute paths and unusable `PATH`. The replay uses `NIX_REMOTE=dummy://`,
a private `out`, and a separate xtrace FD to keep the trace out of diagnostics.
This is host evidence, not a Nix sandbox run, preflight or a pin change.
