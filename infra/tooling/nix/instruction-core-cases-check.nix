# Independent instruction core-case verification.
{
  pkgs,
  bootstrapRoot,
  coreCases,
  jsonExports,
  executor,
  legacyCodegenSeed,
  codegenSeed,
  defaultObserver,
  nativeInstructionCodegen,
  defaultTrace,
  exporterSources,
  specExporter,
  nativeCodegenCore,
  oracleComparisons,
  instructionOperandConsumerProbe,
  instructionCoreConsumerProbe,
  instructionRuntimeConsumerProbe,
  overrideFixtures,
  loweringNames,
  candidateCue ? null,
}:
let
  inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
  candidate = candidateCue != null;
  name =
    if candidate then
      "cue-v018-candidate-instruction-core-cases"
    else
      "cuestacean-native-instruction-core-cases-verification";
  # For the candidate, extraForbidden already includes the reviewed source drv.
  forbiddenSourceDrvs = if candidate then extraForbidden else " ${pkgs.cue.src.drvPath}";
  discardStagedBridge = pkgs.lib.optionalString candidate ''
    # The projected bridge is verifier setup, not part of the evidence tree.
    rm "$staged_bridge"
  '';
in
pkgs.runCommand name { } ''
  set -euo pipefail
  for forbidden in ${pkgs.cue} ${pkgs.cue.drvPath} ${pkgs.cue.src}${forbiddenSourceDrvs} \
    ${jsonExports} ${jsonExports.drvPath} \
    ${executor} ${executor.drvPath} \
    ${legacyCodegenSeed} ${legacyCodegenSeed.drvPath} \
    ${codegenSeed} ${codegenSeed.drvPath} \
    ${defaultObserver} ${defaultObserver.drvPath} \
    ${nativeInstructionCodegen} ${nativeInstructionCodegen.drvPath} \
    ${defaultTrace} ${defaultTrace.drvPath}; do
    if grep -Fx "$forbidden" ${coreCases.buildClosure}/store-paths; then
      echo "forbidden core-case construction dependency: $forbidden" >&2; exit 1
    fi
  done
  test "$(find ${coreCases.sources} -type f | wc -l)" -eq 2
  test "$(find ${exporterSources} -type f | wc -l)" -eq 11
  mkdir -p "$out" "$PWD/probe/home"
  cd probe
  exporter=${specExporter}/bin/cuestacean-spec-export
  oracle=${goCue}/bin/cue
  codegen=${executor}/bin/bootstrap-codegen
  driver=${nativeCodegenCore}/bin/bootstrap-lower-codegen
  jq=${pkgs.jq}/bin/jq
  rustfmt=${pkgs.rustfmt}/bin/rustfmt
  for binary in "$exporter" "$oracle" "$codegen" "$driver" "$jq" "$rustfmt"; do
    test -f "$binary" && test -r "$binary" && test -x "$binary"
    case "$binary" in /*) ;; *) exit 1 ;; esac
  done
  cue() { env -i HOME="$PWD/home" PATH=/nonexistent "$oracle" "$@"; }
  query() { env -i HOME="$PWD/home" PATH=/nonexistent "$jq" "$@"; }
  json() { query -S .; }
  format() { env -i HOME="$PWD/home" PATH=/nonexistent "$rustfmt" --edition 2024; }
  generate() { env -i HOME="$PWD/home" PATH=/nonexistent "$codegen" "$@" | format; }
  native() { env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" native-policy-package.cue "$1"; }
  ${pkgs.lib.removeSuffix "\n" oracleComparisons}
  native instruction-core-cases.cue > body.json
  cmp body.json ${coreCases.artifact}/instruction-core-cases.json
  test "$(wc -c < body.json)" -eq 5298
  cue export native-policy-package.cue instruction-core-cases.cue | json > oracle.json
  cmp body.json oracle.json
  ${pkgs.lib.removeSuffix "\n" (import ./instruction-core-cases-shape-checks.nix)}
  consume_core() { policy "$selector" forward; }
  ${instructionCoreConsumerProbe}
  ${instructionRuntimeConsumerProbe}
  consume_operand() { policy "$selector" forward; }
  ${instructionOperandConsumerProbe}
  # Genuine verification-only bypass: the full schema supplies the absent opcode.
  ${pkgs.lib.removeSuffix "\n" (
    import ./instruction-core-cases-controls.nix { inherit candidate overrideFixtures jsonExports; }
  )}
  for control in lowering lowering-left-twice lowering-reverse; do
    generate ${jsonExports}/evaluation.json "$control-native-forward.json" > "$control.rs"
    case "$control" in lowering) golden=evaluation ;; *) golden=evaluation-''${control#lowering-} ;; esac
    cmp "$control.rs" ${bootstrapRoot + "/generated"}/"$golden.rs"
  done
  for policyName in ${loweringNames}; do
    name=$(basename "$policyName")
    env -i HOME="$PWD/home" PATH=/nonexistent "$driver" ${jsonExports}/"$policyName.json" | format > "$name-driver.rs"
    cmp "$name-driver.rs" ${bootstrapRoot + "/generated"}/"$name.rs"
  done
  ${discardStagedBridge}cp -R . "$out/evidence"
  rm -rf "$out/evidence/home"
  cp ${coreCases.buildClosure}/store-paths "$out/native-build-paths"
  cp ${coreCases.buildClosure}/registration "$out/native-build-registration"
  printf '%s\n' ${specExporter.drvPath} ${coreCases.artifact.drvPath} > "$out/native-build-roots"
''
