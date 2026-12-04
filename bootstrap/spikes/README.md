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

From the repo root, the required pinned sandbox check runs all 14 research
integration targets in both the default and `--no-default-features` profiles:

```sh
flake="path:$PWD?dir=infra/tooling"
system=$(nix config show system)
nix build --no-link "$flake#checks.$system.bootstrap-research"
```

For local Cargo iteration, use the full pinned developer shell, not `#ci`:

```sh
nix develop "path:$PWD?dir=infra/tooling" --command cargo test \
  --manifest-path bootstrap/executor/Cargo.toml \
  --test solver_spike --test context_preferences --test default_provenance \
  --test transparent_preferences --test default_readiness --test demand_policy \
  --test preference_projection --test batch_defaults --test flat_default_sources \
  --test recursive_default_scheduling --test default_equality_trace \
  --test native_coalescing_audit --test default_observer --test default_trace
```

Repeat with `--no-default-features` to exercise the other profile.

The four batch, flat, recursive, and equality targets share scratch allocation
and process isolation through [`research_oracle.rs`](../executor/tests/support/research_oracle.rs).
Each caller owns its trace assertions and expected values. The audited-promotion
primitive regression lives in `batch_defaults`.

## Nix ownership

`bootstrap-research` is part of the same required `nix flake check` as
`bootstrap-executor`. The research check uses the same Cargo manifest, lock and
fresh Rust regeneration as the executor; it does not install production binaries.
The [target list](../../infra/tooling/nix/executor-research-targets.nix) drives
both research test selection and production source exclusion. When adding a
research integration target, add it there as well as to this inventory.

The full developer shell and `bootstrap-research` provide
`CUESTACEAN_DEMAND_POLICIES`, `CUESTACEAN_DEFAULT_OBSERVER` and
`CUESTACEAN_DEFAULT_TRACE`. The first points to native research DATA; the
others are independently pinned Go oracles under [`bootstrap/oracles`](../oracles).
Missing providers are failures, not skips. The `native-demand-policies` and
`default-observer` checks still cover comparison and construction exclusion.
The production executor, public CLI and compiler seeds do not take the
research source or these three providers as inputs. This does not remove Go CUE
from production construction or other pinned checks; see the
[bootstrap checkpoint](../../docs/bootstrap-status.md).

For the [#425](https://github.com/kolohelios/cuestacean/issues/425) isolation
control, evaluate `packages.$system.default.drvPath`,
`packages.$system.cuestacean.drvPath` and
`checks.$system.bootstrap-research.drvPath` with `nix eval --offline --no-eval-cache`
on a tracked-only snapshot, then again after appending only a comment to
`bootstrap/executor/tests/solver_spike.rs`. Only the research check should change
among these roots. Restore the file and add only a comment to
`bootstrap/executor/src/runtime.rs`; all three roots should change. This tests
identity, not elapsed build time.

On x86_64-linux (Nix 2.34.9), tracked-only `path:` snapshots gave these
`.drv` hash prefixes. Each comment was tested independently:

| Snapshot | Executor | Public CLI | Research check |
| --- | --- | --- | --- |
| Parent `e9b6b764` | `qf9rbhlf` | `l0dg90yp` | Same as executor |
| Parent + `solver_spike.rs` comment | `fsviky7s` | `5bnp1y7w` | Same as executor |
| Isolated | `g8lc51f2` | `wc7hbjhn` | `rzaw0y2z` |
| Isolated + `solver_spike.rs` comment | `g8lc51f2` | `wc7hbjhn` | `czp23g59` |
| Isolated + `runtime.rs` comment | `r0m8cw9m` | `d8v5rzpi` | `w9kyrm3f` |

`nix build --offline --dry-run` listed two new build roots after the parent
research edit. Comparing the isolated plans, only the research root changed;
the unchanged executor and CLI were listed in both plans because the new
baseline outputs were not yet in the store. The recursive derivation graph
contained all three providers for the research root and none for the executor
or CLI roots. These are plan and dependency observations, not sandbox passes.

For a sandbox failure control, in a disposable snapshot append the test below to
`bootstrap/executor/tests/solver_spike.rs` and build only `bootstrap-research`
with `nix build -L --no-link` as above. The build must fail with the named test
failure and the intentional panic, not with a setup or compilation error.

```rust
#[test]
fn research_gate_negative_control() {
    panic!("intentional #425 research gate failure");
}
```
