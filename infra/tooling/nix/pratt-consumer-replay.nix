# Standalone comparison of fixed Pratt policy and table consumer tuples.
{
  pkgs,
  candidateCue,
  nativeExporter,
  bootstrapRoot,
  contextOperands ? false,
}:
let
  inherit (pkgs.lib.fileset) toSource unions;
  sources = toSource {
    root = bootstrapRoot;
    fileset = unions (
      map (name: bootstrapRoot + "/${name}") [
        "schema.cue"
        "pratt-lowering-fragments.cue"
        "pratt-lowering.cue"
        "pratt-lowering-body.cue"
        "pratt-add-policy.cue"
        "pratt-lowering-tables.cue"
        "native-policy-package.cue"
        "compose-policy.jq"
        "tests/valid/pratt-lowering-no-increment.cue"
        "spec-export/tests/pratt_policy.rs"
        "spec-export/tests/pratt_tables.rs"
      ]
    );
  };
in
if contextOperands then
  let
    api = import ./spec-export-api-probe.nix nativeExporter;
  in
  pkgs.runCommand "cue-v018-candidate-pratt-context-operands" { } ''
    mkdir "$out"
    ${pkgs.python3}/bin/python3 -I -B ${../replay-pratt-context-operands.py} \
      ${sources} ${../replay-pratt-consumers.py} ${../pratt-raw-probe.py} \
      ${../pratt-verifier-stage.py} ${../replay-pratt-owner-phases.py} ${../replay-pratt-slots.py} \
      ${../pratt-raw-probe/slots.cue} \
      ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue ${nativeExporter}/bin/cuestacean-spec-export \
      ${api}/bin/spec-export-api-probe ${pkgs.jq}/bin/jq "$out/phases.json"
  ''
else
  pkgs.runCommand "cue-v018-candidate-pratt-consumer-replay" { } ''
    mkdir "$out"
    ${pkgs.python3}/bin/python3 -I -B ${../replay-pratt-consumers.py} \
      ${sources} ${../pratt-raw-probe.py} ${../pratt-verifier-stage.py} \
      ${../replay-pratt-owner-phases.py} ${../pratt-raw-probe/slots.cue} \
      ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue ${nativeExporter}/bin/cuestacean-spec-export \
      ${pkgs.jq}/bin/jq "$out/phases.json"
  ''
