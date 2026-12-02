# Feature tests and independent verification are wired by the caller.
{
  pkgs,
  bootstrapRoot,
  unifyLoweringPolicy,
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
            "native-unify-codegen/Cargo.toml"
            "native-unify-codegen/Cargo.lock"
            "native-unify-codegen/src/lib.rs"
            "executor/src/unification/compiler.rs"
            "executor/src/unification/kind.rs"
            "executor/src/lowering.rs"
            "executor/src/module.rs"
            "executor/src/bin/bootstrap-unify-codegen.rs"
          ]
          ++ pkgs.lib.optionals includeTests [ "native-unify-codegen/tests/compiler.rs" ]
        )
      );
    };
  policies = pkgs.runCommand "cuestacean-native-unifier-policies" { } ''
    mkdir -p "$out"
    cp ${unifyLoweringPolicy}/unify-lowering.json "$out/unify-lowering.json"
    cp ${metaLoweringPolicy}/meta-lowering.json "$out/meta-lowering.json"
  '';
  compiler = pkgs.rustPlatform.buildRustPackage {
    pname = "cuestacean-native-unify-codegen";
    version = "0.1.0";
    src = sources false;
    postUnpack = ''
      sourceRoot="$sourceRoot/native-unify-codegen"
    '';
    cargoLock.lockFile = bootstrapRoot + "/native-unify-codegen/Cargo.lock";
    CUESTACEAN_BOOTSTRAP_JSON = policies;
    cargoBuildFlags = [ "--no-default-features" ];
    # Construction never executes shared defensive tests or expected code.
    doCheck = false;
    meta.license = pkgs.lib.licenses.asl20;
  };
}
