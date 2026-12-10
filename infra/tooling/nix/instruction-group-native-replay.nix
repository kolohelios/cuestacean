# Replay the native Group source effects and exact Cargo Go consumer.
{
  pkgs,
  candidateCue,
  nativeExporter,
  bootstrapRoot,
}:
let
  inherit (pkgs.lib.fileset) toSource unions;
  apiProbe = nativeExporter.overrideAttrs (_: {
    pname = "cuestacean-spec-export-api-probe";
    postPatch = ''
      mkdir -p src/bin
      cp ${../spec-export-api-probe.rs} src/bin/spec-export-api-probe.rs
    '';
    cargoBuildFlags = [
      "--bin"
      "spec-export-api-probe"
    ];
  });
  sources = toSource {
    root = bootstrapRoot;
    fileset = unions (
      map (name: bootstrapRoot + "/${name}") [
        "spec-export/tests/instruction_operand_cases_native.rs"
        "instruction-operand-cases.cue"
        "instruction-operand-cases-export.cue"
        "instruction-right-field.cue"
        "instruction-right-field-export.cue"
        "instruction-right-operand.cue"
        "instruction-right-operand-export.cue"
        "schema.cue"
        "lowering-fragments.cue"
        "instruction-module.cue"
        "instruction-module-schema.cue"
        "instruction-binary-runtime.cue"
        "instruction-core-cases.cue"
        "instruction-core-cases-schema.cue"
        "instruction-binary-tables.cue"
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
pkgs.runCommand "cue-v018-candidate-instruction-group-native-replay" { } ''
  mkdir "$out"
  ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-group-native.py} \
    ${sources} ${../replay-instruction-core-opcodes.py} ${../replay-instruction-binary-backfill.py} \
    ${../replay-instruction-selected-owners.py} ${../instruction-closedness-probe.py} \
    ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue ${nativeExporter}/bin/cuestacean-spec-export \
    ${apiProbe}/bin/spec-export-api-probe "$out/phases.json"
''
