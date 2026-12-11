# Compare live and selected First/Step under the Module Controls Cargo tuple.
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
        "spec-export/tests/instruction_module_controls.rs"
        "instruction-module-first.cue"
        "instruction-module-first-export.cue"
        "instruction-module-step.cue"
        "instruction-module-step-export.cue"
        "instruction-right-field.cue"
        "instruction-right-operand.cue"
        "instruction-operand-cases.cue"
        "schema.cue"
        "lowering-fragments.cue"
        "instruction-module.cue"
        "instruction-module-schema.cue"
        "instruction-binary-runtime.cue"
        "instruction-core-cases.cue"
        "instruction-core-cases-schema.cue"
        "instruction-module-text.cue"
        "instruction-unary-tables.cue"
        "instruction-binary-tables.cue"
        "native-policy-package.cue"
        "lowering.cue"
        "tests/valid/lowering-left-twice.cue"
        "tests/valid/lowering-reverse.cue"
      ]
    );
  };
in
pkgs.runCommand "cue-v018-candidate-instruction-cursor-selection-replay" { } ''
  mkdir "$out"
  ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-cursor-selection.py} \
    ${sources} ${../replay-instruction-core-opcodes.py} ${../replay-instruction-binary-backfill.py} \
    ${../instruction-closedness-probe.py} ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue \
    ${nativeExporter}/bin/cuestacean-spec-export ${apiProbe}/bin/spec-export-api-probe "$out/phases.json"
''
