# #401: Full Module source effects

`cue-v018-candidate-instruction-module-effects-replay` covers
[`whole_source_effects_rebuild_entire_cohort_raw_contexts_and_all_unaffected_siblings`](../bootstrap/spec-export/tests/instruction_module.rs),
exporter ledger row 18. The [complete cohort replay](upstream-v0.18-module-cohort.md)
covers the separate repeat, rename, and reconstruction assertions.

The replay builds fresh Text, First, Step, and Module DATA for the original
sources and each of eight mutations: header, footer, arrow spacing, comma
spacing, body order, First priority, Step priority, and both preferred
literals. Native CLI calls exercise the two-source profiles in place of the
Rust library calls, not a new check of the library API. Each native output
matches its complete independent expectation. The three helper outputs
are passed unchanged to the Module companion.

Each Go pin runs the original four Module gates first, imports freshly
constructed native Binary Tables, and runs the remaining six gates before
full export. Live and placed routes use the same source mutation; the
placed route imports all four artifacts from the same native build. Both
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
820 reviewed, 879 candidate, and 225 native calls. Report SHA-256:
`7b3bfe44b9ecd29b8598ba8a4cf9e6d2a6d5969a0cfb3da60fa96bc93676acf5`.
The compiled-Rust comparisons remain the separate Nix verifier's job.
The production pin, required exporter suite, conformance baseline, and
private trace route remain unchanged.
