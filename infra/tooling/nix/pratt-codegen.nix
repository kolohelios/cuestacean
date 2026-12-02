# Feature tests and independent verification are wired by the caller.
{
  pkgs,
  bootstrapRoot,
  prattLoweringPolicy,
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
            "native-pratt-codegen/Cargo.toml"
            "native-pratt-codegen/Cargo.lock"
            "native-pratt-codegen/src/lib.rs"
            "executor/src/pratt/compiler.rs"
            "executor/src/unification/kind.rs"
            "executor/src/lowering.rs"
            "executor/src/module.rs"
            "executor/src/bin/bootstrap-pratt-codegen.rs"
          ]
          ++ pkgs.lib.optionals includeTests [ "native-pratt-codegen/tests/compiler.rs" ]
        )
      );
    };
  policies = pkgs.runCommand "cuestacean-native-pratt-policies" { } ''
    mkdir -p "$out"
    cp ${prattLoweringPolicy}/pratt-lowering.json "$out/pratt-lowering.json"
    cp ${metaLoweringPolicy}/meta-lowering.json "$out/meta-lowering.json"
  '';
  compiler = pkgs.rustPlatform.buildRustPackage {
    pname = "cuestacean-native-pratt-codegen";
    version = "0.1.0";
    src = sources false;
    postUnpack = ''
      sourceRoot="$sourceRoot/native-pratt-codegen"
    '';
    cargoLock.lockFile = bootstrapRoot + "/native-pratt-codegen/Cargo.lock";
    CUESTACEAN_BOOTSTRAP_JSON = policies;
    cargoBuildFlags = [ "--no-default-features" ];
    # Construction never executes shared defensive tests or expected code.
    doCheck = false;
    meta.license = pkgs.lib.licenses.asl20;
  };
}
