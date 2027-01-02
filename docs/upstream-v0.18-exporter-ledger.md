# #401: Exporter evidence ledger

**Keep v0.16.1 required.** This records follow-up evidence for the 41 failures
in the [raw exporter census](upstream-v0.18-exporter-suite-survey.md). It is
not a rerun, an adapter approval, or a decision to change a required
assertion. The [instruction inventory](upstream-v0.18-exporter-instruction-failures.md)
and [other failures](upstream-v0.18-exporter-other-failures.md) retain the exact
first failed assertions in both candidate profiles.

The ledger uses three evidence levels, not pass/fail outcomes:

- **Focused (36):** a separate replay reaches the originally blocked phase
  with the bounded operand route or recovers the intended phase after staging.
  Later assertions, native API paths, or diagnostic identity can still be open.
- **Related (0):** evidence exists for a related verifier, fixture or provider;
  it does not qualify the exact Cargo assertion sequence.
- **Drift (5):** the two Go pins disagree. Keep the authored native contract
  and review a separate candidate expectation for the upstream role. The four
  readiness rows are first stops; six further readiness inputs change behavior.

All 41 remain failures of the original candidate run. None is counted as a
passed Cargo test based on these standalone results.

## Exact test keys

The target links point to the Rust source. IDs are ledger references, not
execution order or severity.

### [container_readiness](../bootstrap/spec-export/tests/container_readiness.rs)

| ID / test | Level | Separate evidence | Retain or resolve |
| --- | --- | --- | --- |
| 01 `structural_closedness_is_not_definition_identity` | Drift | [Readiness](upstream-v0.18-exporter-semantic-drift.md): S01 incomplete → concrete. | Review a split Go expectation; retain native incompleteness. |
| 02 `productive_recursive_definitions_keep_inherited_closures` | Drift | [Readiness](upstream-v0.18-exporter-semantic-drift.md): R01 concrete → incomplete. | Review a split Go expectation; retain complete native output. |
| 03 `list_bounds_not_projected_json_determine_readiness` | Drift | [Readiness](upstream-v0.18-exporter-semantic-drift.md): L04 concrete → incomplete. | Review a split Go expectation; retain complete native output. |
| 04 `witnesses_preserve_positions_not_just_number_of_open_containers` | Drift | [Readiness](upstream-v0.18-exporter-semantic-drift.md): W04 incomplete → concrete. | Review a split Go expectation; retain native incompleteness. |

### [instruction_binary_runtime](../bootstrap/spec-export/tests/instruction_binary_runtime.rs)

| ID / test | Level | Separate evidence | Retain or resolve |
| --- | --- | --- | --- |
| 05 `true_backfills_explicit_dependency_modes_and_actual_shell_fail_stop_recovery` | Focused | [Runtime dependency modes](upstream-v0.18-runtime-backfill.md) cover the original bypasses, opcode and field controls, and the unadapted shell. | With the same staged bridge, only the candidate fills the missing Core opcode when its gate is bypassed. Both ordinary gates refuse; raw candidate full exports still refuse at alias closedness. |
| 06 `labelled_unique_masks_full_old_policies_all_cursors_and_raw_selection_conflicts` | Focused | [Historical matrices](upstream-v0.18-runtime-legacy.md) and [selected Runtime](upstream-v0.18-runtime-selection.md) cover the named positive and conflict paths. | Retain the gates, 16 unique masks with both answer labels, all cursor states and the conflict leaf; staged conflict heading differs. Separate [admission controls](upstream-v0.18-runtime-legacy-admission.md) preserve the raw extra-case disjunction witness at zero mask. |
| 07 `whole_handwritten_tree_orders_repeats_names_and_source_effects` | Focused | [Live Runtime](upstream-v0.18-runtime-live.md) checks the independent tree, exact rename, repeats, and all four source effects in both orders. | Keep the Go-produced Binary imports and live Runtime distinct from the native chain. Only the candidate full bridge is staged. |

### [instruction_binary_runtime_native](../bootstrap/spec-export/tests/instruction_binary_runtime_native.rs)

