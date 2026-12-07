# Standalone diagnostic; never a build or compiler input.
{
  pkgs,
  candidateCue,
  bootstrapRoot,
  backfill ? false,
  compiler ? null,
}:
let
  inherit (pkgs.lib.fileset) toSource unions;
  sources = toSource {
    root = bootstrapRoot;
    fileset = unions (
      map (name: bootstrapRoot + "/${name}") [
        "schema.cue"
        "lowering-fragments.cue"
        "lowering.cue"
        "native-policy-package.cue"
        "instruction-binary-tables.cue"
        "instruction-unary-tables.cue"
        "instruction-core-cases-schema.cue"
        "instruction-right-field.cue"
        "instruction-right-operand.cue"
        "instruction-operand-cases.cue"
        "instruction-binary-runtime.cue"
        "instruction-module.cue"
        "instruction-module-schema.cue"
        "instruction-module-text.cue"
        "instruction-module-first.cue"
        "instruction-module-step.cue"
        "spec-export/tests/instruction_core_cases.rs"
      ]
    );
  };
in
if compiler != null then
  pkgs.runCommand "cue-v018-candidate-instruction-core-typed-replay" { } ''
    mkdir "$out"
    ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-core-typed.py} \
      ${sources} ${../replay-instruction-core-opcodes.py} ${../instruction-closedness-probe.py} \
      ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue ${compiler}/bin/bootstrap-codegen \
      ${pkgs.jq}/bin/jq "$out/phases.json"
  ''
else if backfill then
  pkgs.runCommand "cue-v018-candidate-instruction-core-backfill-replay" { } ''
    mkdir "$out"
    ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-core-backfill.py} \
      ${sources} ${../instruction-closedness-probe.py} ${../replay-instruction-core-opcodes.py} \
      ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue ${pkgs.jq}/bin/jq \
      ${pkgs.bash}/bin/sh "$out/phases.json"
  ''
else
  pkgs.runCommand "cue-v018-candidate-instruction-core-opcode-replay" { } ''
    mkdir "$out"
    ${pkgs.python3}/bin/python3 -I -B ${../replay-instruction-core-opcodes.py} \
      ${sources} ${../instruction-closedness-probe.py} \
      ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue "$out/phases.json"
  ''
