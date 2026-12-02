# Keep production seed assembly separate from the legacy comparison compiler.
{
  makeCodegenSeed =
    {
      pkgs,
      core,
      scan,
      unify,
      pratt,
      instruction,
    }:
    pkgs.symlinkJoin {
      name = "bootstrap-codegen-seed";
      paths = [
        core
        scan
        unify
        pratt
        instruction
      ];
      postBuild = ''
        # Assert both membership and actual compiler provenance, not PATH order.
        printf '%s\n' bootstrap-ast-codegen bootstrap-codegen bootstrap-lower-codegen \
          bootstrap-pratt-codegen bootstrap-scan-codegen bootstrap-unify-codegen > expected
        find "$out/bin" -mindepth 1 -maxdepth 1 -printf '%f\n' | sort > actual
        cmp expected actual
        for name in bootstrap-ast-codegen bootstrap-lower-codegen; do
          test "$(readlink -f "$out/bin/$name")" = "$(readlink -f ${core}/bin/"$name")"
        done
        test "$(readlink -f "$out/bin/bootstrap-scan-codegen")" = "$(readlink -f ${scan}/bin/bootstrap-scan-codegen)"
        test "$(readlink -f "$out/bin/bootstrap-unify-codegen")" = "$(readlink -f ${unify}/bin/bootstrap-unify-codegen)"
        test "$(readlink -f "$out/bin/bootstrap-pratt-codegen")" = "$(readlink -f ${pratt}/bin/bootstrap-pratt-codegen)"
        test "$(readlink -f "$out/bin/bootstrap-codegen")" = "$(readlink -f ${instruction}/bin/bootstrap-codegen)"
      '';
    };

  makeLegacyCodegenSeed =
    {
      pkgs,
      bootstrapRoot,
      rustPackage,
      bootstrapJson,
      clearArtifacts,
    }:
    rustPackage.overrideAttrs (old: {
      pname = "bootstrap-legacy-codegen-seed";
      # This build selects only bootstrap-codegen. The full executor still
      # builds and checks the public CLI from the unfiltered Rust sources.
      src = pkgs.lib.fileset.toSource {
        root = bootstrapRoot;
        fileset =
          pkgs.lib.fileset.difference (pkgs.lib.fileset.fileFilter (file: !file.hasExt "md") bootstrapRoot)
            (
              pkgs.lib.fileset.unions [
                (bootstrapRoot + "/executor/src/bin/cuestacean.rs")
                (bootstrapRoot + "/executor/src/bin/cuestacean")
              ]
            );
      };
      # Policy is fresh upstream CUE data, not a generated Rust seed dependency.
      CUESTACEAN_BOOTSTRAP_JSON = bootstrapJson;
      meta = old.meta // {
        mainProgram = "bootstrap-codegen";
      };
      cargoBuildFlags = [
        "--no-default-features"
        "--bin"
        "bootstrap-codegen"
      ];
      postPatch = clearArtifacts;
      # The tests require generated modules. Break that bootstrap cycle here;
      # the final package below runs the complete test suite, including codegen.
      doCheck = false;
    });
}
