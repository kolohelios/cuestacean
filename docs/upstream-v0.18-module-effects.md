# #401: Full Module source effects

`cue-v018-candidate-instruction-module-effects-replay` covers
[`whole_source_effects_rebuild_entire_cohort_raw_contexts_and_all_unaffected_siblings`](../bootstrap/spec-export/tests/instruction_module.rs),
exporter ledger row 18. The [complete cohort replay](upstream-v0.18-module-cohort.md)
covers the separate repeat, rename, and reconstruction assertions.

The replay builds fresh Text, First, Step, and Module DATA for the original
sources and each of eight mutations: header, footer, arrow spacing, comma
spacing, body order, First priority, Step priority, and both preferred
literals. The Rust `export` API checks each whole value against the
independent expectation, and the paired CLI matches those bytes in its
original file orders. The three helper API outputs are passed unchanged
to the Module companion.

Each Go pin runs the original four Module gates first, imports fresh
package-first Binary Tables API bytes, and runs the remaining six gates
before full export. The Binary CLI comparison does not supply import data.
The source effects keep the live and placed routes on the same mutation;
the placed route imports all four API artifacts from one cohort. Both
operand orders match independent whole-policy predictions: the expected
Module changes, while every non-Module field stays at the reviewed baseline.

All four original live cursor contexts also match their separately built
native cohorts under the natural selector. The exact left-twice fixture
changes only the sum RHS. The reverse fixture gives the two reversed cursors,
and a fresh canonical cohort restores the complete baseline. All 59 raw
candidate full exports still refuse at alias closedness; the staged
counterparts change only the full-export bridge and recover the reviewed
values. No gate is staged, skipped, or retried with a different pin.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-module-effects-replay
```

The [driver](../infra/tooling/replay-instruction-module-effects.py) records
820 reviewed and 879 candidate Go calls, 225 native CLI calls, and 174
native API calls. The 1,924 prior observations are unchanged. Report
SHA-256: `47cb3d8269ec05a6df3102f9291e6e327ab7e9c7dd88341b29d46a3eafe07e1c`.
The compiled-Rust comparisons remain the separate Nix verifier's job.
The production pin, required exporter suite, conformance baseline, and
private trace route remain unchanged.
