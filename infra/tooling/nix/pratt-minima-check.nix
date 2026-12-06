# Attest the two independent producer closures and publish functional evidence.
{
  pkgs,
  bootstrapRoot,
  toolingRoot,
  primaryMinimum,
  specExporter,
  exporterSources,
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
  sliceLower,
  prattMinima,
  primaryControlMinimaSources,
  primaryMinimaVerificationSources,
  candidateCue ? null,
}:
let
  inherit (prattMinima) evidence reviewedEvidence verifierScript;
  inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) extraForbidden;
  candidate = candidateCue != null;
  name =
    if candidate then
      "cue-v018-candidate-pratt-minima"
    else
      "cuestacean-native-pratt-minima-verification";
  forbiddenSourceDrvs = if candidate then extraForbidden else " ${pkgs.cue.src.drvPath}";
  forbiddenCandidateEvidence = pkgs.lib.optionalString candidate (
    " ${evidence} ${evidence.drvPath} ${verifierScript}"
    + pkgs.lib.optionalString (pkgs.lib.isDerivation verifierScript) " ${verifierScript.drvPath}"
  );
  provenance =
    kind:
    let
      inherit (primaryMinimum kind) artifact sources buildClosure;
    in
    ''
      (
        set -euo pipefail
        closure=${buildClosure}
        sources=${sources}
        exporterSources=${exporterSources}
        producer=${artifact}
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
          ${sliceLower.artifact} ${sliceLower.artifact.drvPath} ${sliceLower.sources} \
          ${toolingRoot + "/pratt-minima-provider.sh"} ${toolingRoot + "/test-pratt-minima.sh"} \
          ${toolingRoot + "/pratt-minima-runtime.rs"} ${prattMinima.sources} \
          ${reviewedEvidence} ${reviewedEvidence.drvPath}${forbiddenCandidateEvidence} \
          ${toolingRoot + "/primary-control-minima-provider.sh"} ${
            toolingRoot + "/test-primary-control-minima.sh"
          } \
          ${toolingRoot + "/primary-control-minima-runtime.rs"} ${primaryControlMinimaSources} \
          ${toolingRoot + "/primary-minimum-provider.sh"} ${toolingRoot + "/test-primary-minima.sh"} \
          ${toolingRoot + "/primary-minima-runtime.rs"} ${primaryMinimaVerificationSources} \
          ${
            builtins.concatStringsSep " " (
              map
                (
                  sibling:
                  let
                    inherit (primaryMinimum sibling) sources artifact;
                  in
                  "${sources} ${artifact} ${artifact.drvPath}"
                )
                (
                  builtins.filter (sibling: sibling != kind) [
                    "pratt-index"
                    "pratt-slice"
                    "primary-bound"
                    "primary-call"
                    "primary-list"
                    "record"
                    "conjunction"
                  ]
                )
            )
          } \
          ${
            builtins.concatStringsSep " " (
              # closureInfo lists store roots, not paths inside the checkout.
              # Copy each baseline as a file so its identity depends only on
              # its bytes, not on the enclosing flake snapshot.
              map (path: "${path}") prattMinima.baselines
            )
          }; do
          if grep -Fx "$forbidden" "$closure/store-paths"; then
            echo "forbidden ${kind} minimum construction dependency: $forbidden" >&2
            exit 1
          fi
        done
        for required in ${specExporter.drvPath} ${artifact.drvPath} \
          "$sources" "$exporterSources"; do
          grep -Fx "$required" "$closure/store-paths"
        done
        grep -F "$sources" ${artifact.drvPath}
        grep -F '${specExporter}/bin/cuestacean-spec-export' ${artifact.drvPath}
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
        cp ${artifact.drvPath} native-producer.drv
        cp ${specExporter.drvPath} native-exporter.drv
        printf '%s\n' ${specExporter.drvPath} ${artifact.drvPath} > native-build-roots
      )
    '';
in
pkgs.runCommand name { } ''
  set -euo pipefail
  mkdir -p "$out"
  ${provenance "pratt-index"}
  ${provenance "pratt-slice"}
  cp -R ${evidence}/. "$out/"
''
