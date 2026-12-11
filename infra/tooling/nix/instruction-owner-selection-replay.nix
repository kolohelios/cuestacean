# Replay the selected Group and selected Right Operand Cargo comparisons.
{
  pkgs,
  candidateCue,
  nativeExporter,
  bootstrapRoot,
  selectedRApiOnly ? false,
}:
let
  api = import ./spec-export-api-probe.nix nativeExporter;
  inherit (pkgs.lib.fileset) toSource unions;
  sources = toSource {
    root = bootstrapRoot;
    fileset = unions (
      map (name: bootstrapRoot + "/${name}") [
        "spec-export/tests/instruction_operand_cases.rs"
        "spec-export/tests/instruction_right_operand.rs"
        "instruction-operand-cases.cue"
        "lowering-fragments.cue"
        "instruction-module.cue"
        "instruction-module-schema.cue"
        "instruction-binary-runtime.cue"
        "schema.cue"
        "instruction-right-field.cue"
        "instruction-right-field-export.cue"
        "instruction-right-operand.cue"
        "instruction-right-operand-export.cue"
        "instruction-core-cases.cue"
        "instruction-core-cases-schema.cue"
        "instruction-binary-tables.cue"
        "native-policy-package.cue"
        "instruction-unary-tables.cue"
        "instruction-module-text.cue"
        "instruction-module-first.cue"
        "instruction-module-step.cue"
        "lowering.cue"
        "tests/valid/lowering-left-twice.cue"
        "tests/valid/lowering-reverse.cue"
      ]
    );
  };
in
if selectedRApiOnly then
  pkgs.runCommand "cue-v018-candidate-instruction-selected-r-api" { } ''
    mkdir "$out"
    ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-selected-r-api.py} \
      ${sources} ${../replay-instruction-selected-owners.py} ${../replay-instruction-core-opcodes.py} \
      ${../replay-instruction-binary-backfill.py} ${../instruction-closedness-probe.py} \
      ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue ${nativeExporter}/bin/cuestacean-spec-export \
      ${api}/bin/spec-export-api-probe "$out/phases.json"
  ''
else
  pkgs.runCommand "cue-v018-candidate-instruction-owner-selection-replay" { } ''
    mkdir "$out"
    for role in group right-operand; do
      ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-selected-owners.py} "$role" \
        ${sources} ${../replay-instruction-core-opcodes.py} ${../replay-instruction-binary-backfill.py} \
        ${../instruction-closedness-probe.py} ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue \
        ${nativeExporter}/bin/cuestacean-spec-export "$out/$role.json"
    done
  ''
