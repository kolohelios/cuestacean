# Replay the later Right Operand phases and shell fail-stop.
{
  pkgs,
  candidateCue,
  bootstrapRoot,
}:
let
  inherit (pkgs.lib.fileset) toSource unions;
  sources = toSource {
    root = bootstrapRoot;
    fileset = unions (
      map (name: bootstrapRoot + "/${name}") [
        "spec-export/tests/instruction_right_operand.rs"
        "instruction-right-operand.cue"
        "instruction-operand-cases.cue"
        "instruction-right-operand-export.cue"
        "instruction-right-field.cue"
        "instruction-right-field-export.cue"
        "lowering-fragments.cue"
        "instruction-module.cue"
        "instruction-module-schema.cue"
        "instruction-binary-runtime.cue"
        "schema.cue"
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
pkgs.runCommand "cue-v018-candidate-instruction-r-phases-replay" { } ''
  mkdir "$out"
  ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-r-phases.py} \
    ${sources} ${../replay-instruction-core-opcodes.py} ${../replay-instruction-r-backfill.py} \
    ${../replay-instruction-runtime-backfill.py} ${../replay-instruction-binary-backfill.py} \
    ${../instruction-closedness-probe.py} ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue \
    ${pkgs.bash}/bin/sh "$out/phases.json"
''
