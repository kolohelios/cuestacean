# Cumulative opt-in qualification; the required exporter suite stays raw.
{
  pkgs,
  priorProfile,
  candidateCue,
  bootstrapRoot,
  reviewedLane,
}:
let
  oracle = "${candidateCue}/bin/cue";
  python = "${pkgs.python3}/bin/python3";
  cursor = pkgs.writeShellScript "instruction-cursor-phases-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-cursor-phases-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} \
      ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} \
      ${../instruction-module-text-cargo-adapter.py} "$@"
  '';
  rightField = pkgs.writeShellScript "instruction-right-field-backfill-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-right-field-backfill-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} \
      ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} \
      ${../replay-instruction-right-field-backfill.py} "$@"
  '';
  originalRightField = bootstrapRoot + "/spec-export/tests/instruction_right_field.rs";
  rightSelection = pkgs.writeShellScript "instruction-right-field-selection-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-right-field-selection-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} ${originalRightField} \
      ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} \
      ${../replay-instruction-right-field-selection.py} "$@"
  '';
  rightMatrix = pkgs.writeShellScript "instruction-right-field-legacy-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-right-field-legacy-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} ${originalRightField} \
      ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} \
      ${../replay-instruction-right-field-backfill.py} ${../replay-instruction-right-field-legacy.py} "$@"
  '';
  operandPhases = pkgs.writeShellScript "instruction-right-operand-phases-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-right-operand-phases-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} \
      ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} "$@"
  '';
  originalOperand = bootstrapRoot + "/spec-export/tests/instruction_right_operand.rs";
  ownerMatrix =
    family: source:
    pkgs.writeShellScript "instruction-${family}-legacy-cargo-adapter" ''
      exec ${python} -I -B ${../instruction-owner-legacy-cargo-adapter.py} ${family} \
        ${oracle} ${../instruction-closedness-probe.py} ${source} \
        ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} \
        ${../replay-instruction-right-field-backfill.py} ${../replay-instruction-r-legacy-masks.py} \
        ${../instruction-right-field-legacy-cargo-adapter.py} ${../replay-instruction-group-legacy.py} "$@"
    '';
  operandMatrix = ownerMatrix "operand" originalOperand;
  originalGroup = bootstrapRoot + "/spec-export/tests/instruction_operand_cases.rs";
  groupMatrix = ownerMatrix "group" originalGroup;
  groupBackfill = pkgs.writeShellScript "instruction-group-backfill-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-group-backfill-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} \
      ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} "$@"
  '';
  originalRuntime = bootstrapRoot + "/spec-export/tests/instruction_binary_runtime.rs";
  runtimeBackfill = pkgs.writeShellScript "instruction-runtime-backfill-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-runtime-backfill-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} \
      ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} "$@"
  '';
  runtimeMatrix = pkgs.writeShellScript "instruction-runtime-legacy-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-runtime-legacy-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} ${originalRuntime} \
      ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} \
      ${../replay-instruction-runtime-legacy.py} "$@"
  '';
  coreOpcodes = pkgs.writeShellScript "instruction-core-opcode-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-core-opcode-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} \
      ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} \
      ${../replay-instruction-core-opcodes.py} "$@"
  '';
  expectedStatus = "test \"\${statuses[0]}\" -eq 101";
  passingStatus = "test \"\${statuses[0]}\" -eq 0";
  candidate = priorProfile.candidate.overrideAttrs (previous: {
    pname = "cuestacean-exporter-qualification-adapter-candidate";
    CUESTACEAN_CURSOR_PHASES_CARGO_ADAPTER = "${cursor}";
    CUESTACEAN_RIGHT_FIELD_BACKFILL_CARGO_ADAPTER = "${rightField}";
    CUESTACEAN_RIGHT_FIELD_SELECTION_CARGO_ADAPTER = "${rightSelection}";
    CUESTACEAN_RIGHT_FIELD_LEGACY_CARGO_ADAPTER = "${rightMatrix}";
    CUESTACEAN_RIGHT_OPERAND_PHASES_CARGO_ADAPTER = "${operandPhases}";
    CUESTACEAN_RIGHT_OPERAND_LEGACY_CARGO_ADAPTER = "${operandMatrix}";
    CUESTACEAN_GROUP_BACKFILL_CARGO_ADAPTER = "${groupBackfill}";
    CUESTACEAN_GROUP_LEGACY_CARGO_ADAPTER = "${groupMatrix}";
    CUESTACEAN_RUNTIME_BACKFILL_CARGO_ADAPTER = "${runtimeBackfill}";
    CUESTACEAN_RUNTIME_LEGACY_CARGO_ADAPTER = "${runtimeMatrix}";
    CUESTACEAN_CORE_OPCODE_CARGO_ADAPTER = "${coreOpcodes}";
    postPatch = previous.postPatch + ''
      sha256sum --check --strict <<'HASHES'
      b601fe075149b749e4fd5312bd25355e67df259e21b5c2e8e7b2c60e50ffec46  tests/instruction_module_controls.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-cursor-phases-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      32f05f2b6663f2d1a3eeea7a70e56f7b52cad8bfdc6170ec1835cb0844596035  tests/instruction_module_controls.rs
      5fc419c2a6d4bd646202c95151f1863f71b94d4887932fea90b1a935ce061808  tests/instruction_right_field.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-right-field-backfill-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      2d0f69b63d86f3912516ddff4bd92bd5621cbdbbeb5329d72d919d50ccbd9d10  tests/instruction_right_field.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-right-field-selection-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      9c3e7964623a8b0ac9b78c25a2e00568283d9cd3e0aae0814ebd3057253a8345  tests/instruction_right_field.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-right-field-legacy-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      318864fe6f6d9636b02c85a7400ac0f2dd0d582887ebd4c927c95e027bc1e751  tests/instruction_right_field.rs
      4e79579605ae84ca25034a67e72f7fa540cc893a7ac553d6547fed6bc6769cb3  tests/instruction_right_operand.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-right-operand-phases-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      1f30b54f10852ea4fd0f7532a94a094ef0e8bb27ffe0395f0ae8b2c0048f3f97  tests/instruction_right_operand.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-right-operand-legacy-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      e682a718fada8e4620549352f648f7be6e9e37b7348c65e172f04966f0c85fc7  tests/instruction_right_operand.rs
      7a3e06ad87c8dec51b594ba53a245266318012b555d0e47975b4471085a10f73  tests/instruction_operand_cases.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-group-backfill-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      95d957997c89d593b383698b854aae5735146f574c2bb8ae12e4eb75e5ba88d9  tests/instruction_operand_cases.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-group-legacy-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      d901f73c91d4ae439564974cbfb2d489e269e40a5572a73163e3bf6f55061e36  tests/instruction_operand_cases.rs
      5c8821780159b3bb529678bc677fcc509ed5a6b790fdbd78f09ac6d89033dc26  tests/instruction_binary_runtime.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-runtime-backfill-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      de6d12395b7ddb254e09a505886183488731a3b1840afe7a344382894c513135  tests/instruction_binary_runtime.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-runtime-legacy-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      ec15b9a547fe2c8a14a8d8d54a283c9a94a231d00000809ac868caeeaf8848d8  tests/instruction_binary_runtime.rs
      fa413c5b1d60dfcaae9b46ad3908a8c1eb8ccd670f3b87ca76d58736561088e5  tests/instruction_core_cases.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-core-opcode-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      c58bba77fa35d12efcf13f1b7c6e1b8032d5a88b3d541f28b6eacf0067feb1ce  tests/instruction_core_cases.rs
      HASHES
    '';
    checkPhase =
      # Turn the inherited diagnostic lane into a real pass requirement.
      assert builtins.length (pkgs.lib.splitString expectedStatus previous.checkPhase) == 2;
      ''
        ${python} -I -B ${../test-instruction-cursor-phases-adapter.py} .. ${cursor} \
          ${oracle} ${pkgs.cue}/bin/cue ${../instruction-cursor-phases-cargo-adapter.py} \
          ${../binary-typed-cargo-adapter.py}
        ${python} -I -B ${../test-instruction-right-field-backfill-adapter.py} \
          .. ${originalRightField} ${rightField} ${rightMatrix} ${oracle} ${pkgs.cue}/bin/cue \
          ${../instruction-right-field-backfill-cargo-adapter.py} ${../binary-typed-cargo-adapter.py} \
          ${../replay-instruction-right-field-backfill.py}
        ${python} -I -B ${../test-instruction-right-field-selection-adapter.py} \
          .. ${originalRightField} ${rightSelection} ${oracle} ${pkgs.cue}/bin/cue \
          ${../instruction-right-field-selection-cargo-adapter.py} ${../binary-typed-cargo-adapter.py} \
          ${../replay-instruction-right-field-selection.py}
        ${python} -I -B ${../test-instruction-right-operand-phases-adapter.py} \
          .. ${operandPhases} ${operandMatrix} ${oracle} ${pkgs.cue}/bin/cue \
          ${../instruction-right-operand-phases-cargo-adapter.py} ${../binary-typed-cargo-adapter.py} \
          ${../replay-instruction-r-backfill.py} ${../replay-instruction-r-phases.py}
        ${python} -I -B ${../test-instruction-group-backfill-adapter.py} \
          .. ${originalGroup} ${groupBackfill} ${groupMatrix} ${oracle} ${pkgs.cue}/bin/cue \
          ${../instruction-group-backfill-cargo-adapter.py} ${../binary-typed-cargo-adapter.py} \
          ${../replay-instruction-group-backfill.py} ${../replay-instruction-selected-owners.py}
        ${python} -I -B ${../test-instruction-runtime-backfill-adapter.py} \
          .. ${originalRuntime} ${runtimeBackfill} ${runtimeMatrix} ${oracle} ${pkgs.cue}/bin/cue \
          ${../instruction-runtime-backfill-cargo-adapter.py} ${../binary-typed-cargo-adapter.py} \
          ${../replay-instruction-runtime-legacy.py}
        ${python} -I -B ${../test-instruction-core-opcode-adapter.py} \
          .. ${coreOpcodes} ${oracle} ${pkgs.cue}/bin/cue \
          ${../instruction-core-opcode-cargo-adapter.py} ${../binary-typed-cargo-adapter.py} \
          ${../replay-instruction-core-opcodes.py}
      ''
      + pkgs.lib.replaceStrings [ expectedStatus ] [ passingStatus ] previous.checkPhase;
  });
