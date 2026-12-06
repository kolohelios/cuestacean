# Standalone diagnostic for the fixed whole-owner omission controls.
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
        "schema.cue"
        "pratt-lowering-fragments.cue"
        "pratt-lowering.cue"
        "pratt-lowering-body.cue"
        "pratt-add-policy.cue"
        "pratt-lowering-tables.cue"
        "spec-export/tests/pratt_policy.rs"
      ]
    );
  };
in
pkgs.runCommand "cue-v018-candidate-pratt-owner-phase-replay" { } ''
  mkdir "$out"
  ${pkgs.python3}/bin/python3 -I -B ${../replay-pratt-owner-phases.py} \
    ${sources} ${../pratt-raw-probe.py} ${../pratt-raw-probe/slots.cue} \
    ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue ${pkgs.jq}/bin/jq "$out/phases.json"
''
