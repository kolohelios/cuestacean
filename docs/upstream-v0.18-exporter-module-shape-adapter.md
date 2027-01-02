# #401: Opt-in Module shape and hybrid checks

`cue-v018-candidate-exporter-module-shape-adapter` extends the
[forward backfill layer](upstream-v0.18-exporter-forward-backfill-adapter.md)
for [one reviewed Module test](https://github.com/kolohelios/cuestacean/issues/401#issuecomment-8296574016):
`exhaustive_shape_provider_phases_quad_gate_fail_stop_and_direct_hybrid_negative_control`.

| Full calls | Retained evidence |
| --- | --- |
| One [unknown opcode](upstream-v0.18-module-shape.md) | All ten gates pass. The subsequent export must exit 1 without JSON, with `#InstructionLowering.module.0: 2 errors in empty disjunction:` and the exact `module.0.op` conflict between `"text"` and `"unknownModuleOpcode"`. |
| One [forward backfill](upstream-v0.18-module-backfill.md) | The ordinary Module gate still refuses the missing `module.0.op`. The explicit bypass skips only the four Module gates, keeps the other six, and requires the complete canonical policy including the backfilled `"text"`. Reverse and restored comparisons remain replay-only. |
| Two [fresh cohort routes](upstream-v0.18-module-hybrid.md) | Forward live and reverse fresh-placed preserve the changed whole Module, the unchanged siblings, original file order, and coherent producer chain. |
| Five forward shell preparations | Use the canonical placed cohort, freshly imported for each omission and recovery. The twelve raw omission calls still exit 1/17/17 for each provider, with its exact diagnostic, no stdout, and no full marker. |

The [adapter](../infra/tooling/instruction-module-shape-cargo-adapter.py)
locks five exact role/operand tuples for those nine calls and changes only
the full bridge. The package-first Binary API export and its Go import
stay live. Fixture hashes check the bytes from the original producers;
they are not evaluation inputs. The malformed First cohort still refuses
at First before full export. The isolated stale-Module hybrid comparison
remains a negative control, not a full export.

With all four inputs restored, the **original raw shell** still executes
its four gates and reaches the full marker. The fixed candidate must then
exit 1 with `#InstructionLowering.aliases.length: field not allowed:` and
no JSON. This is not counted as recovery. A **separate shell** runs the
same gates and marker with only the last bridge operand replaced. It must
emit the complete canonical policy, byte-identical to the checked direct
preparation. There is no fallback to the reviewed tool or to captured output.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false \
  ./infra/tooling#cue-v018-candidate-exporter-module-shape-adapter
```

The build-only patch applies after the Module cohort patch. Debug and
release census reconciliation allows exactly one failed key to clear and
no other outcome or assertion-site change. The required exporter source
and Go CUE v0.16.1 pin, conformance baseline, and private trace stay unchanged.
The entire candidate suite is not qualified.
