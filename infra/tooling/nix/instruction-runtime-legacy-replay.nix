# Replay the original inline Runtime and the current live owner tuple.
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
        "spec-export/tests/instruction_binary_runtime.rs"
        "lowering-fragments.cue"
        "instruction-module.cue"
        "instruction-module-schema.cue"
        "instruction-binary-runtime.cue"
        "schema.cue"
        "instruction-right-field.cue"
        "instruction-right-operand.cue"
        "instruction-operand-cases.cue"
        "instruction-binary-tables.cue"
        "instruction-core-cases.cue"
        "instruction-core-cases-schema.cue"
        "native-policy-package.cue"
        "instruction-unary-tables.cue"
        "instruction-module-text.cue"
        "instruction-module-first.cue"
        "instruction-module-step.cue"
        "lowering.cue"
      ]
    );
  };
in
if admissionOnly then
  pkgs.runCommand "cue-v018-candidate-instruction-runtime-legacy-admission" { } ''
    mkdir "$out"
    ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-runtime-legacy-admission.py} \
      ${sources} ${../replay-instruction-runtime-legacy.py} ${../replay-instruction-group-legacy-admission.py} \
      ${../replay-instruction-core-opcodes.py} ${../replay-instruction-binary-backfill.py} \
      ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue "$out/phases.json"
  ''
else
  pkgs.runCommand "cue-v018-candidate-instruction-runtime-legacy-replay" { } ''
    mkdir "$out"
    ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-runtime-legacy.py} \
      ${sources} ${../replay-instruction-core-opcodes.py} ${../replay-instruction-binary-backfill.py} \
      ${../instruction-closedness-probe.py} ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue "$out/phases.json"
  ''
