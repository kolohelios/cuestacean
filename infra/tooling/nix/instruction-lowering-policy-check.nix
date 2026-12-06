# Independent instruction policy attestation and verification wiring.
{
  pkgs,
  schema,
  nativePolicy,
  canonicalConsumer,
  coreConsumer,
  moduleConsumer,
  proofConsumer,
  exporterSources,
  canonicalSources,
  specExporter,
  jsonExports,
  executor,
  legacyCodegenSeed,
  codegenSeed,
  defaultObserver,
  defaultTrace,
  nativeInstructionCodegen,
  nativeCodegenCore,
  nativeInstructionOperandCases,
  nativeInstructionBinaryTables,
  nativeInstructionBinaryRuntime,
  nativeInstructionCoreCases,
  nativeInstructionUnaryTables,
  nativeInstructionModule,
  candidateCue ? null,
}:
let
  inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
  candidate = candidateCue != null;
  name =
    if candidate then
      "cue-v018-candidate-instruction-lowering-policy"
    else
      "cuestacean-native-instruction-lowering-policy-verification";
  stage = pkgs.lib.optionalString candidate ''
    bridge=${canonicalSources}/lowering-fragments.cue
    ${pkgs.lib.removeSuffix "\n" (import ./instruction-verifier-oracle.nix { inherit pkgs; })}
    stage_instruction_bridge
  '';
  fragment = path: pkgs.lib.removeSuffix "\n" (import path);
  evidence = ''
    ${fragment ./instruction-policy-expectations.nix}
    sources=${canonicalSources}
    ${coreConsumer}
    ${moduleConsumer}
    ${proofConsumer}
    ${pkgs.lib.removeSuffix "\n" (import ./instruction-policy-rebuild.nix { inherit candidate; })}
    ${pkgs.lib.removeSuffix "\n" (
      import ./instruction-policy-mutations.nix {
        inherit (nativePolicy) artifact;
        inherit jsonExports;
      }
    )}
    ${pkgs.lib.removeSuffix "\n" (
      import ./instruction-policy-context-checks.nix {
        inherit (nativePolicy) artifact;
        inherit candidate;
      }
    )}
    ${pkgs.lib.removeSuffix "\n" (
      import ./instruction-policy-rejection-checks.nix {
        inherit (nativePolicy) sources;
      }
    )}
    ${fragment ./instruction-policy-composition-checks.nix}
    cp -r canonical "$out/"
    cp orders trees composition-coverage composition-complete twice.json twice-expected.json required-slots "$out/"
    cp -r negative-* "$out/"
  '';
in
pkgs.runCommand name { } ''
  set -euo pipefail
  for forbidden in ${pkgs.cue} ${pkgs.cue.drvPath} ${pkgs.cue.src} ${pkgs.cue.src.drvPath}${extraForbidden} \
    ${schema} ${jsonExports} ${jsonExports.drvPath} \
    ${executor} ${executor.drvPath} \
    ${legacyCodegenSeed} ${legacyCodegenSeed.drvPath} \
    ${codegenSeed} ${codegenSeed.drvPath} \
    ${defaultObserver} ${defaultObserver.drvPath} \
    ${nativeInstructionCodegen} ${nativeInstructionCodegen.drvPath} \
    ${defaultTrace} ${defaultTrace.drvPath}; do
    if grep -Fx "$forbidden" ${nativePolicy.buildClosure}/store-paths; then
      echo "forbidden instruction policy construction dependency: $forbidden" >&2; exit 1
    fi
  done
  for dependency in ${nativeInstructionOperandCases.drvPath} \
    ${nativeInstructionBinaryTables.drvPath} ${nativeInstructionBinaryRuntime.drvPath} \
    ${nativeInstructionCoreCases.drvPath} ${nativeInstructionUnaryTables.drvPath} \
    ${nativeInstructionModule.drvPath}; do
    grep -Fx "$dependency" ${nativePolicy.buildClosure}/store-paths
  done
  # Bind the actual SAME whole providers at both construction use sites.
  for artifact in ${nativeInstructionBinaryTables}/instruction-binary-tables.json \
    ${nativeInstructionOperandCases}/operand-cases.json; do
    grep -F "$artifact" ${nativeInstructionBinaryRuntime.drvPath}
    grep -F "$artifact" ${nativePolicy.artifact.drvPath}
  done
  grep -F '${nativePolicy.artifact}/lowering.json' ${jsonExports.drvPath}
  test "$(find ${nativePolicy.sources} -type f | wc -l)" -eq 3
  test "$(find ${exporterSources} -type f | wc -l)" -eq 11
  mkdir -p "$out" probe/home
  cd probe
  exporter=${specExporter}/bin/cuestacean-spec-export
  oracle=${goCue}/bin/cue
  compiler=${executor}/bin/bootstrap-codegen
  driver=${nativeCodegenCore}/bin/bootstrap-lower-codegen
  jq=${pkgs.jq}/bin/jq
  queryTool=$jq
  for tool in "$exporter" "$oracle" "$compiler" "$driver" "$jq"; do
    test -f "$tool" && test -r "$tool" && test -x "$tool"
    case "$tool" in /*) ;; *) exit 1 ;; esac
  done
  ${nativePolicy.tools}
  query() { env -i HOME="$PWD/home" PATH=/nonexistent "$jq" "$@"; }
  cue() { env -i HOME="$PWD/home" PATH=/nonexistent "$oracle" "$@"; }
  ${stage}${canonicalConsumer}
  printf '%s\n' '${builtins.hashString "sha256" canonicalConsumer}' > "$out/executed-canonical-consumer-sha256"
  printf '%s\n' ${canonicalSources} > "$out/executed-canonical-source"
  # The following independent proof never enters the policy constructor.
  ${evidence}
  cp ${nativePolicy.buildClosure}/store-paths "$out/native-build-paths"
  cp ${nativePolicy.buildClosure}/registration "$out/native-build-registration"
  printf '%s\n' ${specExporter.drvPath} ${nativePolicy.artifact.drvPath} > "$out/native-build-roots"
''