in
pkgs.runCommand "cuestacean-exporter-qualification-adapter"
  {
    passthru = {
      inherit candidate;
      reviewed = reviewedLane;
    };
  }
  ''
    ${python} -I -B - ${../reconcile-exporter-census.py} \
      ${priorProfile}/census.json ${reviewedLane}/lane.json ${candidate}/lane.json "$out" <<'PY'
    import json
    import runpy
    import sys
    from pathlib import Path

    parser, baseline, reviewed, overlay, out = map(Path, sys.argv[1:])
    original = json.loads(baseline.read_bytes())
    control = json.loads(reviewed.read_bytes())
    updated = json.loads(overlay.read_bytes())
    if control != original["reviewed"]:
        raise SystemExit("reviewed exporter census changed")
    result = runpy.run_path(str(parser))["reconcile"](control, updated)
    if result["changedAssertions"] or control != updated:
        raise SystemExit("candidate exporter suite is not qualified")
    for lane in control.values():
        outcomes = [case for tests in lane["targets"].values() for case in tests.values()]
        if len(lane["targets"]) != 38 or sorted(outcomes) != ["ignored"] + ["ok"] * 192:
            raise SystemExit("unexpected full exporter inventory")
    cleared = {
        "tests/instruction_module_controls.rs": {
            "both_helpers_and_op_slots_are_required_and_schema_negatives_publish_no_json": "570:13",
        },
        "tests/instruction_right_field.rs": {
            "isolated_missing_owner_field_fail_stop_despite_actual_all_left_backfill": "53:5",
            "raw_gate_discards_selection_selected_data_conflicts_and_go_typed_phase_inputs": "53:5",
            "raw_scoped_nine_sites_both_priorities_orders_masks_and_complete_original_policy": "53:5",
        },
        "tests/instruction_right_operand.rs": {
            "isolated_four_leaf_omissions_types_real_backfill_and_consumer_fail_stop": "55:5",
            "raw_nine_site_contexts_both_priorities_orders_old_policies_and_selected_conflicts": "55:5",
        },
        "tests/instruction_operand_cases.rs": {
            "real_backfills_dependency_modes_actual_shell_fail_stop_and_recovery": "87:5",
            "nine_sites_both_priorities_orders_complete_old_policies_and_selected_conflicts": "87:5",
        },
        "tests/instruction_binary_runtime.rs": {
            "true_backfills_explicit_dependency_modes_and_actual_shell_fail_stop_recovery": "73:5",
            "labelled_unique_masks_full_old_policies_all_cursors_and_raw_selection_conflicts": "73:5",
        },
        "tests/instruction_core_cases.rs": {
            "go_opcode_shape_rejections_are_separate_from_typed_selector_limit": "780:5",
        },
    }
    for profile, expected in original["candidate"].items():
        for target, tests in cleared.items():
            for test, site in tests.items():
                if expected["targets"][target][test] != "FAILED" or expected["panicSites"][target][test] != f"{target}:{site}":
                    raise SystemExit(f"{profile}: prior census drift for {target}/{test}")
                expected["targets"][target][test] = "ok"
                del expected["panicSites"][target][test]
            if not expected["panicSites"][target]:
                del expected["panicSites"][target]
        expected["exit"] = 101 if expected["panicSites"] else 0
        if updated[profile] != expected:
            raise SystemExit(f"{profile}: unexpected inventory, outcome, or assertion site")
    out.mkdir()
    (out / "census.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("Both pins passed the full debug and release exporter suites with identical inventories")
    PY
  ''
