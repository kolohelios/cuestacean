# Standalone diagnostic for the fixed Binary Tables backfill counterfactual.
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
        "spec-export/tests/instruction_binary_tables.rs"
        "native-policy-package.cue"
        "instruction-binary-tables.cue"
        "lowering-fragments.cue"
        "instruction-module.cue"
        "instruction-module-schema.cue"
        "instruction-binary-runtime.cue"
        "instruction-core-cases.cue"
        "instruction-core-cases-schema.cue"
        "schema.cue"
        "instruction-unary-tables.cue"
        "instruction-module-text.cue"
        "instruction-module-first.cue"
        "instruction-module-step.cue"
        "instruction-right-field.cue"
        "instruction-right-operand.cue"
        "instruction-operand-cases.cue"
        "lowering.cue"
        "tests/valid/lowering-left-twice.cue"
        "tests/valid/lowering-reverse.cue"
      ]
    );
  };
in
pkgs.runCommand "cue-v018-candidate-instruction-binary-backfill-replay" { } ''
  mkdir "$out"
  ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-binary-backfill.py} \
    ${sources} ${../replay-instruction-core-opcodes.py} ${../instruction-closedness-probe.py} \
    ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue ${pkgs.jq}/bin/jq "$out/phases.json"
''
