# The AST and meta compilers share this constructor; verification stays separate.
{
  pkgs,
  bootstrapRoot,
  astLoweringPolicy,
  metaLoweringPolicy,
}:
rec {
  # Exact production cut: no executor library, parser, generated answers or tests.
  sources =
    includeTests:
    pkgs.lib.fileset.toSource {
      root = bootstrapRoot;
      fileset = pkgs.lib.fileset.unions (
        map (name: bootstrapRoot + "/${name}") (
          [
            "native-codegen-core/Cargo.toml"
            "native-codegen-core/Cargo.lock"
            "native-codegen-core/src/lib.rs"
            "executor/src/ast.rs"
            "executor/src/lowering.rs"
            "executor/src/module.rs"
            "executor/src/bin/bootstrap-ast-codegen.rs"
            "executor/src/bin/bootstrap-lower-codegen.rs"
          ]
          ++ pkgs.lib.optionals includeTests [ "native-codegen-core/tests/compiler.rs" ]
        )
      );
    };
  policies = pkgs.runCommand "cuestacean-native-core-policies" { } ''
    mkdir -p "$out"
    cp ${astLoweringPolicy}/ast-lowering.json "$out/ast-lowering.json"
    cp ${metaLoweringPolicy}/meta-lowering.json "$out/meta-lowering.json"
  '';
  compiler = pkgs.rustPlatform.buildRustPackage {
    pname = "cuestacean-native-codegen-core";
    version = "0.1.0";
    src = sources false;
    postUnpack = ''
      sourceRoot="$sourceRoot/native-codegen-core"
    '';
    cargoLock.lockFile = bootstrapRoot + "/native-codegen-core/Cargo.lock";
    CUESTACEAN_BOOTSTRAP_JSON = policies;
    cargoBuildFlags = [ "--no-default-features" ];
    # Construction never executes the shared defensive tests or expected code.
    doCheck = false;
    meta.license = pkgs.lib.licenses.asl20;
  };
}
