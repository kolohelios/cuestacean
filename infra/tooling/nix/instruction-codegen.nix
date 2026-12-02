# The feature derivative and independent verifier are wired by the caller.
{
  pkgs,
  bootstrapRoot,
  instructionLoweringPolicy,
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
            "native-instruction-codegen/Cargo.toml"
            "native-instruction-codegen/Cargo.lock"
            "native-instruction-codegen/src/lib.rs"
            "executor/src/codegen/compiler.rs"
            "executor/src/lowering.rs"
            "executor/src/module.rs"
            "executor/src/bin/bootstrap-codegen.rs"
          ]
          ++ pkgs.lib.optionals includeTests [ "native-instruction-codegen/tests/compiler.rs" ]
        )
      );
    };
  policies = pkgs.runCommand "cuestacean-native-instruction-policies" { } ''
    mkdir -p "$out"
    cp ${instructionLoweringPolicy}/lowering.json "$out/lowering.json"
    cp ${metaLoweringPolicy}/meta-lowering.json "$out/meta-lowering.json"
  '';
  compiler = pkgs.rustPlatform.buildRustPackage {
    pname = "cuestacean-native-instruction-codegen";
    version = "0.1.0";
    src = sources false;
    postUnpack = ''
      sourceRoot="$sourceRoot/native-instruction-codegen"
    '';
    cargoLock.lockFile = bootstrapRoot + "/native-instruction-codegen/Cargo.lock";
    CUESTACEAN_BOOTSTRAP_JSON = policies;
    cargoBuildFlags = [ "--no-default-features" ];
    # Expected source and feature execution belong only to verification.
    doCheck = false;
    meta.license = pkgs.lib.licenses.asl20;
  };
}
