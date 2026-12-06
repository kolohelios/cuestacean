# Independent all-sibling audits and PROGRAM verification for primary controls.
{
  pkgs,
  bootstrapRoot,
  toolingRoot,
  primaryMinimum,
  exporterSources,
  sliceLower,
  specExporter,
  jsonExports,
  executor,
  legacyCodegenSeed,
  codegenSeed,
  defaultObserver,
  defaultTrace,
  nativeCodegenCore,
  nativeScanCodegen,
  nativeUnifyCodegen,
  nativePrattCodegen,
  nativeInstructionCodegen,
  primaryMinimaVerificationSources,
  candidateCue ? null,
}:
let
  inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
  name =
    if candidateCue == null then
      "cuestacean-native-primary-control-minima-verification"
    else
      "cue-v018-candidate-primary-control-minima";
  forbiddenSourceDrvs = if candidateCue == null then " ${pkgs.cue.src.drvPath}" else extraForbidden;
  harness = toolingRoot + "/test-primary-control-minima.sh";
  verificationScript = import ./minima-verifier-script.nix {
    inherit pkgs candidateCue;
    script = harness;
  };
  stagedForbidden = pkgs.lib.optionalString (
    candidateCue != null
  ) " ${verificationScript} ${verificationScript.drvPath}";
  sources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions [
      (bootstrapRoot + "/schema.cue")
      (bootstrapRoot + "/primary-fragments.cue")
      (bootstrapRoot + "/primary-bound-minimum-input.cue")
      (bootstrapRoot + "/primary-bound-minimum-input-root.cue")
      (bootstrapRoot + "/primary-call-minimum-input.cue")
      (bootstrapRoot + "/primary-call-minimum-input-root.cue")
      (bootstrapRoot + "/primary-list-minimum-input.cue")
      (bootstrapRoot + "/primary-list-minimum-input-root.cue")
      (bootstrapRoot + "/primary.cue")
      (bootstrapRoot + "/tests/valid/primary-no-conjunction.cue")
      (bootstrapRoot + "/tests/valid/primary-bound-high-minimum.cue")
      (bootstrapRoot + "/tests/valid/primary-call-high-minimum.cue")
      (bootstrapRoot + "/tests/valid/primary-no-lists.cue")
      (bootstrapRoot + "/tests/valid/primary-no-records.cue")
      (bootstrapRoot + "/generated/primary.rs")
      (bootstrapRoot + "/generated/primary-no-conjunction.rs")
      (bootstrapRoot + "/generated/primary-bound-high-minimum.rs")
      (bootstrapRoot + "/generated/primary-call-high-minimum.rs")
      (bootstrapRoot + "/generated/primary-no-lists.rs")
      (bootstrapRoot + "/generated/primary-no-records.rs")
    ];
  };
  # Independent all-sibling audit; the #298 two-way audits stay unchanged.
  provenance = kind: ''
    (
      set -euo pipefail
      closure=${(primaryMinimum kind).buildClosure}
      sources=${(primaryMinimum kind).sources}
      exporterSources=${exporterSources}
      producer=${(primaryMinimum kind).artifact}
      mkdir -p "$out/provenance/${kind}"
      cd "$out/provenance/${kind}"
      for forbidden in ${pkgs.cue} ${pkgs.cue.drvPath} ${pkgs.cue.src}${forbiddenSourceDrvs} \
        ${jsonExports} ${jsonExports.drvPath} \
        ${executor} ${executor.drvPath} \
        ${legacyCodegenSeed} ${legacyCodegenSeed.drvPath} \
        ${codegenSeed} ${codegenSeed.drvPath} \
        ${defaultObserver} ${defaultObserver.drvPath} \
        ${defaultTrace} ${defaultTrace.drvPath} \
        ${nativeCodegenCore} ${nativeCodegenCore.drvPath} \
        ${nativeScanCodegen} ${nativeScanCodegen.drvPath} \
        ${nativeUnifyCodegen} ${nativeUnifyCodegen.drvPath} \
        ${nativePrattCodegen} ${nativePrattCodegen.drvPath} \
        ${nativeInstructionCodegen} ${nativeInstructionCodegen.drvPath} \
        ${sliceLower.artifact} ${(sliceLower.artifact).drvPath} ${sliceLower.sources} \
        ${toolingRoot + "/primary-control-minima-provider.sh"} ${harness}${stagedForbidden} \
        ${toolingRoot + "/primary-control-minima-runtime.rs"} ${sources} \
        ${toolingRoot + "/primary-minimum-provider.sh"} ${toolingRoot + "/test-primary-minima.sh"} \
        ${toolingRoot + "/primary-minima-runtime.rs"} ${primaryMinimaVerificationSources} \
        ${bootstrapRoot + "/generated/primary.rs"} \
        ${bootstrapRoot + "/generated/primary-no-conjunction.rs"} \
        ${bootstrapRoot + "/generated/primary-bound-high-minimum.rs"} \
        ${bootstrapRoot + "/generated/primary-call-high-minimum.rs"} \
        ${bootstrapRoot + "/generated/primary-no-lists.rs"} \
        ${bootstrapRoot + "/generated/primary-no-records.rs"} \
        ${
          builtins.concatStringsSep " " (
            map
              (
                sibling:
                "${(primaryMinimum sibling).sources} ${(primaryMinimum sibling).artifact} ${(primaryMinimum sibling).artifact.drvPath}"
              )
              (
                builtins.filter (sibling: sibling != kind) [
                  "primary-bound"
                  "primary-call"
                  "primary-list"
                  "record"
                  "conjunction"
                ]
              )
          )
        }; do
        if grep -Fx "$forbidden" "$closure/store-paths"; then
          echo "forbidden ${kind} minimum construction dependency: $forbidden" >&2
          exit 1
        fi
      done
      for required in ${specExporter.drvPath} ${(primaryMinimum kind).artifact.drvPath} \
        "$sources" "$exporterSources"; do
        grep -Fx "$required" "$closure/store-paths"
      done
      grep -F "$sources" ${(primaryMinimum kind).artifact.drvPath}
      grep -F '${specExporter}/bin/cuestacean-spec-export' ${(primaryMinimum kind).artifact.drvPath}
      (cd "$sources"; find . -type f | LC_ALL=C sort) > source-inventory
      printf '%s\n' ./${kind}-minimum-input-root.cue ./${kind}-minimum-input.cue > expected-inventory
      cmp source-inventory expected-inventory
      cmp "$sources/${kind}-minimum-input.cue" ${bootstrapRoot + "/${kind}-minimum-input.cue"}
      cmp "$sources/${kind}-minimum-input-root.cue" ${bootstrapRoot + "/${kind}-minimum-input-root.cue"}
      (cd "$exporterSources"; find . -type f | LC_ALL=C sort) > exporter-inventory
      printf '%s\n' ./spec-export/Cargo.lock ./spec-export/Cargo.toml \
        ./spec-export/src/bindings.rs ./spec-export/src/comprehension.rs \
        ./spec-export/src/eval.rs ./spec-export/src/lib.rs ./spec-export/src/main.rs \
        ./spec-export/src/model.rs ./spec-export/src/parser.rs ./spec-export/src/projection.rs \
        ./spec-export/src/scanner_delimiter.rs \
        > expected-exporter-inventory
      cmp exporter-inventory expected-exporter-inventory
      (cd "$producer"; find . -type f | LC_ALL=C sort) > output-inventory
      printf '%s\n' ./${kind}-minimum.json > expected-output-inventory
      cmp output-inventory expected-output-inventory
      cp "$closure/store-paths" native-build-paths
      cp "$closure/registration" native-build-registration
      cp -R "$sources" native-sources
      cp -R "$exporterSources" exporter-sources
      cp ${(primaryMinimum kind).artifact.drvPath} native-producer.drv
      cp ${specExporter.drvPath} native-exporter.drv
      printf '%s\n' ${specExporter.drvPath} ${(primaryMinimum kind).artifact.drvPath} > native-build-roots
    )
  '';
in
{
  inherit sources;
  verification = pkgs.runCommand name { } ''
    set -euo pipefail
    mkdir -p "$out"
    ${provenance "primary-bound"}
    ${provenance "primary-call"}
    ${provenance "primary-list"}
    ${pkgs.bash}/bin/bash ${verificationScript} \
      ${goCue}/bin/cue ${pkgs.jq}/bin/jq \
      ${specExporter}/bin/cuestacean-spec-export \
      ${nativePrattCodegen}/bin/bootstrap-pratt-codegen \
      ${pkgs.rustfmt}/bin/rustfmt ${jsonExports} \
      ${sources} ${toolingRoot + "/primary-control-minima-provider.sh"} \
      ${(primaryMinimum "primary-bound").artifact}/primary-bound-minimum.json \
      ${(primaryMinimum "primary-call").artifact}/primary-call-minimum.json \
      ${(primaryMinimum "primary-list").artifact}/primary-list-minimum.json "$out"
  '';
}
