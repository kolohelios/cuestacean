# Replay the standalone Pratt owner contracts without the full-policy bridge.
{
  pkgs,
  candidateCue,
  nativeExporter,
  bootstrapRoot,
}:
let
  inherit (pkgs.lib.fileset) toSource unions;
  apiProbe = nativeExporter.overrideAttrs (_: {
    pname = "cuestacean-pratt-owners-probe";
    postPatch = ''
      mkdir -p src/bin
      cp ${../pratt-owners-probe.rs} src/bin/pratt-owners-probe.rs
    '';
    cargoBuildFlags = [
      "--bin"
      "pratt-owners-probe"
    ];
  });
  sources = toSource {
    root = bootstrapRoot;
    fileset = unions (
      map (name: bootstrapRoot + "/${name}") [
        "native-policy-package.cue"
        "pratt-lowering-body.cue"
        "pratt-add-policy.cue"
        "pratt-lowering-tables.cue"
        "spec-export/tests/pratt_policy.rs"
      ]
    );
  };
in
pkgs.runCommand "cue-v018-candidate-pratt-owners-replay" { } ''
  mkdir "$out"
  ${pkgs.python3}/bin/python3 -I -B ${../replay-pratt-owners.py} \
    ${sources} ${../replay-pratt-consumers.py} ${apiProbe}/bin/pratt-owners-probe \
    ${nativeExporter}/bin/cuestacean-spec-export ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue \
    "$out/phases.json"
''
