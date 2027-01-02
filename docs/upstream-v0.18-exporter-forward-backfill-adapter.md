# #401: Opt-in forward Binary and Core backfill checks

`cue-v018-candidate-exporter-forward-backfill-adapter` adds
[two approved forward calls](https://github.com/kolohelios/cuestacean/issues/401#issuecomment-8295187707)
to the [Unary replacement layer](upstream-v0.18-exporter-unary-replacement-adapter.md).
Both are explicit counterfactuals from the original Rust tests:

- [Binary Tables](upstream-v0.18-binary-backfill.md) uses the actual Go import
  of the partial table with only `select.op` missing. The original bypass
  skips the Binary Tables gate and its dependent Runtime gate and retains
  the other eight. The independent full policy expects `select.op: "select"`.
- [Core Cases](upstream-v0.18-core-backfill.md) uses the authored partial
  `missing.json` without `cases.text.op`. It skips only the isolated Core
  shape gate, retains nine other gates and the actual Go Binary import,
  and expects `cases.text.op: "call"` in the independent full policy.

The [adapter](../infra/tooling/instruction-forward-backfill-cargo-adapter.py)
locks the fixed executable, role, forward operand order and bytes. It
substitutes only the full bridge and checks the filled slot and the entire
canonical policy. It returns actual successful Go stdout; wrong input,
phase, diagnostic or whole value cannot satisfy the counterfactual.

Ordinary paths still stop at the exact incomplete slot before full export.
The original raw Core shell body stays unadapted and must exit 1, 17, and 17
with no JSON and no full-export marker on the incomplete input. The reversed
Binary and repaired controls remain replay-only. The held Core opcode test
is not adapted; its unchanged assertion is at 780:5 in the build-only copy
instead of 759:5 in the prior layer.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false \
  ./infra/tooling#cue-v018-candidate-exporter-forward-backfill-adapter
```

The diagnostic census requires exactly the two approved test keys to clear.
This does not qualify the full candidate suite. The required v0.16.1 pin,
exporter suite, conformance baseline, and private trace stay unchanged.
