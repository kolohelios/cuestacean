# Bootstrap research inventory

These are test-only experiments and evidence, not production solver entry
points. Keep the differences between a falsified hypothesis, a bounded match,
and an admitted production feature explicit. [#392](https://github.com/kolohelios/cuestacean/issues/392)
tracks isolation and retirement; [#293](https://github.com/kolohelios/cuestacean/issues/293)
tracks unresolved nested scalar preference selection.

| Experiment and files | Disposition | Consumers and retention reason |
| --- | --- | --- |
| Graph solver: `solver.rs`, `solver/probes.cue`, `solver/abstract-operand.cue` | Retained architecture experiment | `solver_spike` imports the Rust model and parses both CUE probes. Preserve identity, cycle and incomplete-operand observations; see the [solver contract](../../docs/solver-spike.md). |
| Contextual wrapper: `context_preferences.rs` | Retained counterexamples | `context_preferences` tests it alongside the provenance and demand controls. Preserve the [contextual study](../../docs/contextual-preference-spike.md), not a fallback for evaluation. |
| Provenance and transparent wrapper: `default_provenance.rs` | Retained counterexamples and comparison model | `default_provenance`, `default_readiness`, `transparent_preferences`, `context_preferences`, `demand_policy` and `preference_projection` import this model. Preserve [provenance](../../docs/default-provenance-spike.md) and [transparent-wrapper falsification](../../docs/transparent-preference-fragment.md). The model also imports `demand_policy.rs`. |
| Demand dispatch: `demand_policy.rs`, `demand-policy.cue`, `demand-policy-defer.cue`, `demand-policy-schema.cue` | Retained policy boundary and defer control | `demand_policy` checks the native artifacts and source expectations. Production of these research artifacts is tested separately against pinned Go CUE. See the [demand contract](../../docs/demand-policy.md). |
| Preference projection: `preference-projection.cue`, `preference-projection-defer.cue`, `preference-projection-schema.cue` | Retained projection and defer controls | `preference_projection`, `transparent_preferences` and `context_preferences` exercise the policy/provenance boundary. See the [projection contract](../../docs/preference-projection-policy.md). |
| Scalar batch transitions: `batch_defaults.rs` | Retained reference model and shared test dependency | Consumed by `batch_defaults`, `flat_default_sources`, `recursive_default_scheduling`, `default_equality_trace` and `native_coalescing_audit`. The [transition contract](../../docs/native-batch-defaults.md) uses the independent observer and trace. |
| Flat scalar batches: `flat_default_sources.rs` | Retained control and scheduling dependency | `flat_default_sources` checks original-mode history with the observer and trace; `recursive_default_scheduling` imports this model too. See the [flat-source contract](../../docs/flat-default-sources.md). |
| Recursive scalar scheduling: `recursive_default_scheduling.rs` | Active #293 evidence; not a general selection law | `recursive_default_scheduling`, `default_equality_trace` and `native_coalescing_audit` keep bounded matches and distinguishing failures. See [recursive scheduling](../../docs/recursive-default-scheduling.md) and the [equality trace](../../docs/default-equality-trace.md). |

No unconsumed scratch file is identified by this inventory. A model can be
superseded as a candidate production design and still be needed as an independent
negative or comparison. Before removing any file, identify equivalent coverage
for its unique witnesses, callers and oracle assertions. Do not remove the #293
corpus, provider absence controls, revision provenance or upstream notices.

## Reproduce

From the repo root, use the full pinned developer shell, not `#ci`:

```sh
nix develop ./infra/tooling --command cargo test \
  --manifest-path bootstrap/executor/Cargo.toml \
  --test solver_spike --test context_preferences --test default_provenance \
  --test transparent_preferences --test default_readiness --test demand_policy \
  --test preference_projection --test batch_defaults --test flat_default_sources \
  --test recursive_default_scheduling --test default_equality_trace \
  --test native_coalescing_audit
```

The four batch, flat, recursive, and equality targets share scratch allocation
and process isolation through [`research_oracle.rs`](../executor/tests/support/research_oracle.rs).
Each caller owns its trace assertions and expected values. The audited-promotion
primitive regression lives in `batch_defaults`.

The Nix executor check keeps the research tests in required validation. The
full developer shell and the executor checks provide `CUESTACEAN_DEMAND_POLICIES`,
`CUESTACEAN_DEFAULT_OBSERVER` and `CUESTACEAN_DEFAULT_TRACE`. The first points to
the native research DATA output; the others are independently pinned Go
oracles under [`bootstrap/oracles`](../oracles). The `native-demand-policies`
and `default-observer` checks cover oracle comparison and construction exclusion;
see the [checkpoint](../../docs/bootstrap-status.md) for the production build
boundary. Missing providers are failures, not skips.

If tests move to a separate crate or check, preserve the required sandbox gate
and verify production artifacts separately. See [#336](https://github.com/kolohelios/cuestacean/issues/336)
for source and rebuild fanout; this inventory makes no performance claim.
