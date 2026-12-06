# Record and conjunction PROGRAM proofs and independent producer attestations.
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
  candidateCue ? null,
}:
let
  inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
  name =
    if candidateCue == null then
      "cuestacean-native-primary-minima-verification"
    else
      "cue-v018-candidate-primary-minima";
  forbiddenSourceDrvs = if candidateCue == null then " ${pkgs.cue.src.drvPath}" else extraForbidden;
  baselines = map (name: bootstrapRoot + "/generated/${name}.rs") [
    "record-primary"
    "record-primary-high-minimum"
    "conjunction-primary"
    "conjunction-primary-high-minimum"
  ];
  sources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions (
      map (name: bootstrapRoot + "/${name}.cue") [
        "schema"
        "record-primary-fragments"
        "conjunction-primary-fragments"
        "record-minimum-input"
        "record-minimum-input-root"
        "conjunction-minimum-input"
        "conjunction-minimum-input-root"
        "record-primary"
        "conjunction-primary"
        "tests/valid/record-primary-high-minimum"
        "tests/valid/conjunction-primary-high-minimum"
      ]
      ++ baselines
    );
  };
  provider = toolingRoot + "/primary-minimum-provider.sh";
  harness = toolingRoot + "/test-primary-minima.sh";
  verificationScript = import ./minima-verifier-script.nix {
    inherit pkgs candidateCue;
    script = harness;
  };
  stagedForbidden = pkgs.lib.optionalString (
    candidateCue != null
  ) " ${verificationScript} ${verificationScript.drvPath}";
  provenance =
    kind: sibling:
    let
      producer = primaryMinimum kind;
      other = primaryMinimum sibling;
    in
    ''
      (
        set -euo pipefail
        closure=${producer.buildClosure}
        sources=${producer.sources}
        exporterSources=${exporterSources}
        producer=${producer.artifact}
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
          ${other.sources} \
          ${other.artifact} ${other.artifact.drvPath} \
          ${provider} ${harness}${stagedForbidden} \
          ${toolingRoot + "/primary-minima-runtime.rs"} ${sources} \
          ${bootstrapRoot + "/generated/record-primary.rs"} \
          ${bootstrapRoot + "/generated/record-primary-high-minimum.rs"} \
          ${bootstrapRoot + "/generated/conjunction-primary.rs"} \
          ${bootstrapRoot + "/generated/conjunction-primary-high-minimum.rs"}; do
          if grep -Fx "$forbidden" "$closure/store-paths"; then
            echo "forbidden ${kind} minimum construction dependency: $forbidden" >&2
            exit 1
          fi
        done
        for required in ${specExporter.drvPath} ${producer.artifact.drvPath} \
          "$sources" "$exporterSources"; do
          grep -Fx "$required" "$closure/store-paths"
        done
        grep -F "$sources" ${producer.artifact.drvPath}
        grep -F '${specExporter}/bin/cuestacean-spec-export' ${producer.artifact.drvPath}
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
        cp ${producer.artifact.drvPath} native-producer.drv
        cp ${specExporter.drvPath} native-exporter.drv
        printf '%s\n' ${specExporter.drvPath} ${producer.artifact.drvPath} > native-build-roots
      )
    '';
in
{
  inherit sources;
  verification = pkgs.runCommand name { } ''
    set -euo pipefail
    mkdir -p "$out"
    ${provenance "record" "conjunction"}
    ${provenance "conjunction" "record"}
    ${pkgs.bash}/bin/bash ${verificationScript} \
      ${goCue}/bin/cue ${pkgs.jq}/bin/jq \
      ${specExporter}/bin/cuestacean-spec-export \
      ${nativePrattCodegen}/bin/bootstrap-pratt-codegen \
      ${pkgs.rustfmt}/bin/rustfmt ${jsonExports} \
      ${sources} ${provider} \
      ${(primaryMinimum "record").artifact}/record-minimum.json \
      ${(primaryMinimum "conjunction").artifact}/conjunction-minimum.json "$out"
  '';
}
