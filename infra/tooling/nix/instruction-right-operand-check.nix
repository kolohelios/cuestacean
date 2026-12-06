# Independent instruction right-operand verification.
{
  pkgs,
  bootstrapRoot,
  rightOperand,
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
  instructionCoreConsumer,
  instructionRuntimeConsumer,
  instructionGroupInverse,
  instructionOperandConsumerProbe,
  instructionRuntimeConsumerProbe,
  candidateCue ? null,
}:
let
  inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
  candidate = candidateCue != null;
  name =
    if candidate then
      "cue-v018-candidate-instruction-right-operand"
    else
      "cuestacean-native-instruction-right-operand-verification";
  forbiddenSourceDrvs = if candidate then extraForbidden else " ${pkgs.cue.src.drvPath}";
  legacy = import ./instruction-right-operand-legacy.nix { inherit pkgs bootstrapRoot; };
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
    if grep -Fx "$forbidden" ${rightOperand.buildClosure}/store-paths; then
      echo "forbidden operand construction dependency: $forbidden" >&2; exit 1
    fi
  done
  test "$(find ${rightOperand.sources} -type f | wc -l)" -eq 2
  test "$(find ${exporterSources} -type f | wc -l)" -eq 11
  mkdir -p "$out" "$PWD/probe/home"
  cd probe
  exporter=${specExporter}/bin/cuestacean-spec-export
  oracle=${goCue}/bin/cue
  driver=${nativeCodegenCore}/bin/bootstrap-lower-codegen
  compiler=${executor}/bin/bootstrap-codegen
  jq=${pkgs.jq}/bin/jq
  rustfmt=${pkgs.rustfmt}/bin/rustfmt
  for tool in "$exporter" "$oracle" "$driver" "$compiler" "$jq" "$rustfmt"; do
    test -f "$tool" && test -r "$tool" && test -x "$tool"
    case "$tool" in /*) ;; *) exit 1 ;; esac
  done
  cue() { env -i HOME="$PWD/home" PATH=/nonexistent "$oracle" "$@"; }
  query() { env -i HOME="$PWD/home" PATH=/nonexistent "$jq" "$@"; }
  json() { query -S .; }
  native() { env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$@"; }
  format() { env -i HOME="$PWD/home" PATH=/nonexistent "$rustfmt" --edition 2024; }
  place() { cue import -f -p bootstrap -l "$1:" -o "$3" "$2"; }
  ${pkgs.lib.removeSuffix "\n" (
    import ./instruction-right-operand-oracle.nix {
      inherit
        bootstrapRoot
        instructionCoreConsumer
        instructionRuntimeConsumer
        candidate
        ;
    }
  )}
  ${pkgs.lib.removeSuffix "\n" (
    import ./instruction-right-operand-materialize.nix { inherit instructionGroupInverse; }
  )}
  ${pkgs.lib.optionalString candidate legacy}${pkgs.lib.removeSuffix "\n" (import ./instruction-right-operand-mutations.nix)}
  cmp canonical/native.json ${rightOperand.artifact}/right-operand.json
  test "$(wc -c < canonical/native.json)" -eq 120
  test "$(wc -c < canonical/go.json)" -eq 150
  right=$originalRight; operand=$originalOperand
  for context in "$selector" ${bootstrapRoot + "/tests/valid/lowering-left-twice.cue"} ${
    bootstrapRoot + "/tests/valid/lowering-reverse.cue"
  }; do
    policy accepted "$context" forward | json > current.json
    bridge=old-bridge.cue
    policy legacy "$context" reverse | json > original.json
    bridge=$originalBridge
    cmp current.json original.json
  ${pkgs.lib.optionalString candidate "  check_legacy_positive \"$context\"\n"}done
  ${pkgs.lib.optionalString candidate "check_legacy_extra_case\n"}consume_operand() { policy accepted "$selector" forward; }
  ${instructionOperandConsumerProbe}
  consume_core() { policy accepted "$selector" forward; }
  ${instructionRuntimeConsumerProbe}
  ${pkgs.lib.removeSuffix "\n" (import ./instruction-right-operand-rejection-checks.nix)}
  ${pkgs.lib.optionalString candidate "rm \"$staged_bridge\" old-closed.cue\n"}cp -R . "$out/evidence"
  rm -rf "$out/evidence/home"
  cp ${rightOperand.buildClosure}/store-paths "$out/native-build-paths"
  cp ${rightOperand.buildClosure}/registration "$out/native-build-registration"
  printf '%s\n' ${specExporter.drvPath} ${rightOperand.artifact.drvPath} > "$out/native-build-roots"
''
