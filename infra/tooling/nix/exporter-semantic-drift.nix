# Compare pinned Go behavior and the unchanged native exporter, verifier-only.
{
  pkgs,
  candidateCue,
  nativeExporter,
  bootstrapRoot,
}:
pkgs.runCommand "cue-v018-candidate-exporter-semantic-drift" { } ''
  ${pkgs.python3}/bin/python3 -I -B ${../replay-exporter-semantic-drift.py} \
    ${../../../docs/replay-container-readiness.py} \
    ${bootstrapRoot + "/spec-export/tests/container_readiness.rs"} \
    ${bootstrapRoot + "/spec-export/tests/scalar_defaults.rs"} \
    ${pkgs.cue}/bin/cue ${candidateCue}/bin/cue \
    ${nativeExporter}/bin/cuestacean-spec-export "$out"
''
