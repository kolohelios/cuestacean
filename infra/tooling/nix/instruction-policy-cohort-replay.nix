# Replay full native construction, views, composition and live contexts.
{
  pkgs,
  candidateCue,
  nativeApi,
  nativeExporter,
  bootstrapRoot,
}:
let
  inherit (pkgs.lib.fileset) toSource unions;
  sources = toSource {
    root = bootstrapRoot;
    fileset = unions (
      map (name: bootstrapRoot + "/${name}") [
        "spec-export/tests/instruction_policy.rs"
        "instruction-policy-group.cue"
        "instruction-policy-shell.cue"
        "native-policy-package.cue"
        "instruction-core-cases.cue"
        "instruction-unary-tables.cue"
        "instruction-binary-tables.cue"
        "instruction-right-field.cue"
        "instruction-right-field-export.cue"
        "instruction-right-operand.cue"
        "instruction-right-operand-export.cue"
        "instruction-operand-cases.cue"
        "instruction-operand-cases-export.cue"
        "instruction-binary-runtime.cue"
        "instruction-binary-runtime-export.cue"
        "instruction-module-text.cue"
        "instruction-module-text-export.cue"
        "instruction-module-first.cue"
        "instruction-module-first-export.cue"
        "instruction-module-step.cue"
        "instruction-module-step-export.cue"
        "instruction-module.cue"
        "instruction-module-export.cue"
        "instruction-module-schema.cue"
        "instruction-core-cases-schema.cue"
        "schema.cue"
        "lowering-fragments.cue"
        "lowering.cue"
        "tests/valid/lowering-left-twice.cue"
        "tests/valid/lowering-reverse.cue"
        "compose-policy.jq"
      ]
    );
  };
in
pkgs.runCommand "cue-v018-candidate-instruction-policy-cohort-replay" { } ''
  mkdir "$out"
  ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-policy-cohort.py} \
    ${sources} ${../replay-instruction-core-opcodes.py} ${../replay-instruction-binary-backfill.py} \
    ${../replay-instruction-selected-owners.py} ${../replay-instruction-unary-replacement.py} ${../replay-instruction-runtime-selection.py} ${../instruction-closedness-probe.py} \
    ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue ${nativeApi}/bin/runtime-preparation-probe ${nativeExporter}/bin/cuestacean-spec-export ${pkgs.jq}/bin/jq "$out/phases.json"
''
