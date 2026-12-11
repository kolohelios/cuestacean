# #401: Historical inline Group admission controls

The opt-in `cue-v018-candidate-instruction-group-legacy-admission` isolates
admission from the [historical Group positive comparisons](upstream-v0.18-group-legacy.md).
It reconstructs the same hash-checked inline Group bridge from the original
Rust test's sources. Module, Runtime and Group are inline; Right and R remain
live. This is not the historical bridge that inlines R or Right.

Each pin prepares its own Binary Tables output and imports the decoded,
compact JSON as in the original replay. For each file order, eight gates
run before full composition: Right, R, Core, Binary Tables, and four Module
shape gates. Right and R use the current original bridge; Binary Tables
uses the historical original bridge. No projected bridge or extra-field
operand enters a gate. The full tuple uses the natural selector and the
original Right priority. The two diagnostic cases add one extra operand:
`aliases.unknown: "unaryRuntime"` or `cases.unknown: {op: "text", value: "unused"}`.
Reversal is applied to the entire file list.

| Full bridge | Natural | Extra alias | Extra case |
| --- | --- | --- | --- |
| Original, reviewed | Complete | Refused at `aliases.unknown` | Complete with extra case |
| Original, candidate | Alias-closedness refusal | Alias-closedness refusal | Alias-closedness refusal |
| Projected aliases, neither record closed, both pins | Complete | Complete with extra alias | Complete with extra case |
| Projected aliases, alias map closed, both pins | Complete | Refused at `aliases.unknown` | Complete with extra case |
| Projected aliases, case map closed, both pins | Complete | Complete with extra alias | Refused at `cases.unknown` |
| Projected aliases, both maps closed, both pins | Complete | Refused at `aliases.unknown` | Refused at `cases.unknown` |

Every refusal is exit 1 with empty stdout and the checked diagnostic
heading. Each success matches the independent whole natural policy after
removing only the extra field, which must have its exact expected value.
The fully closed projection is byte-identical to the one in the earlier
positive replay. The other projected forms vary only the two closure
boundaries on those same alias expressions.

Closing both maps narrows admission even on the reviewed pin. Closing only
the projected alias map matches the reviewed raw result for **these three
fixtures in both orders**. That is not approval to replace the historical
bridge, nor does it qualify the other selectors, masks, historical inverses,
or the full exporter suite. Neither variant is a retry or fallback.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-group-legacy-admission
```

The [driver](../infra/tooling/replay-instruction-group-legacy-admission.py)
records 60 full exports and 36 prerequisite calls. Report SHA-256:
`0b027a3b9c667c01fbee97939e0b2b5e4efc08d70d135a7582c53320da94c50e`.
The production pin, required exporter suite, conformance baseline, and
private trace remain unchanged.