| ID / test | Level | Separate evidence | Retain or resolve |
| --- | --- | --- | --- |
| 08 `all_six_source_effects_rebuild_native_chain_and_complete_raw_native_policies` | Focused | [Native Runtime](upstream-v0.18-runtime-native.md) rebuilds all six source effects through the Rust API and paired CLI, then checks both full Go routes. | Import actual API bytes and retain the live versus fully placed tuples and raw alias refusal. The preparation ledger is separate. |
| 09 `independent_preparation_ledger_source_provider_adapter_bounds_and_pipeline_isolation` | Focused | [Runtime preparation](upstream-v0.18-runtime-preparation.md) checks the actual native API ledger, the CLI source bound, recovery, and the forward live/reverse placed policies. | 647 measures preparation, not successful full evaluation. Both raw candidate full exports still refuse. |

### [instruction_binary_tables](../bootstrap/spec-export/tests/instruction_binary_tables.rs)

| ID / test | Level | Separate evidence | Retain or resolve |
| --- | --- | --- | --- |
| 10 `bypass_counterfactual_backfills_select_op_but_real_consumer_stops_first` | Focused | [Binary backfill](upstream-v0.18-binary-backfill.md) separates the missing selector-op gate from the explicit full bypass. | Retain exact checked and bypass argv and refuse a gate failure as backfill evidence. |
| 11 `arbitrary_keys_methods_affixes_and_actual_source_swaps_predict_complete_data` | Focused | [Binary source effects](upstream-v0.18-binary-effects.md) checks the four original sources, the three full-policy mutations, and separate native API/CLI refusals. | Keep arbitrary keys standalone and retain the compact native import bytes. The raw candidate still refuses, and compiler controls are separate. |
| 12 `raw_default_free_go_import_and_native_import_preserve_scoped_r_and_cursor_contexts` | Focused | [Binary import comparison](upstream-v0.18-binary-import.md) checks the distinct actual Go and native imports in all five contexts and both orders. | Keep the distinct import bytes and live cursor owners; raw candidate full exports still refuse. |
| 13 `go_schema_negatives_are_distinct_from_go_accepted_typed_boundary_controls` | Focused | [Binary typed](upstream-v0.18-binary-typed.md) separates provider/schema failures from Go acceptance and compiler rejection. | The full schema heading is not a leaf witness; retain exact compiler exit/empty stdout and valid Rust control. |

### [instruction_core_cases](../bootstrap/spec-export/tests/instruction_core_cases.rs)

| ID / test | Level | Separate evidence | Retain or resolve |
| --- | --- | --- | --- |
| 14 `whole_policy_raw_native_both_orders_and_unresolved_contexts` | Focused | [Core body comparison](upstream-v0.18-core-import.md) checks all five original contexts in both orders with native `body.json` and live `body.cue`. | Both routes retain each pin's Go Binary import and the live Right and cursor owners. The raw candidate refusal stays separate. |
| 15 `real_backfill_and_fail_stop_shell_conditionals_without_shape_composition` | Focused | [Core backfill](upstream-v0.18-core-backfill.md) proves the bounded shape-only bypass and exact unadapted shell statuses. | Retain the repaired full-export marker and separate the unadapted candidate's later alias refusal. |
| 16 `four_helper_source_effects_reach_complete_native_and_raw_policies` | Focused | [Core helper effects](upstream-v0.18-core-effects.md) checks the four exact mutations through fresh native JSON and live source, including unaffected siblings. | Keep the boolean field unchanged by the `V` effect and retain each pin's actual Go Binary import. Only the candidate full bridge is staged. |
| 17 `go_opcode_shape_rejections_are_separate_from_typed_selector_limit` | Focused | [Core phases](upstream-v0.18-core-opcode-phases.md) qualify the Go acceptance/typed boundary and isolate the nested opcode leaf. | The staged full nested negative still stops at closedness; the separate schema witness is not full diagnostic parity. |

### [instruction_module](../bootstrap/spec-export/tests/instruction_module.rs)

