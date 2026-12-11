# Standalone diagnostic for the Module opcode backfill counterfactual.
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
        "spec-export/tests/instruction_module.rs"
        "instruction-module.cue"
        "instruction-module-export.cue"
        "instruction-module-schema.cue"
        "instruction-module-text.cue"
        "instruction-module-text-export.cue"
        "instruction-module-first.cue"
        "instruction-module-first-export.cue"
        "instruction-module-step.cue"
        "instruction-module-step-export.cue"
        "lowering-fragments.cue"
        "schema.cue"
        "instruction-core-cases.cue"
        "instruction-core-cases-schema.cue"
        "instruction-right-field.cue"
        "instruction-right-operand.cue"
        "instruction-operand-cases.cue"
        "instruction-binary-runtime.cue"
        "instruction-binary-tables.cue"
        "native-policy-package.cue"
        "instruction-unary-tables.cue"
        "lowering.cue"
        "tests/valid/lowering-left-twice.cue"
        "tests/valid/lowering-reverse.cue"
      ]
    );
  };
in
pkgs.runCommand "cue-v018-candidate-instruction-module-backfill-replay" { } ''
  mkdir "$out"
  ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-module-backfill.py} \
    ${sources} ${../replay-instruction-core-opcodes.py} ${../replay-instruction-binary-backfill.py} \
    ${../module-replay-expectations.py} ${../instruction-closedness-probe.py} \
    ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue ${nativeExporter}/bin/cuestacean-spec-export \
    ${apiProbe}/bin/spec-export-api-probe ${pkgs.jq}/bin/jq "$out/phases.json"
''
