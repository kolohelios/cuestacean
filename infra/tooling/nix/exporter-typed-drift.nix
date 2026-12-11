# The Rust API and CLI consume the same fixed native recipes, without a Go oracle.
{
  pkgs,
  nativeExporter,
  bootstrapRoot,
}:
let
  typedApi = nativeExporter.overrideAttrs (_: {
    pname = "cuestacean-exporter-typed-api-probe";
    postPatch = ''
      mkdir -p src/bin
      cp ${../exporter-typed-api-probe.rs} src/bin/exporter-typed-api-probe.rs
    '';
    cargoBuildFlags = [
      "--bin"
      "exporter-typed-api-probe"
    ];
  });
in
pkgs.runCommand "cuestacean-exporter-typed-drift" { } ''
  mkdir "$out"
  ${pkgs.python3}/bin/python3 -I -B ${../replay-exporter-typed-drift.py} \
    ${../../../docs/replay-container-readiness.py} \
    ${bootstrapRoot + "/spec-export/tests/container_readiness.rs"} \
    ${bootstrapRoot + "/spec-export/tests/scalar_defaults.rs"} \
    ${typedApi}/bin/exporter-typed-api-probe ${nativeExporter}/bin/cuestacean-spec-export \
    "$out/phases.json"
''
