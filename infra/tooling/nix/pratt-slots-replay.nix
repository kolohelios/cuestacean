# Replay the materialized Pratt policy omissions and live Tables omissions.
{
  pkgs,
  candidateCue,
  nativeExporter,
  bootstrapRoot,
}:
let
  inherit (pkgs.lib.fileset) toSource unions;
  apiProbe = nativeExporter.overrideAttrs (_: {
    pname = "cuestacean-pratt-slots-probe";
    postPatch = ''
      mkdir -p src/bin
      cp ${../pratt-slots-probe.rs} src/bin/pratt-slots-probe.rs
    '';
    cargoBuildFlags = [
      "--bin"
      "pratt-slots-probe"
    ];
  });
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
        "spec-export/tests/pratt_policy.rs"
        "spec-export/tests/pratt_tables.rs"
      ]
    );
  };
in
pkgs.runCommand "cue-v018-candidate-pratt-slots-replay" { } ''
  mkdir "$out"
  ${pkgs.python3}/bin/python3 -I -B ${../replay-pratt-slots.py} \
    ${sources} ${../replay-pratt-consumers.py} ${../pratt-raw-probe.py} ${../pratt-verifier-stage.py} \
    ${../replay-pratt-owner-phases.py} ${../pratt-raw-probe/slots.cue} \
    ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue ${nativeExporter}/bin/cuestacean-spec-export \
    ${apiProbe}/bin/pratt-slots-probe ${pkgs.jq}/bin/jq "$out/phases.json"
''
