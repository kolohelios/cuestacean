# Replay the Pratt native API guards and the original recovery sequence.
{
  pkgs,
  candidateCue,
  nativeExporter,
  bootstrapRoot,
}:
let
  inherit (pkgs.lib.fileset) toSource unions;
  apiProbe = nativeExporter.overrideAttrs (_: {
    pname = "cuestacean-pratt-guards-probe";
    postPatch = ''
      mkdir -p src/bin
      cp ${../pratt-guards-probe.rs} src/bin/pratt-guards-probe.rs
    '';
    cargoBuildFlags = [
      "--bin"
      "pratt-guards-probe"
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
        "spec-export/tests/pratt_policy.rs"
      ]
    );
  };
in
pkgs.runCommand "cue-v018-candidate-pratt-guards-replay" { } ''
  mkdir "$out"
  ${pkgs.python3}/bin/python3 -I -B ${../replay-pratt-guards.py} \
    ${sources} ${../replay-pratt-consumers.py} ${../pratt-raw-probe.py} \
    ${../replay-pratt-owner-phases.py} ${../pratt-raw-probe/slots.cue} \
    ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue ${nativeExporter}/bin/cuestacean-spec-export \
    ${apiProbe}/bin/pratt-guards-probe "$out/phases.json"
''
