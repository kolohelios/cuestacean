# Bootstrap research inventory

These are test-only experiments and evidence, not production solver entry
points. Keep the differences between a falsified hypothesis, a bounded match,
and an admitted production feature explicit. [#392](https://github.com/kolohelios/cuestacean/issues/392)
tracks isolation and retirement; [#293](https://github.com/kolohelios/cuestacean/issues/293)
tracks unresolved nested scalar preference selection.

| Experiment and files | Disposition | Current callers and distinguishing evidence |
| --- | --- | --- |
| Graph solver: `solver.rs`, `solver/probes.cue`, `solver/abstract-operand.cue` | Retained architecture regression | `solver_spike` compares against pinned CUE, including stable diamond identity and incomplete abstract operands despite concrete domains. The [solver contract](../../docs/solver-spike.md) covers anchored vs. unresolved cycles; the scalar preference spikes do not. |
| Contextual wrapper: `context_preferences.rs` | Falsified as a selector; retained negative control | `context_preferences` compares the contextual model with pinned CUE and the provenance/demand models. Ordinary pruning in `((*1\|2)\|*3)&(1\|2)` does not justify reviving `*1` in either order; see the [contextual study](../../docs/contextual-preference-spike.md). |
| Provenance and transparent wrapper: `default_provenance.rs` | Falsified selection hypotheses; retained comparison and conservative demand controls | Imported by `default_provenance`, `default_readiness`, `transparent_preferences`, `context_preferences`, `demand_policy` and `preference_projection`. Retains [present-bottom and occurrence identity](../../docs/default-provenance-spike.md), [live-support falsification](../../docs/transparent-preference-fragment.md), and both-order deferral distinct from pinned asymmetry. Imports `demand_policy.rs`. |
| Demand dispatch: `demand_policy.rs`, `demand-policy.cue`, `demand-policy-defer.cue`, `demand-policy-schema.cue` | Retained policy boundary and defer control | `default_provenance.rs` uses the Rust VM. `demand_policy` compares both native DATA artifacts with fresh Go exports and checks independent decisions, unsafe-action rejection and absent-provider failure; see the [demand contract](../../docs/demand-policy.md). |
| Preference projection: `preference-projection.cue`, `preference-projection-defer.cue`, `preference-projection-schema.cue` | Retained projection and defer controls | `preference_projection`, `transparent_preferences` and `context_preferences` exercise the projection/provenance boundary. Deferring **after** flat observation is not dispatch deferral; a concrete ordinary candidate cannot stand in for an abstract preference. The [projection contract](../../docs/preference-projection-policy.md) keeps both DATA shapes and independent expectations. |
| Scalar batch transitions: `batch_defaults.rs` | Retained reference primitive | `batch_defaults`, `flat_default_sources`, `recursive_default_scheduling`, `default_equality_trace` and `native_coalescing_audit` import it. The [transition contract](../../docs/native-batch-defaults.md) separates predecessor original mode from current mode; the [coalescing audit](../../docs/native-coalescing-audit.md) pins first insertion and the work cost of recording comparisons. |
| Flat scalar batches: `flat_default_sources.rs` | Retained control and scheduling dependency | `flat_default_sources` checks two/three-batch construction and first origin vs. promoted current mode against the observer and trace. `recursive_default_scheduling` also imports it for [flat compatibility](../../docs/flat-default-sources.md). |
| Recursive scalar scheduling: `recursive_default_scheduling.rs` | Active #293 evidence; not a general selection law | `recursive_default_scheduling`, `default_equality_trace` and `native_coalescing_audit` use the model. Keep [singleton forwarding vs. an enclosing origin overwrite](../../docs/recursive-default-scheduling.md) and [source-reachable partial equality in the attempt-only batch](../../docs/default-equality-trace.md) distinct from native scalar transcript parity. |

No spike file is orphaned. The one duplicate found in this slice was the
scratch/process launcher inside `native_coalescing_audit`, not a model or a
witness. Before retiring a model, identify equivalent coverage for its unique
witnesses, callers and independent oracle assertions. Preserve the #293 corpus,
provider absence controls, exact CUE pin and CUE Authors/Apache-2.0 notices.

For #293, the required tests retain the nested `((*1|2)|*3)` failure under
`(*2|1)` in both orders and a separate flat control under `(*1|2)`.
The [#293 research receipt](https://github.com/kolohelios/cuestacean/issues/293#issuecomment-7152192403)
compares both histories under the same `(*2|1)` refinement: the nested history
is incomplete and the flat `(1|2|*3)` exports `2`, in both orders. Do not collapse
these to “export failed/passed,” infer a selection law from predecessor mode, or
count the older asymmetric cases as interoperability passes. Preserve the
all-live and forced-singleton controls; the ten-case holdout remains sealed for
an independently frozen candidate.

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

For harness-only work, start with the affected target in both profiles; use
`bootstrap-research` for the pinned all-target gate. The batch, flat, recursive,
equality and native coalescing audit targets share scratch allocation and
process isolation through [`research_oracle.rs`](../executor/tests/support/research_oracle.rs).
The helper requires an explicit absolute, readable, executable provider, clears
the child environment, and uses owned scratch `HOME` and an unusable `PATH`.
Each caller owns its assertions and expected values. In `native_coalescing_audit`
this includes running fresh v4 processes twice, byte repeatability, and scalar
projection checks; the full v4 comparison-kind goldens remain in
`default_equality_trace`. The audited-promotion primitive regression lives in
`batch_defaults`.

## Nix ownership

`bootstrap-research` is part of the same required `nix flake check` as
`bootstrap-executor`. The research check uses the same Cargo manifest, lock and
fresh Rust regeneration as the executor; it does not install production binaries.
The [target list](../../infra/tooling/nix/executor-research-targets.nix) drives
both research test selection and production source exclusion. When adding a
research integration target, add it there as well as to this inventory.

The full developer shell and `bootstrap-research` provide three mandatory
inputs. The standalone `default_observer` and `default_trace` integration targets
are required in both profiles, even though neither imports a spike model.

| Input | Producer and independent verification |
| --- | --- |
| `CUESTACEAN_DEMAND_POLICIES` | `demand-policies.nix` runs the native spec exporter twice on the four CUE schema/program pairs above. The `native-demand-policies` check compares all four outputs to separately exported pinned Go DATA and audits native construction exclusions. The exporter test source also stages the six CUE files (`spec-exporter.nix`). |
| `CUESTACEAN_DEFAULT_OBSERVER` | `default-oracles.nix` builds the [public observer](../../docs/default-observer.md) against uninstrumented pinned CUE. `default_observer` compares handwritten API expectations and separate CLI source observations. |
| `CUESTACEAN_DEFAULT_TRACE` | `default-oracles.nix` builds the [instrumented trace](../../docs/default-lifetime-trace.md) and checks that removing ten diagnostic hooks restores pinned source bytes. `default_trace` checks v1 batches and standalone setup; the other trace callers preserve v2/v3/v4 observations and exact wire controls. |

The Go CLI and the two [Go oracles](../oracles) use CUE v0.16.1 at
`6d609d768f1686f9a3a2a20197cacdbb70e5c79d`. Missing providers are setup failures,
not skips: keep the negative subprocess controls in `demand_policy`,
`default_observer` (including relation mode), and `default_trace`.
The `default-observer` check verifies both oracle outputs and excludes both
oracle derivations from the joined compiler seed. The
[executor source cut](../../infra/tooling/nix/executor-sources.nix) excludes
spikes, the 14 research integration files, shared research support and oracle
sources from the production executor and public CLI; the research check has
those test sources, with oracle binaries supplied as explicit outputs. This does
not remove Go CUE from production construction or other checks; see the
[bootstrap checkpoint](../../docs/bootstrap-status.md).

## Isolation and retirement checks

[#425](https://github.com/kolohelios/cuestacean/issues/425) was delivered by
[PR #486](https://github.com/kolohelios/cuestacean/pull/486). For its isolation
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

The #392 harness-only comparison against parent `d3ad37a0` uses the actual
`native_coalescing_audit.rs` edit rather than a comment. With the same offline
identity query on x86_64-linux, executor `nc8zb1l8` and public CLI `vmk9bhh3`
were unchanged; research moved from `2b2vkycj` to `c14i5zf7`. The dry-run
listed only the new research build; the recursive derivation query still put
all three providers in research and none in the two production roots. A pinned
sandbox build of `c14i5zf7` passed formatting, strict Clippy and all 14 targets
in both profiles. The log includes both native audit source projections, the
recursive counterexamples/asymmetries and the missing-provider controls in
both profiles. `native-demand-policies` and `default-observer` resolved to
existing check outputs; they were not rebuilt for this slice.

For #392 follow-ups, retire only identified duplicates or models whose unique
witnesses and independent checks survive in a smaller form. No additional
retirement is currently justified by the caller audit. Full pinned preflight
remains an integration gate. #293's selection law and frozen-candidate review
are separate work, not a reason to relocate or drop evidence here.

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
