# #401: Pratt selector and context operands

The [positive Pratt replay](upstream-v0.18-pratt-consumers.md) compares a
projection that folds the effective selector into the staged file. The
opt-in `cue-v018-candidate-pratt-context-operands` tests keeping the actual
`selector.cue` and, when present, `context.cue` as separate operands. Only
the bridge and three owner operands are consolidated: the projection defines
`#PrattLowering` with the same meet it previously embedded at the root.
Neither the original selector nor the no-increment source is edited.

The [driver](../infra/tooling/replay-pratt-context-operands.py) tests the
original `tables.cue`, the `raw-tables.cue` name used by the Tables consumer,
and actual `native-tables.json` from the package-first Rust API. The native
CLI agrees with the API's 2,779 bytes in both orders. In each route, both
Go pins run the original, folded-selector, and separate-selector versions,
with and without the extra context and with both full argv orders. The
reversal of the stage does not claim to reverse the owners inside it.

The candidate's raw calls still refuse at `aliases: field not allowed:`.
Both staged forms on both pins match the independent whole-policy digests.
Without context, Add uses `concat`; with the separate no-increment context,
Add is exactly `{"op":"lower","field":"left"}`. The reviewed raw calls
match those same whole values. This establishes equivalence only for these
positive tuples; nothing here approves renamed or missing owners, a new
adapter, or a change to any Cargo test or required check.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-pratt-context-operands
```

The isolated host report records 72 Go calls, two native CLI calls and one
Rust API call. SHA-256:
`a9df80c0792725804a27777f4c1de4fe765f6d116b860a39d81dd859094384e9`.
The required Go CUE v0.16.1 pin stays in place.
