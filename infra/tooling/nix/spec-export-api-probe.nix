# Verifier-only executable calling the existing two-source Rust library.
nativeExporter:
nativeExporter.overrideAttrs (_: {
  pname = "cuestacean-spec-export-api-probe";
  postPatch = ''
    mkdir -p src/bin
    cp ${../spec-export-api-probe.rs} src/bin/spec-export-api-probe.rs
  '';
  cargoBuildFlags = [
    "--bin"
    "spec-export-api-probe"
  ];
})
