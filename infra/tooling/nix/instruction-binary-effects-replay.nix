# Replay Binary Tables source effects and their native API refusals.
{
  pkgs,
  candidateCue,
  nativeExporter,
  bootstrapRoot,
}:
let
  inherit (pkgs.lib.fileset) toSource unions;
  apiProbe = nativeExporter.overrideAttrs (_: {
    pname = "cuestacean-binary-effects-probe";
    postPatch = ''
      mkdir -p src/bin
      cp ${../binary-effects-probe.rs} src/bin/binary-effects-probe.rs
    '';
    cargoBuildFlags = [
      "--bin"
      "binary-effects-probe"
    ];
  });
  sources = toSource {
    root = bootstrapRoot;
    fileset = unions (
      map (name: bootstrapRoot + "/${name}") [
        "spec-export/tests/instruction_binary_tables.rs"
        "instruction-operand-cases.cue"
        "instruction-right-field.cue"
        "instruction-right-operand.cue"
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
        "tests/valid/lowering-left-twice.cue"
        "tests/valid/lowering-reverse.cue"
      ]
    );
  };
in
pkgs.runCommand "cue-v018-candidate-instruction-binary-effects-replay"
  { passthru = { inherit apiProbe; }; }
  ''
    mkdir "$out"
    ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-binary-effects.py} \
      ${sources} ${../replay-instruction-core-opcodes.py} ${../replay-instruction-binary-backfill.py} \
      ${../instruction-closedness-probe.py} \
      ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue ${nativeExporter}/bin/cuestacean-spec-export ${apiProbe}/bin/binary-effects-probe "$out/phases.json"
  ''