| ID / test | Level | Separate evidence | Retain or resolve |
| --- | --- | --- | --- |
| 18 `whole_source_effects_rebuild_entire_cohort_raw_contexts_and_all_unaffected_siblings` | Focused | [Module source effects](upstream-v0.18-module-effects.md) checks fresh API cohorts, paired CLI exports, all mutations, four live cursor contexts, and recovery. | Import actual cohort and per-policy Binary API bytes; preserve exact contexts and keep compiled Rust verification separate. |
| 19 `complete_independent_tree_payloads_chain_orders_repeats_names_and_original_bridge` | Focused | [Module cohort replay](upstream-v0.18-module-cohort.md) checks the complete Rust API cohort, paired CLI, both full Go routes, and the original-array source reconstruction. | Import actual cohort and per-policy Binary API bytes; keep the historical reconstruction source-only. |
| 20 `exhaustive_shape_provider_phases_quad_gate_fail_stop_and_direct_hybrid_negative_control` | Focused | [Shape](upstream-v0.18-module-shape.md) and [hybrid](upstream-v0.18-module-hybrid.md) use actual API outputs and retain the original negatives and shell; [backfill](upstream-v0.18-module-backfill.md) covers the explicit bypass with actual Binary API imports. | The [opt-in Cargo layer](upstream-v0.18-exporter-module-shape-adapter.md) separates the type-only gate, opcode refusal, explicit bypass, unsupported hybrid, and raw shell from the distinct repaired shell success. The raw candidate alias refusal is not an opcode witness. |

### [instruction_module_controls](../bootstrap/spec-export/tests/instruction_module_controls.rs)

| ID / test | Level | Separate evidence | Retain or resolve |
| --- | --- | --- | --- |
| 21 `both_helpers_and_op_slots_are_required_and_schema_negatives_publish_no_json` | Focused | [Cursor phases](upstream-v0.18-cursor-phases.md) restores inspectable whole `eval`; [malformed imports](upstream-v0.18-cursor-negatives.md) check the later negatives and recovery. | The [opt-in Cargo layer](upstream-v0.18-exporter-qualification-adapter.md) preserves the early export gates and the enclosing `unknownStep` refusal, not a leaf witness. |
| 22 `four_independent_raw_cursor_states_and_materialized_canonical_are_not_late_refinement_inputs` | Focused | [Cursor selection](upstream-v0.18-cursor-selection.md) covers the API and CLI cursor producers, all four live/selected states, and both conflict phases. | The [opt-in Cargo layer](upstream-v0.18-exporter-cursor-selection-adapter.md) retains actual API bytes, export-only Module gates, and both conflict witnesses. This is not a compiler check. |

### [instruction_module_text](../bootstrap/spec-export/tests/instruction_module_text.rs)

| ID / test | Level | Separate evidence | Retain or resolve |
| --- | --- | --- | --- |
| 23 `standard_go_import_keeps_actual_overrides_live_and_requires_both_text_slots` | Focused | [Module Text Cargo replay](upstream-v0.18-module-text-cargo.md) imports real API bytes, checks paired CLI recovery, and compares live and placed policies and malformed providers. | Retain the Text export gate and separate whole `eval`. Across pins the accepted policy values, not raw stdout bytes, match. |

### [instruction_operand_cases](../bootstrap/spec-export/tests/instruction_operand_cases.rs)

| ID / test | Level | Separate evidence | Retain or resolve |
| --- | --- | --- | --- |
| 24 `nine_sites_both_priorities_orders_complete_old_policies_and_selected_conflicts` | Focused | [Inline Group](upstream-v0.18-group-legacy.md) and [owner selection](upstream-v0.18-owner-selection.md) cover live masks/cursors and selected Group. | Retain distinct gate/argv rules and the staged selected conflict leaf. The [admission controls](upstream-v0.18-group-legacy-admission.md) cover only the natural tuple and two added fields. |
| 25 `real_backfills_dependency_modes_actual_shell_fail_stop_and_recovery` | Focused | [Group backfill](upstream-v0.18-group-backfill.md) checks each explicit bypass, ordinary gate, opcode witness and shell mode. | Keep the raw candidate shell refusal after the recovery marker distinct from the separately staged direct control. |
| 26 `complete_handwritten_tree_raw_orders_repeats_names_and_source_effects` | Focused | [Live Group](upstream-v0.18-group-live.md) checks standalone repeats and renames, then both live source effects. | Keep the renamed standalone probe distinct from the full live tuple; compare the complete unaffected policy. |

