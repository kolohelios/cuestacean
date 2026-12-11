# Replay the Right Field Cargo consumer, separately from the Nix verifier.
{
  pkgs,
  candidateCue,
  nativeExporter,
  bootstrapRoot,
}:
let
  inherit (pkgs.lib.fileset) toSource unions;
  apiProbe = import ./spec-export-api-probe.nix nativeExporter;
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
pkgs.runCommand "cue-v018-candidate-instruction-right-field-selection-replay" { } ''
  mkdir "$out"
  ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-right-field-selection.py} \
    ${sources} ${../replay-instruction-core-opcodes.py} ${../replay-instruction-binary-backfill.py} \
    ${../instruction-closedness-probe.py} ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue \
    ${nativeExporter}/bin/cuestacean-spec-export ${apiProbe}/bin/spec-export-api-probe "$out/phases.json"
''
