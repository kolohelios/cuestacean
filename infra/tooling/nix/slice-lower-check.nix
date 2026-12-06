# Independent PROGRAM, provider and closure checks for native slice-lower DATA.
{
  pkgs,
  bootstrapRoot,
  toolingRoot,
  sliceLower,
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
      "cuestacean-native-slice-lower-verification"
    else
      "cue-v018-candidate-slice-lower";
  forbiddenSourceDrvs = if candidateCue == null then " ${pkgs.cue.src.drvPath}" else extraForbidden;
  inherit (sliceLower) artifact;
  verificationSources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions (
      map (path: bootstrapRoot + path) [
        "/schema.cue"
        "/slice-control-fragments.cue"
        "/slice-lower-default.cue"
        "/slice-lower-default-root.cue"
        "/slice-control.cue"
        "/tests/valid/slice-control-lower-one.cue"
        "/tests/valid/slice-control-tail.cue"
        "/generated/slice-control.rs"
        "/generated/slice-control-lower-one.rs"
        "/generated/slice-control-tail.rs"
      ]
    );
  };
  provider = toolingRoot + "/slice-lower-provider.sh";
  harness = toolingRoot + "/test-slice-lower.sh";
  verificationScript = import ./minima-verifier-script.nix {
    inherit pkgs candidateCue;
    script = harness;
  };
  stagedForbidden = pkgs.lib.optionalString (
    candidateCue != null
  ) " ${verificationScript} ${verificationScript.drvPath}";
in
pkgs.runCommand name { } ''
  set -euo pipefail
  closure=${sliceLower.buildClosure}
  sources=${sliceLower.sources}
  exporterSources=${exporterSources}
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
    ${bootstrapRoot + "/generated/slice-control.rs"} \
    ${bootstrapRoot + "/generated/slice-control-lower-one.rs"} \
    ${bootstrapRoot + "/generated/slice-control-tail.rs"} \
    ${provider} ${harness}${stagedForbidden} \
    ${verificationSources}; do
    if grep -Fx "$forbidden" "$closure/store-paths"; then
      echo "forbidden slice lower construction dependency: $forbidden" >&2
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
  printf '%s\n' ./slice-lower-default-root.cue ./slice-lower-default.cue > expected-inventory
  cmp source-inventory expected-inventory
  cmp "$sources/slice-lower-default.cue" ${bootstrapRoot + "/slice-lower-default.cue"}
  cmp "$sources/slice-lower-default-root.cue" ${bootstrapRoot + "/slice-lower-default-root.cue"}
  (cd "$exporterSources"; find . -type f | LC_ALL=C sort) > exporter-inventory
  printf '%s\n' ./spec-export/Cargo.lock ./spec-export/Cargo.toml \
    ./spec-export/src/bindings.rs ./spec-export/src/comprehension.rs \
    ./spec-export/src/eval.rs ./spec-export/src/lib.rs ./spec-export/src/main.rs \
    ./spec-export/src/model.rs ./spec-export/src/parser.rs ./spec-export/src/projection.rs \
    ./spec-export/src/scanner_delimiter.rs \
    > expected-exporter-inventory
  cmp exporter-inventory expected-exporter-inventory
  test "$(find ${artifact} -type f | wc -l)" -eq 1
  mkdir -p "$out"
  ${pkgs.bash}/bin/bash ${verificationScript} \
    ${goCue}/bin/cue ${pkgs.jq}/bin/jq \
    ${specExporter}/bin/cuestacean-spec-export \
    ${nativePrattCodegen}/bin/bootstrap-pratt-codegen \
    ${pkgs.rustfmt}/bin/rustfmt ${artifact}/slice-lower.json \
    ${jsonExports} ${verificationSources} \
    ${provider} "$out"
  cp "$closure/store-paths" "$out/native-build-paths"
  cp "$closure/registration" "$out/native-build-registration"
  cp source-inventory exporter-inventory "$out/"
  cp -R "$sources" "$out/native-sources"
  cp -R "$exporterSources" "$out/exporter-sources"
  cp ${artifact.drvPath} "$out/native-producer.drv"
  cp ${specExporter.drvPath} "$out/native-exporter.drv"
  printf '%s\n' ${specExporter.drvPath} ${artifact.drvPath} \
    > "$out/native-build-roots"
''