### [instruction_operand_cases_native](../bootstrap/spec-export/tests/instruction_operand_cases_native.rs)

| ID / test | Level | Separate evidence | Retain or resolve |
| --- | --- | --- | --- |
| 27 `both_source_owners_reach_whole_native_and_same_source_full_go_policies` | Focused | [Native Group chain](upstream-v0.18-group-native-chain.md) checks both source effects through the Rust API, paired CLI, and same-source raw and placed policies. | Import the actual Group API bytes and retain the same live R in both Go routes. |

### [instruction_policy](../bootstrap/spec-export/tests/instruction_policy.rs)

| ID / test | Level | Separate evidence | Retain or resolve |
| --- | --- | --- | --- |
| 28 `every_original_owner_rebuilds_whole_affected_native_chain_with_independent_siblings` | Focused | [Complete Policy effects](upstream-v0.18-policy-effects.md) rebuild all fifteen variants and compare the independent whole policies in both orders. | Keep fresh native stage bytes and untouched siblings; the raw candidate full exports still refuse. |
| 29 `whole_independent_policy_native_stages_cli_orders_repeats_go_and_renames` | Focused | [Complete Policy cohort](upstream-v0.18-policy-cohort.md) checks the native chain, composition, renamed views, and all original live Go contexts. | Keep Go-produced Binary placement distinct from native DATA, and preserve the original alias refusal. |

### [instruction_right_field](../bootstrap/spec-export/tests/instruction_right_field.rs)

| ID / test | Level | Separate evidence | Retain or resolve |
| --- | --- | --- | --- |
| 30 `raw_scoped_nine_sites_both_priorities_orders_masks_and_complete_original_policy` | Focused | [Inline Right Field](upstream-v0.18-right-field-legacy.md) covers both exact bridge tuples across masks and cursor contexts. | Keep the separately live and inline priorities and the original per-tuple Binary import. Separate [admission controls](upstream-v0.18-right-field-legacy-admission.md) cover the natural selector and two added fields at both priorities. |
| 31 `isolated_missing_owner_field_fail_stop_despite_actual_all_left_backfill` | Focused | [Right Field backfill](upstream-v0.18-right-field-backfill.md) proves the all-left bypass for both inverses and ordinary fail-stop phases. | Keep isolated `eval` distinct from incomplete export and preserve retained inputs. |
| 32 `raw_gate_discards_selection_selected_data_conflicts_and_go_typed_phase_inputs` | Focused | [Right Field selection](upstream-v0.18-right-field-selection.md) checks API and CLI bytes, selected/live source effects, local-list conflict, and empty/129-byte Go phases. | Import the actual API bytes in the matching order; keep the existing typed compiler verifier independent. |

### [instruction_right_operand](../bootstrap/spec-export/tests/instruction_right_operand.rs)

