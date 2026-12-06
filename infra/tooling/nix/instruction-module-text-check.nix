# Independent instruction module-text verification.
{
  pkgs,
  bootstrapRoot,
  moduleText,
  exporterSources,
  jsonExports,
  executor,
  legacyCodegenSeed,
  codegenSeed,
  defaultObserver,
  nativeInstructionCodegen,
  defaultTrace,
  specExporter,
  instructionOperandConsumer,
  instructionCoreConsumer,
  rightFieldConsumerProbe,
  instructionOperandConsumerProbe,
  instructionCoreConsumerProbe,
  instructionRuntimeConsumerProbe,
  overrideFixtures,
  candidateCue ? null,
}:
let
  inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
  candidate = candidateCue != null;
  name =
    if candidate then
      "cue-v018-candidate-instruction-module-text"
    else
      "cuestacean-native-instruction-module-text-verification";
  # For the candidate, extraForbidden already includes the reviewed source drv.
  forbiddenSourceDrvs = if candidate then extraForbidden else " ${pkgs.cue.src.drvPath}";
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
    if grep -Fx "$forbidden" ${moduleText.buildClosure}/store-paths; then
      echo "forbidden module text construction dependency: $forbidden" >&2; exit 1
    fi
  done
  test "$(find ${moduleText.sources} -type f | wc -l)" -eq 2
  test "$(find ${exporterSources} -type f | wc -l)" -eq 11
  mkdir -p "$out" "$PWD/probe/home"
  cd probe
  exporter=${specExporter}/bin/cuestacean-spec-export
  oracle=${goCue}/bin/cue
  codegen=${executor}/bin/bootstrap-codegen
  jq=${pkgs.jq}/bin/jq
  rustfmt=${pkgs.rustfmt}/bin/rustfmt
  for binary in "$exporter" "$oracle" "$codegen" "$jq" "$rustfmt"; do
    test -f "$binary" && test -r "$binary" && test -x "$binary"
    case "$binary" in /*) ;; *) exit 1 ;; esac
  done
  cue() { env -i HOME="$PWD/home" PATH=/nonexistent "$oracle" "$@"; }
  json() { env -i HOME="$PWD/home" PATH=/nonexistent "$jq" -S .; }
  format() { env -i HOME="$PWD/home" PATH=/nonexistent "$rustfmt" --edition 2024; }
  generate() { env -i HOME="$PWD/home" PATH=/nonexistent "$codegen" "$@" | format; }
  ${pkgs.lib.removeSuffix "\n" (
    import ./instruction-module-text-oracle.nix {
      inherit instructionOperandConsumer instructionCoreConsumer;
      inherit pkgs candidate bootstrapRoot;
      textSources = moduleText.sources;
    }
  )}
  native "$helper" > text.json
  cmp text.json ${moduleText.artifact}/instruction-module-text.json
  cue export "$helper" "$textSelector" | json > oracle.json
  cmp text.json oracle.json
  place text.json
  consume_right() { complete right-backfill.cue; }
  ${rightFieldConsumerProbe}
  consume_operand() { consume_right; }
  ${instructionOperandConsumerProbe}
  consume_core() { complete "$selector"; }
  ${instructionCoreConsumerProbe}
  ${instructionRuntimeConsumerProbe}
  if grep -F '#InstructionModuleText' "$schema"; then
    echo 'instruction module text collides with the existing schema' >&2; exit 1
  fi
  for context in lowering tests/valid/lowering-left-twice tests/valid/lowering-reverse; do
    case "$context" in lowering) source="$selector" ;; *) source=${overrideFixtures}/"$(basename "$context").cue" ;; esac
    name=$(basename "$context")
    raw "$source" | json > "$name-raw.json"
    complete "$source" | json > "$name.json"
    textProviders=(placed.cue)
    binary_export "$source" placed.cue "$stepOwner" "$firstOwner" "$unary" "$bridge" "$schema" | json > "$name-reversed.json"
    cmp "$name-raw.json" "$name.json"
    cmp "$name-reversed.json" "$name.json"
    cmp "$name.json" ${jsonExports}/"$context.json"
  done
  generate ${jsonExports}/evaluation.json lowering.json > evaluation.rs
  cmp evaluation.rs ${bootstrapRoot + "/generated/evaluation.rs"}
  for control in left-twice reverse; do
    generate ${jsonExports}/evaluation.json "lowering-$control.json" > "evaluation-$control.rs"
    cmp "evaluation-$control.rs" ${bootstrapRoot + "/generated"}/evaluation-"$control.rs"
  done
  ${pkgs.lib.removeSuffix "\n" (
    import ./instruction-module-text-rejection-checks.nix { inherit candidate; }
  )}
  ${pkgs.lib.removeSuffix "\n" (import ./instruction-module-text-mutations.nix)}
  cp text.json lowering*.json evaluation*.rs header*.rs footer*.rs "$out/"
  cp ${moduleText.buildClosure}/store-paths "$out/native-build-paths"
  cp ${moduleText.buildClosure}/registration "$out/native-build-registration"
  printf '%s\n' ${specExporter.drvPath} ${moduleText.artifact.drvPath} > "$out/native-build-roots"
''
