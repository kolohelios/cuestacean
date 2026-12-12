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
match those same whole values.

## Renamed and omitted owners

The replay adds the original `#OtherBody` and local binder renames. The
renamed Body's actual Rust API and both CLI orders match the independent
Body tree. Its named projection keeps the renamed definition and bindings;
its full policy matches the independent canonical digest on both pins. The
raw candidate still refuses.

With the canonical selector kept separate, each whole-owner omission
refuses with exit 1 and empty stdout on both named-stage lanes. The first
heading is incomplete at `cases.action` without Body, `cases.add` without
Add, and `aliases.parseGroup` without Tables. The raw candidate retains the
Body incompleteness and refuses earlier at alias closedness without Add or
Tables. The ten Tables-only controls omit Tables entirely or supply one of
the nine independently authored partial JSON values. They keep Body and Add
live. The named stage rejects at the exact missing slot (or `aliases.parseGroup`
for no Tables); raw candidate calls refuse at alias closedness.

These finite comparisons do not approve a new adapter or change a Cargo
assertion. The [47 wholly materialized omissions](upstream-v0.18-pratt-slots.md)
still take their unstaged route.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-pratt-context-operands
```

The isolated host report records 184 Go calls, four native CLI calls and two
Rust API calls. The original 75 observations are unchanged. SHA-256:
`420de29ce9ad865d0092276feca0d020252f3503d44a5fe0603d107bfc62f763`.
The required Go CUE v0.16.1 pin stays in place.
