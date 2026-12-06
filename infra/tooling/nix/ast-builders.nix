# Native AST builder PROGRAMs, verified separately with pinned Go CUE.
{
  pkgs,
  bootstrapRoot,
  builderExportFixtures,
  builderExportNames,
  specExporter,
}:
let
  builderSources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions (
      [ (bootstrapRoot + "/ast-schema.cue") ]
      ++ map (fixture: bootstrapRoot + "/${fixture}.cue") builderExportFixtures
    );
  };
  nativeBuilders = pkgs.runCommand "cuestacean-native-ast-builders" { } ''
    set -euo pipefail
    for fixture in ${builderExportNames}; do
      env -i PATH=/nonexistent ${specExporter}/bin/cuestacean-spec-export \
        ${builderSources}/ast-schema.cue ${builderSources}/"$fixture.cue" > first.json
      env -i PATH=/nonexistent ${specExporter}/bin/cuestacean-spec-export \
        ${builderSources}/ast-schema.cue ${builderSources}/"$fixture.cue" > second.json
      cmp first.json second.json
      mkdir -p "$(dirname "$out/$fixture.json")"
      cp first.json "$out/$fixture.json"
    done
  '';
  nativeBuilderBuildClosure = pkgs.closureInfo {
    # Attest the entire build graph, not only runtime output references.
    rootPaths = [
      specExporter.drvPath
      nativeBuilders.drvPath
    ];
  };
in
{
  inherit nativeBuilders;
  verify =
    {
      jsonExports,
      executor,
      defaultObserver,
      defaultTrace,
      candidateCue ? null,
    }:
    let
      inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
      name =
        if candidateCue == null then
          "cuestacean-native-builder-family-verification"
        else
          "cue-v018-candidate-builder-family";
      # Audit both complete pins in the candidate lane without changing the required recipe.
      reviewedVendor = pkgs.cue.goModules;
      extraReviewedForbidden =
        if candidateCue == null then "" else " ${pkgs.cue} ${reviewedVendor} ${reviewedVendor.drvPath}";
      forbiddenCue = "${pkgs.cue.drvPath} ${pkgs.cue.src}${extraForbidden}${extraReviewedForbidden}";
    in
    pkgs.runCommand name
      {
        nativeBuildInputs = [
          goCue
          pkgs.jq
          pkgs.rustfmt
        ];
      }
      ''
        set -euo pipefail
        for forbidden in ${forbiddenCue} ${jsonExports.drvPath} ${executor.drvPath} ${defaultObserver.drvPath} ${defaultTrace.drvPath}; do
          if grep -Fx "$forbidden" ${nativeBuilderBuildClosure}/store-paths; then
            echo "forbidden bootstrap dependency: $forbidden" >&2; exit 1
          fi
        done
        mkdir -p "$out"
        for fixture in ${builderExportNames}; do
          cue export ${builderSources}/ast-schema.cue ${builderSources}/"$fixture.cue" --out json | jq -S . > expected.json
          cmp expected.json ${nativeBuilders}/"$fixture.json"
          name=$(basename "$fixture")
          case "$fixture" in
            tests/valid/ast-literal)
              # The specification contains 7; this alternate compiler policy emits 99.
              name=ast-forced-integer
              ${executor}/bin/bootstrap-ast-codegen ${nativeBuilders}/"$fixture.json" \
                ${jsonExports}/tests/valid/ast-lowering-forced.json \
                | rustfmt --edition 2024 > actual.rs
              ;;
            *)
              ${executor}/bin/bootstrap-ast-codegen ${nativeBuilders}/"$fixture.json" \
                | rustfmt --edition 2024 > actual.rs
              ;;
          esac
          cmp actual.rs ${bootstrapRoot + "/generated"}/"$name.rs"
          cp actual.rs "$out/$name.rs"
        done
        cp ${nativeBuilderBuildClosure}/store-paths "$out/native-build-paths"
        cp ${nativeBuilderBuildClosure}/registration "$out/native-build-registration"
        printf '%s\n' ${specExporter.drvPath} ${nativeBuilders.drvPath} > "$out/native-build-roots"
      '';
}
