# #401: Instruction failures in the candidate exporter suite

The x86-64 Linux exporter survey at `0fcace0c58cef1704e3483f927a1bb0370f81879`
replayed `checks.x86_64-linux.native-spec-tests` with the
[fixed Go CUE v0.18.0 candidate](upstream-v0.18-candidate-cli.md) in place of
reviewed v0.16.1. The diagnostic check runs Cargo `--offline --all-targets
--no-fail-fast` in debug and release, records both exits, and still fails on
any failed profile. It does not stage an instruction bridge. The Rust tests,
bootstrap inputs and tooling definitions inspected here are unchanged through
`4d37daf71063ea40a41cc2e529350aa4a96a73ec`.

Both candidate Cargo profiles exit 101. In the **13 exporter `instruction_*`
targets**, the same 32 named tests fail at the same stages in each profile;
25 pass in each. The original reviewed log reaches debug exit 0 with all 57
instruction tests passing. That log is partial in release; it is not a
completed reviewed release result. Other targets are outside this inventory.

## Failure stages

31 tests print the leading Go diagnostic `#InstructionLowering.aliases.length:
field not allowed:`, at `schema.cue:111:12` and `bridge.cue:60:27` on the
current bridge or earlier lines on the reconstructed legacy bridges. This is
not a Rust JSON parse or value/byte comparison failure: the Rust assertions
fail on the Go command status **before** those comparisons. The
[isolated diagnosis](upstream-v0.18-instruction-closedness.md#why-these-failures-are-separate)
identifies the closed Binary Tables alias embedding beside the Unary labels
and separately traces the live Group cases embedding. Some full exports also
print case/disjunction diagnostics. The alias headline alone does not settle
whether a particular case, negative diagnostic or historical selection would
agree once full evaluation can proceed.

| Stage | Tests per profile | What the failing assertion establishes |
| --- | ---: | --- |
| **Export** | 21 | An ordinary full current-bridge export expected to succeed fails. Rows identify the raw owners, native/default-free imports or selected inputs on the actual first route. |
| **Bypass** | 5 | A full current-bridge export expected to demonstrate a real schema backfill fails in an explicit counterfactual. Only the identified provider gates are bypassed; this is not evidence that the normal fail-stop path let missing DATA through. |
| **Eval** | 1 | The full current-bridge `cue eval` meant to inspect omitted cursor DATA fails. This is neither the isolated cursor completeness gate nor the later incomplete-value export check. |
| **Legacy** | 3 | The first reconstructed historical full export fails; it supplies the baseline for later comparisons. This is a different operand tuple from the current route and fails before the per-site and selected-DATA checks. |
| **Go accept** | 2 | The Go acceptance side of a Go/schema-versus-typed-compiler control fails: Binary Tables reports the alias error on the first typed control; Core only asserts status, so its exact Go stderr and whether `full` returned from a gate or the final export are not recorded. Neither invokes the typed compiler at that assertion. |

Stage labels track the **first failing assertion**, not all coverage suggested
by a test name. For the 31 diagnostic-bearing failures, the Rust call paths
and file references locate the refusal after the enabled isolated gates, in
full policy evaluation. The separate gates have no full selector and cannot
validate composition with that context. Their successful stdout is not a
substitute for reloading unresolved owners. Where a negative assertion checks
only failure/empty output, reaching the next assertion is not proof of the
intended semantic reason for rejection.

## Per-test inventory

Numbers in the last column are the debug/release `---- … stdout ----` line
numbers in the survey's `new.build.log`. `L` numbers are in the linked Rust
target at the audited revision and identify the call that supplies the
failing assertion. The natural selector is `lowering.cue`; it does not make
a raw Go export the canonical native publication route. A placed default-free
artifact (for example, Binary Tables) is distinct from freezing a preference
(for example, Right, or a Module cursor).

### Binary Runtime

[`instruction_binary_runtime.rs`](../bootstrap/spec-export/tests/instruction_binary_runtime.rs)
asserts Go success at `decoded:73`.

| Failing test | First failed stage and route | Log D/R |
| --- | --- | --- |
| `whole_handwritten_tree_orders_repeats_names_and_source_effects` | **Export**, L485: raw Runtime natural baseline with placed Binary Tables. The later standalone tree/repeat/name/effect assertions are not the failure. | 592 / 8239 |
| `labelled_unique_masks_full_old_policies_all_cursors_and_raw_selection_conflicts` | **Export**, L690: current `Mode::Accepted` at the first (zero) mask, with raw Runtime and normal Right priority. Stops before the matching `Mode::Legacy` call, other masks/cursors or selected Runtime conflict. The [historical Runtime replay](upstream-v0.18-runtime-legacy.md) covers both complete matrices. The [selection replay](upstream-v0.18-runtime-selection.md) covers the later live/selected distinction and retains the conflict leaf with staging, not the original diagnostic heading. | 392 / 8439 |
| `true_backfills_explicit_dependency_modes_and_actual_shell_fail_stop_recovery` | **Export**, L798: complete raw Runtime natural baseline, before the omissions, explicit backfills and shell modes. | 191 / 8038 |

[`instruction_binary_runtime_native.rs`](../bootstrap/spec-export/tests/instruction_binary_runtime_native.rs)
asserts Go success at `decoded:92`; the final Go export is at L280, after
explicit helper-gate success assertions.

| Failing test | First failed stage and route | Log D/R |
| --- | --- | --- |
| `all_six_source_effects_rebuild_native_chain_and_complete_raw_native_policies` | **Export**, L355: raw R/Group/Runtime/Right plus placed native Binary Tables for the baseline. The native dependency chain ran; the effect loop and selected Runtime policy comparison did not. | 811 / 8658 |
| `independent_preparation_ledger_source_provider_adapter_bounds_and_pipeline_isolation` | **Export**, L714: raw full Go policy after the native ledger, source bound and fresh recovery checks. The all-placed comparison at L715 was not reached. | 1012 / 8859 |

### Binary Tables and Core

[`instruction_binary_tables.rs`](../bootstrap/spec-export/tests/instruction_binary_tables.rs)
asserts Go success at `decoded:56`.

| Failing test | First failed stage and route | Log D/R |
| --- | --- | --- |
| `arbitrary_keys_methods_affixes_and_actual_source_swaps_predict_complete_data` | **Export**, L407: after standalone native/Go tree comparisons, first actual source key swap, placed native Binary Tables, natural policy. The arbitrary standalone table is not the failing input. | 1434 / 9481 |
| `raw_default_free_go_import_and_native_import_preserve_scoped_r_and_cursor_contexts` | **Export**, L449: natural full export with the placed native Binary Tables first; full export of placed Go Tables and the Right/cursor override comparisons are later. Both source artifacts here are default-free. | 1634 / 9281 |
| `bypass_counterfactual_backfills_select_op_but_real_consumer_stops_first` | **Bypass**, L563: missing Binary `select.op`; isolated gate refusal and zero full exports were checked first. The explicit counterfactual skips Binary and dependent Runtime checks, not Core/Right/R/Group/Module. The [backfill replay](upstream-v0.18-binary-backfill.md) checks both paths independently. | 1233 / 9080 |
| `go_schema_negatives_are_distinct_from_go_accepted_typed_boundary_controls` | **Go accept**, L640: first positive full export with `aliases.index = "noSuchCase"`, after the earlier schema-negative probes. The 129-byte selector control is later; the real typed compiler checks belong to Nix. The [typed phase replay](upstream-v0.18-binary-typed.md) checks those same Go inputs and passes only complete exports to the native compiler. | 1834 / 9681 |

[`instruction_core_cases.rs`](../bootstrap/spec-export/tests/instruction_core_cases.rs)
asserts Go success at `decoded:84` except for the status-only control.

| Failing test | First failed stage and route | Log D/R |
| --- | --- | --- |
| `whole_policy_raw_native_both_orders_and_unresolved_contexts` | **Export**, L576: first natural full policy with native Core `body.json`; its standalone shape gate precedes export but the shape is not composed into the policy. Raw Core and remaining contexts/orders are later. | 2057 / 9904 |
| `four_helper_source_effects_reach_complete_native_and_raw_policies` | **Export**, L459: first mutated native Core (`node` → `changed_node`) passed the independent DATA comparison, then failed the full policy export. No raw/native full-policy equality tested. | 3436 / 11283 |
| `real_backfill_and_fail_stop_shell_conditionals_without_shape_composition` | **Bypass**, L624: isolated Core omission (`cases.text.op`) failed as required; attempted full backfill with only the Core shape gate disabled. The shell checks follow the failed export. The [exact Core backfill replay](upstream-v0.18-core-backfill.md) separates the staged bypass from the unchanged fail-stop path. | 2747 / 10594 |
| `go_opcode_shape_rejections_are_separate_from_typed_selector_limit` | **Go accept**, L689–697: after the opcode/shape probes, `full` must succeed for the Core text selector of 129 bytes. The test discards the `Output` after checking status, so this is not a logged alias error or a typed rejection. The sibling Core failures supply context, not the missing stderr. The [separate opcode phase replay](upstream-v0.18-core-opcode-phases.md) locates the refusal after all gates. | 4125 / 11972 |

### Module, Controls and Text

[`instruction_module.rs`](../bootstrap/spec-export/tests/instruction_module.rs)
asserts Go exit 0 at `decoded:72`.

| Failing test | First failed stage and route | Log D/R |
| --- | --- | --- |
| `complete_independent_tree_payloads_chain_orders_repeats_names_and_original_bridge` | **Export**, L460: live Module cohort with natural selector after standalone native and Go tree checks in the first order. Fails before the placed cohort comparison and original-bridge inverse checks. | 4158 / 11997 |
| `whole_source_effects_rebuild_entire_cohort_raw_contexts_and_all_unaffected_siblings` | **Export**, L488: live unmodified Module cohort baseline before the mutation loop, not the later canonical DATA comparisons. | 4150 / 12005 |
| `exhaustive_shape_provider_phases_quad_gate_fail_stop_and_direct_hybrid_negative_control` | **Bypass**, L768: full-schema backfill with `module[0].op` absent. The isolated shape/provider checks have run; only the quad Module gate is bypassed here. The [Module backfill replay](upstream-v0.18-module-backfill.md) preserves native Binary setup and the ordinary Module refusal. The direct hybrid and shell recovery checks are later. | 4165 / 12012 |

[`instruction_module_controls.rs`](../bootstrap/spec-export/tests/instruction_module_controls.rs)
asserts Go success at `decoded:307` or directly at L505.

| Failing test | First failed stage and route | Log D/R |
| --- | --- | --- |
| `four_independent_raw_cursor_states_and_materialized_canonical_are_not_late_refinement_inputs` | **Export**, L435: live First/Step under the explicit `firstRule` / `nextRule` context. Native materialization of cursor DATA already ran; the comparison with selected DATA and its later reverse-context conflict did not. | 4391 / 12238 |
| `both_helpers_and_op_slots_are_required_and_schema_negatives_publish_no_json` | **Eval**, L504–505: first `(None, None)`, natural selector, whole-policy inspection must succeed with incomplete First/Step. The alias error is broken setup for this assertion, not proof of missing cursor slots. The corresponding export and wrong-type/extra/opcode cases are later. The [cursor phase replay](upstream-v0.18-cursor-phases.md) preserves the distinction between whole `eval` and the isolated export gate. | 4190 / 12037 |

[`instruction_module_text.rs`](../bootstrap/spec-export/tests/instruction_module_text.rs)
asserts success of **both** invocations at L422.

| Failing test | First failed stage and route | Log D/R |
| --- | --- | --- |
| `standard_go_import_keeps_actual_overrides_live_and_requires_both_text_slots` | **Export**, L420–422: raw Text and Go-imported native Text both run with the natural selector; both report the alias refusal. Byte equality, other contexts and incomplete/invalid Text controls are later. | 4607 / 12454 |

### Operand Cases and Right

[`instruction_operand_cases.rs`](../bootstrap/spec-export/tests/instruction_operand_cases.rs)
asserts Go success at `decoded:87`.

| Failing test | First failed stage and route | Log D/R |
| --- | --- | --- |
| `complete_handwritten_tree_raw_orders_repeats_names_and_source_effects` | **Export**, L571: live Group after its first source effect (L field `left` → `right`); standalone Group checks including the mutated tree reached success. The full unmodified comparison would be next. | 5296 / 13143 |
| `nine_sites_both_priorities_orders_complete_old_policies_and_selected_conflicts` | **Legacy**, L691: reconstructed bridge (alias at L37 in `bridge.cue`), raw Right/R and inline Group under the natural selector. No current-vs-legacy or selected Group conflict proved by the original run. The [inline Group replay](upstream-v0.18-group-legacy.md) checks the exact live masks and cursor contexts; the [selected-owner replay](upstream-v0.18-owner-selection.md) covers the later conflict. | 5020 / 12867 |
| `real_backfills_dependency_modes_actual_shell_fail_stop_and_recovery` | **Export**, L770: live Right/R/Group natural baseline before even the missing-sum probe, not an observed bypass or shell failure. | 5096 / 12943 |

[`instruction_operand_cases_native.rs`](../bootstrap/spec-export/tests/instruction_operand_cases_native.rs)
asserts Go success at `decoded:62`.

| Failing test | First failed stage and route | Log D/R |
| --- | --- | --- |
| `both_source_owners_reach_whole_native_and_same_source_full_go_policies` | **Export**, L347 → L266: raw R/Group natural full-policy baseline; standalone per-provider Go checks and Binary import passed. The native effect comparisons and placed Group policy follow. | 5514 / 13361 |

[`instruction_right_field.rs`](../bootstrap/spec-export/tests/instruction_right_field.rs)
asserts Go success at `decoded:53`.

| Failing test | First failed stage and route | Log D/R |
| --- | --- | --- |
| `raw_scoped_nine_sites_both_priorities_orders_masks_and_complete_original_policy` | **Legacy**, L565: first natural baseline with the original preference inline (alias at L35 in `bridge.cue`), no separate Right operand. All masks and alternate priority/contexts follow. The [historical Right Field replay](upstream-v0.18-right-field-legacy.md) checks both full tuples. | 5770 / 13617 |
| `isolated_missing_owner_field_fail_stop_despite_actual_all_left_backfill` | **Bypass**, L614: current bridge, no Right, all-left context and `BypassRightAndOperand` mode; no Right/R/Group/Runtime gate in this route. Stops before the legacy counterpart and the ordinary isolated omission/recovery assertions. The [Right Field replay](upstream-v0.18-right-field-backfill.md) covers the bounded current and historical comparison. | 5846 / 13693 |
| `raw_gate_discards_selection_selected_data_conflicts_and_go_typed_phase_inputs` | **Export**, L671: **selected native Right DATA** placed by Go, then natural selector; raw natural is the second operand of `assert_eq!` and is not reached. This is *not* the later selected-DATA left-twice conflict, nor any typed-phase test. The [Right Field selection replay](upstream-v0.18-right-field-selection.md) covers the later conflict, both source effects and the Go boundary inputs. | 6047 / 13894 |

[`instruction_right_operand.rs`](../bootstrap/spec-export/tests/instruction_right_operand.rs)
asserts Go success at `decoded:55`.

| Failing test | First failed stage and route | Log D/R |
| --- | --- | --- |
| `complete_independent_native_wrapper_two_stages_and_both_raw_source_effects` | **Export**, L566: raw Right/R natural route after matching native and standalone Go wrapper checks and Go placement setup. The placed R route and source variants are later. | 6542 / 14389 |
| `raw_nine_site_contexts_both_priorities_orders_old_policies_and_selected_conflicts` | **Legacy**, L592: first natural baseline with raw Right and inline R (alias at L36 in `bridge.cue`), not a selected R rejection. Current and historical per-site comparisons are later. The [historical mask replay](upstream-v0.18-r-legacy-masks.md) covers the exact mask family; the [selected-owner replay](upstream-v0.18-owner-selection.md) covers the later selected-R tail. | 6265 / 14112 |
| `isolated_four_leaf_omissions_types_real_backfill_and_consumer_fail_stop` | **Bypass**, L643: live Right retained and gated, R omitted, full all-left context, `MissingOperand` mode skips dependent R/Group/Runtime gates. Before the reciprocal missing-Right, isolated leaf omissions and fail-stop assertions. The [current-route replay](upstream-v0.18-r-backfill.md) checks both omissions without adapting the retained gates. | 6341 / 14188 |

### Complete Policy and Unary

[`instruction_policy.rs`](../bootstrap/spec-export/tests/instruction_policy.rs)
asserts Go exit 0 at `decoded:286`.

| Failing test | First failed stage and route | Log D/R |
| --- | --- | --- |
| `whole_independent_policy_native_stages_cli_orders_repeats_go_and_renames` | **Export**, L699: live natural Go policy (Binary Tables default-free Go placement) after independently expected native composition and standalone pair checks. Later live left-twice/reverse comparisons are not reached. | 5744 / 13591 |
| `every_original_owner_rebuilds_whole_affected_native_chain_with_independent_siblings` | **Export**, L857: first source effect, Core Null → Top, after the complete native policy matched the independent prediction. The failure is the full raw Go comparison, not the native composer or a canonical-publication check. | 5736 / 13583 |

[`instruction_unary_tables.rs`](../bootstrap/spec-export/tests/instruction_unary_tables.rs)
asserts Go success at `decoded:59`.

| Failing test | First failed stage and route | Log D/R |
| --- | --- | --- |
| `replacement_bridge_retains_live_go_policy_contexts_and_requires_all_eleven_slots` | **Export**, L420: raw Unary with the current replacement bridge and natural selector. Native Unary DATA was constructed; full export with that DATA, override comparisons and missing-slot eval/export pairs are later. | 6760 / 14607 |

## Independently qualified opt-in gates and remaining boundaries

These are **separate Nix verifiers**, not reruns of these Cargo targets. The
[flake registers them as opt-in candidate packages](../infra/tooling/flake.nix#L1344-L1354).
Their checked current-bridge projection is scoped to full policy evaluation;
the provider checks use original inputs and discard their selected outputs.
The [instruction-meet bundle](upstream-v0.18-candidate-build.md#opt-in-instruction-meet-follow-up)
is yet another check, not suite evidence. In production, the
[canonical native `lowering.json`](native-instruction-lowering-policy.md#current-publication-contract)
is composed from materialized parts; the exact canonical Go consumer remains
an independent verifier, not a policy producer.

| Targets/family | Prior evidence and scope |
| --- | --- |
| Unary and Core | [Sandbox gates](upstream-v0.18-instruction-verifier-survey.md#opt-in-unary-verifier) retain standalone gates and original Rust/schema/typed controls. [Core](upstream-v0.18-instruction-verifier-survey.md#opt-in-core-verifier) also stages the explicit backfill and both policy orders. Its Nix [typed selector control](../infra/tooling/nix/instruction-core-cases-controls.nix#L42-L59) requires a successful Go export, then exit 2, no Rust stdout and the `1..=128 bytes` diagnostic from the driver. That does not fill in stderr for the suite's status-only assertion. |
| Binary Tables and Runtime (including the native Runtime target) | [Sandbox gates](upstream-v0.18-instruction-binary-verifier-survey.md#opt-in-closed-bridge-verifiers) cover raw/placed comparisons, original bypass and provider/schema/typed controls, source effects and byte-for-byte Rust. The untouched Nix Tables first refusal was a **Right backfill positive**; the Runtime refusal was its first natural **raw** policy, not selected Runtime. Neither is a claim about all Cargo masks or guard permutations. |
| Module Text, Controls and full Module | [Text/Controls sandbox gates](upstream-v0.18-instruction-module-verifier-survey.md#opt-in-text-and-controls-gates) preserve full export/eval and byte-identical output trees. [Full Module](upstream-v0.18-instruction-module-verifier-survey.md#full-module-exact-argv-follow-up) initially failed a separate exact-argv assertion after canonical export with the staged bridge; its qualified gate independently spells the staged path only for full evaluation, retains all ten gate calls and the zero-argument boundary. None of the suite Module panics is that argv assertion. |
| Operand Cases (including the native target) | [Sandbox gate](upstream-v0.18-instruction-operand-verifier-survey.md) qualifies the verifier's accepted raw/placed routes, phase controls and Rust, not the Rust suite's historical baseline or all its selected-Group conflict assertions. |
| Right Field | [Sandbox gate](upstream-v0.18-instruction-right-conflict.md) uses a checked local two-element sum list **only** for the selected Right + original left-twice rejection after the provider gates. On the ordinary closed bridge the candidate rejects at `cases.sum.args`, not the leaf. The qualified route checks exit 1, empty stdout, the gate marker and the exact `cases.sum.args.1.value.value.field` conflict between `"right"` and `"left"`. This is distinct from the suite's selected **natural** positive and old-bridge baseline. |
| Right Operand | [Sandbox gate](upstream-v0.18-instruction-right-operand-legacy.md#opt-in-sandbox-verifier) separately verifies the reconstructed historical tuple on natural, left-twice and reverse selectors in both orders. The historical projection is **not admission-equivalent**: the old bridge accepts the tested extra case that the projection rejects. This bounded result does not qualify the suite's arbitrary per-site masks, priority changes, or the other historical inverses. |
| Complete Policy | [Sandbox gate](upstream-v0.18-instruction-policy-verifier-survey.md#opt-in-verifier) covers the canonical zero-argument Go verifier with exact argv, recovery/backfill, live context, source mutations and independent native/Rust/schema/typed checks. It does not replace the independent native construction or show that the unchanged Cargo whole-policy oracle passes. |

No failure in this inventory demonstrates a native regression. The assertions
that fail are all on Go status, and standalone native/Go controls and separate
native checks pass where noted. Conversely, passing those checks does not prove
native assertions that lie *after* a failed Go comparison. Keep the existing
isolated shape/provider guards, actual fail-stop and backfill witnesses,
selected conflict diagnostics, independent legacy/current operands, canonical
argv checks, and typed compiler comparisons distinct. Neither generic
closedness nor a setup failure can satisfy a targeted rejection assertion.
No test, gate, fixture, required recipe or pin is changed by this inventory.
