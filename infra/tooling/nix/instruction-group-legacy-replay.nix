# Standalone replay of the old inline Group and current live-owner tuples.
{
  pkgs,
  candidateCue,
  bootstrapRoot,
  admissionOnly ? false,
}:
let
  inherit (pkgs.lib.fileset) toSource unions;
  sources = toSource {
    root = bootstrapRoot;
    fileset = unions (
      map (name: bootstrapRoot + "/${name}") [
        "spec-export/tests/instruction_operand_cases.rs"
        "instruction-operand-cases.cue"
        "lowering-fragments.cue"
        "instruction-module.cue"
        "instruction-module-schema.cue"
        "instruction-binary-runtime.cue"
        "schema.cue"
        "instruction-right-field.cue"
        "instruction-right-operand.cue"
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
if admissionOnly then
  pkgs.runCommand "cue-v018-candidate-instruction-group-legacy-admission" { } ''
    mkdir "$out"
    ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-group-legacy-admission.py} \
      ${sources} ${../replay-instruction-group-legacy.py} ${../replay-instruction-core-opcodes.py} \
      ${../replay-instruction-right-field-backfill.py} ${../replay-instruction-binary-backfill.py} \
      ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue "$out/phases.json"
  ''
else
  pkgs.runCommand "cue-v018-candidate-instruction-group-legacy-replay" { } ''
    mkdir "$out"
    ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-group-legacy.py} \
      ${sources} ${../replay-instruction-core-opcodes.py} ${../replay-instruction-right-field-backfill.py} \
      ${../replay-instruction-r-legacy-masks.py} ${../instruction-closedness-probe.py} \
      ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue "$out/phases.json"
  ''
