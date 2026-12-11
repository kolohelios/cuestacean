# Replay the historical inline Right preference and the current tuple.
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
        "spec-export/tests/instruction_right_field.rs"
        "instruction-right-field.cue"
        "instruction-right-field-export.cue"
        "instruction-right-operand.cue"
        "instruction-operand-cases.cue"
        "schema.cue"
        "lowering-fragments.cue"
        "instruction-module.cue"
        "instruction-module-schema.cue"
        "instruction-binary-runtime.cue"
        "instruction-core-cases.cue"
        "instruction-core-cases-schema.cue"
        "native-policy-package.cue"
        "instruction-binary-tables.cue"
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
  pkgs.runCommand "cue-v018-candidate-instruction-right-field-legacy-admission" { } ''
    mkdir "$out"
    ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-right-field-legacy-admission.py} \
      ${sources} ${../replay-instruction-right-field-legacy.py} ${../replay-instruction-group-legacy-admission.py} \
      ${../replay-instruction-right-field-backfill.py} ${../replay-instruction-core-opcodes.py} \
      ${../replay-instruction-binary-backfill.py} ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue "$out/phases.json"
  ''
else
  pkgs.runCommand "cue-v018-candidate-instruction-right-field-legacy-replay" { } ''
    mkdir "$out"
    ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-right-field-legacy.py} \
      ${sources} ${../replay-instruction-right-field-backfill.py} \
      ${../replay-instruction-core-opcodes.py} ${../replay-instruction-binary-backfill.py} \
      ${../instruction-closedness-probe.py} ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue \
      "$out/phases.json"
  ''
