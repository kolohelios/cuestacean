# #401: Opt-in Module cohort and source-effect exports

`cue-v018-candidate-exporter-module-cohort-adapter` extends the
[native Runtime layer](upstream-v0.18-exporter-native-runtime-adapter.md)
with [63 approved positive exports](https://github.com/kolohelios/cuestacean/issues/401#issuecomment-7681449037):

- Four natural exports from the [complete cohort](upstream-v0.18-module-cohort.md)
  test, with live and placed providers in both orders. Standalone repeats,
  renames, and original-bridge reconstruction stay unchanged.
- 59 exports from the [source-effect](upstream-v0.18-module-effects.md) test:
  the forward baseline, unchanged and eight mutated cohorts, all four cursor
  states, left-twice, reverse cursors, and canonical recovery. A live cursor
  context is not interchangeable with a placed cohort under the natural selector.

All ten original gates and the fresh package-first native Binary import
remain in their original order. Placed cohorts use the actual whole native
Text, First, Step, and Module API bytes, with no gate output reused.

The [adapter](../infra/tooling/instruction-module-cohort-cargo-adapter.py)
checks the fixed executable, call role, file order, and whole input tuple.
Each [fixture lock](../infra/tooling/exporter-v018-module-cohort-fixtures.tsv)
is the SHA-256 of the compact, sorted JSON map from filenames to SHA-256 of
raw input bytes; order is validated separately. The locks describe inputs,
not captured answers. The adapter substitutes only the bridge and invokes
Go once. It checks the independently predicted whole Module, the scoped
sum field, and the canonical digest of every unaffected sibling. It returns
actual successful child stdout; a setup or contract mismatch exits 125
without JSON.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false \
  ./infra/tooling#cue-v018-candidate-exporter-module-cohort-adapter
```

The reconciler requires only the two approved test keys to clear in both
complete profiles. Module shape/hybrid, omissions, cursor `eval`, bypasses,
and historical paths are not adapted. The required v0.16.1 pin, exporter
suite, official conformance baseline, and private trace remain unchanged.