| ID / test | Level | Separate evidence | Retain or resolve |
| --- | --- | --- | --- |
| 33 `raw_nine_site_contexts_both_priorities_orders_old_policies_and_selected_conflicts` | Focused | [Inline R](upstream-v0.18-r-legacy-masks.md) and [owner selection](upstream-v0.18-owner-selection.md) cover the live masks and selected conflict. | The [selected R API replay](upstream-v0.18-owner-selection.md#selected-r-api-replay) supplies the actual whole R API output to Go in both orders. Preserve the historical extra-case difference in the separate verifier. |
| 34 `isolated_four_leaf_omissions_types_real_backfill_and_consumer_fail_stop` | Focused | [R backfill](upstream-v0.18-r-backfill.md) covers both named bypasses; [R phases](upstream-v0.18-r-phases.md) covers the four omissions, malformed operands, long and empty fields, and original shell controls. | Keep the enclosing full-export error distinct from the isolated leaf diagnostic, and shell marker recovery distinct from raw candidate export success. |
| 35 `complete_independent_native_wrapper_two_stages_and_both_raw_source_effects` | Focused | [Native R source effects](upstream-v0.18-r-native.md) checks both API stages, paired CLI results, typed refusals, and raw and placed policies. | Import actual R API bytes, check all nine wrappers, and keep typed API errors distinct from CLI refusals. |

### [instruction_unary_tables](../bootstrap/spec-export/tests/instruction_unary_tables.rs)

| ID / test | Level | Separate evidence | Retain or resolve |
| --- | --- | --- | --- |
| 36 `replacement_bridge_retains_live_go_policy_contexts_and_requires_all_eleven_slots` | Focused | [Unary replacement](upstream-v0.18-unary-replacement.md) compares the original live and native tuples and checks all eleven omission paths in both orders. | Keep the eval/export gate distinction and separate raw alias refusals from the staged omission diagnostics. |

### [pratt_policy](../bootstrap/spec-export/tests/pratt_policy.rs)

| ID / test | Level | Separate evidence | Retain or resolve |
| --- | --- | --- | --- |
| 37 `profiles_work_guard_setup_errors_and_recovery_do_not_fallback` | Focused | [Pratt guards](upstream-v0.18-pratt-guards.md) checks the typed work and unsupported-source errors, the original Go call, and fresh native recovery. | Keep the raw candidate closedness refusal distinct from staged policy success and native API results. |
| 38 `complete_independent_trees_native_cli_oracle_and_closed_helpers` | Focused | [Pratt owners](upstream-v0.18-pratt-owners.md) checks the original library, repeated CLI and renamed-file Go calls; [Pratt consumers](upstream-v0.18-pratt-consumers.md) covers the full-policy routes. | Standalone owners need no staging; staged full-policy argv reversal is not internal provider reversal. |
| 39 `all_47_required_slots_are_incomplete_without_raw_provider_filling` | Focused | [Pratt slots](upstream-v0.18-pratt-slots.md) checks all 47 materialized paths, typed native `Unknown`, and whole Body recovery; [owner phases](upstream-v0.18-pratt-owner-phases.md) covers the whole-owner omissions. | Keep the typed API error distinct from the CLI refusal. Raw omissions of Add or Tables still refuse at closedness. |

### [pratt_tables](../bootstrap/spec-export/tests/pratt_tables.rs)

| ID / test | Level | Separate evidence | Retain or resolve |
| --- | --- | --- | --- |
| 40 `complete_go_policy_keeps_raw_defaults_and_requires_every_provider_slot` | Focused | [Pratt consumers](upstream-v0.18-pratt-consumers.md) covers the live positives; [Pratt slots](upstream-v0.18-pratt-slots.md) covers absent Tables, all nine omissions, and native API/CLI recovery. | Keep raw alias closedness distinct from missing-slot refusal in the staged live Body/Add projection. |

### [scalar_defaults](../bootstrap/spec-export/tests/scalar_defaults.rs)

| ID / test | Level | Separate evidence | Retain or resolve |
| --- | --- | --- | --- |
| 41 `adjacent_bottom_like_spelling_is_not_an_unmarked_top_alternative` | Drift | [Lexical sandbox replay](upstream-v0.18-exporter-semantic-drift.md) verifies adjacent `_\|` is admitted only by the candidate. | Review a split Go expectation, preserving native refusal and the spaced control. |

## Next exact routes

Every row now has a focused replay or a recorded direct difference. This
is evidence coverage, not a disposition of all later assertions. Review
the remaining diagnostic and admission gaps before expanding the masks. Keep native
producer bytes, live operands, and selected DATA distinct.

Before promotion, review all differing admissions and a concrete wiring
proposal. Then run the whole exporter suite in both profiles with that wiring
and independent reviewed controls. Do not skip, soften, or reclassify an
assertion because a standalone replay advances it. The [promotion review](upstream-v0.18-promotion-review.md)
keeps explicit isolation, conformance holds and private trace approval separate.
