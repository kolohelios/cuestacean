# Scanner PROGRAM exports and feature verification are wired by the caller.
{
  pkgs,
  bootstrapRoot,
  scanLoweringPolicy,
  metaLoweringPolicy,
}:
rec {
  sources =
    includeTests:
    pkgs.lib.fileset.toSource {
      root = bootstrapRoot;
      fileset = pkgs.lib.fileset.unions (
        map (name: bootstrapRoot + "/${name}") (
          [
            "native-scan-codegen/Cargo.toml"
            "native-scan-codegen/Cargo.lock"
            "native-scan-codegen/src/lib.rs"
            "executor/src/scanner.rs"
            "executor/src/lowering.rs"
            "executor/src/module.rs"
            "executor/src/bin/bootstrap-scan-codegen.rs"
          ]
          ++ pkgs.lib.optionals includeTests [ "native-scan-codegen/tests/compiler.rs" ]
        )
      );
    };
  policies = pkgs.runCommand "cuestacean-native-scanner-policies" { } ''
    mkdir -p "$out"
    cp ${scanLoweringPolicy}/scan-lowering.json "$out/scan-lowering.json"
    cp ${metaLoweringPolicy}/meta-lowering.json "$out/meta-lowering.json"
  '';
  compiler = pkgs.rustPlatform.buildRustPackage {
    pname = "cuestacean-native-scan-codegen";
    version = "0.1.0";
    src = sources false;
    postUnpack = ''
      sourceRoot="$sourceRoot/native-scan-codegen"
    '';
    cargoLock.lockFile = bootstrapRoot + "/native-scan-codegen/Cargo.lock";
    CUESTACEAN_BOOTSTRAP_JSON = policies;
    cargoBuildFlags = [ "--no-default-features" ];
    # Construction never executes shared defensive tests or expected code.
    doCheck = false;
    meta.license = pkgs.lib.licenses.asl20;
  };
}
