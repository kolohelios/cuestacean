# Independent instruction operand-case verification.
{
  pkgs,
  bootstrapRoot,
  group,
  operandSources,
  binaryTables,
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
  instructionGroupConsumerProbe,
  instructionRuntimeConsumerProbe,
  candidateCue ? null,
}:
let
  inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
  candidate = candidateCue != null;
  name =
    if candidate then
      "cue-v018-candidate-instruction-operand-cases"
    else
      "cuestacean-native-instruction-operand-cases-verification";
  forbiddenSourceDrvs = if candidate then extraForbidden else " ${pkgs.cue.src.drvPath}";
  oracleRoutes = import ./instruction-operand-cases-oracle.nix {
    inherit
      pkgs
      candidate
      bootstrapRoot
      operandSources
      binaryTables
      instructionCoreConsumer
      instructionRuntimeConsumer
      ;
    groupSources = group.sources;
  };
in
pkgs.runCommand name { } ''
  set -euo pipefail
  for forbidden in ${pkgs.cue} ${pkgs.cue.drvPath} ${pkgs.cue.src}${forbiddenSourceDrvs} \
    ${bootstrapRoot + "/schema.cue"} ${jsonExports} ${jsonExports.drvPath} \
    ${executor} ${executor.drvPath} \
    ${legacyCodegenSeed} ${legacyCodegenSeed.drvPath} \
    ${codegenSeed} ${codegenSeed.drvPath} \
    ${defaultObserver} ${defaultObserver.drvPath} \
    ${nativeInstructionCodegen} ${nativeInstructionCodegen.drvPath} \
    ${defaultTrace} ${defaultTrace.drvPath}; do
    if grep -Fx "$forbidden" ${group.buildClosure}/store-paths; then
      echo "forbidden Group construction dependency: $forbidden" >&2; exit 1
    fi
  done
  test "$(find ${group.sources} -type f | wc -l)" -eq 2
  test "$(find ${exporterSources} -type f | wc -l)" -eq 11
  mkdir -p "$out" "$PWD/probe/home"
  cd probe
  exporter=${specExporter}/bin/cuestacean-spec-export
  oracle=${goCue}/bin/cue
  compiler=${executor}/bin/bootstrap-codegen
  driver=${nativeCodegenCore}/bin/bootstrap-lower-codegen
  jq=${pkgs.jq}/bin/jq
  rustfmt=${pkgs.rustfmt}/bin/rustfmt
  for tool in "$exporter" "$oracle" "$compiler" "$driver" "$jq" "$rustfmt"; do
    test -f "$tool" && test -r "$tool" && test -x "$tool"
    case "$tool" in /*) ;; *) exit 1 ;; esac
  done
  native() { env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$@"; }
  cue() { env -i HOME="$PWD/home" PATH=/nonexistent "$oracle" "$@"; }
  query() { env -i HOME="$PWD/home" PATH=/nonexistent "$jq" "$@"; }
  json() { query -S .; }
  format() { env -i HOME="$PWD/home" PATH=/nonexistent "$rustfmt" --edition 2024; }
  place() { cue import -f -p bootstrap -l "$1:" -o "$3" "$2"; }
  bounded() { for input in "$@"; do test "$(wc -c < "$input")" -le 65536; done; }
  ${pkgs.lib.removeSuffix "\n" oracleRoutes.setup}
  ${pkgs.lib.removeSuffix "\n" (import ./instruction-operand-cases-materialize.nix)}
  ${pkgs.lib.removeSuffix "\n" oracleRoutes.policy}
  ${pkgs.lib.removeSuffix "\n" (
    import ./instruction-operand-cases-mutations.nix {
      inherit bootstrapRoot;
      groupSources = group.sources;
    }
  )}
  cmp canonical/forward-first.json ${group.artifact}/operand-cases.json
  test "$(wc -c < canonical/forward-first.json)" -eq 4549
  test "$(wc -c < canonical/go-group.json)" -eq 6821
  json < ${jsonExports}/lowering.json > canonical/bundle.json
  cmp canonical/bundle.json canonical/native-forward.json
  right=canonical/placed-right.cue; operand=canonical/placed-operand.cue; group=canonical/placed-group.cue; context=canonical/context.cue
  consume_operand() { policy forward; }
  ${instructionGroupConsumerProbe}
  consume_core() { policy forward; }
  ${instructionRuntimeConsumerProbe}
  ${pkgs.lib.removeSuffix "\n" (import ./instruction-operand-cases-rejection-checks.nix)}
  ${pkgs.lib.optionalString candidate "rm \"$staged_bridge\"\n"}cp -R . "$out/evidence"
  rm -rf "$out/evidence/home"
  cp ${group.buildClosure}/store-paths "$out/native-build-paths"
  cp ${group.buildClosure}/registration "$out/native-build-registration"
  printf '%s\n' ${specExporter.drvPath} ${group.artifact.drvPath} > "$out/native-build-roots"
''
