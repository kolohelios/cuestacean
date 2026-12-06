# Independent instruction module-controls verification.
{
  pkgs,
  bootstrapRoot,
  controls,
  exporterSources,
  jsonExports,
  executor,
  legacyCodegenSeed,
  codegenSeed,
  defaultObserver,
  nativeInstructionCodegen,
  defaultTrace,
  specExporter,
  nativeCodegenCore,
  instructionOperandConsumer,
  instructionCoreConsumer,
  rightFieldConsumerProbe,
  instructionOperandConsumerProbe,
  instructionCoreConsumerProbe,
  instructionRuntimeConsumerProbe,
  loweringNames,
  candidateCue ? null,
}:
let
  inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
  candidate = candidateCue != null;
  name =
    if candidate then
      "cue-v018-candidate-instruction-module-controls"
    else
      "cuestacean-native-instruction-module-controls-verification";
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
    if grep -Fx "$forbidden" ${controls.buildClosure}/store-paths; then
      echo "forbidden module controls construction dependency: $forbidden" >&2; exit 1
    fi
  done
  test "$(find ${controls.sources} -type f | wc -l)" -eq 4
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
  json() { env -i HOME="$PWD/home" PATH=/nonexistent "$jq" -S .; }
  format() { env -i HOME="$PWD/home" PATH=/nonexistent "$rustfmt" --edition 2024; }
  generate() { env -i HOME="$PWD/home" PATH=/nonexistent "$codegen" "$@" | format; }
  native() { env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$1" "$2"; }
  place() { cue import -f -p bootstrap -l "#InstructionModule$2:" -o "$3" "$1"; }
  ${pkgs.lib.removeSuffix "\n" (
    import ./instruction-module-controls-oracle.nix {
      inherit instructionOperandConsumer instructionCoreConsumer;
      inherit pkgs candidate bootstrapRoot;
      controlSources = controls.sources;
    }
  )}
  for kind in first step; do
    native "instruction-module-$kind.cue" "instruction-module-$kind-export.cue" > "$kind.json"
    cmp "$kind.json" ${controls.artifact}/"$kind.json"
    cue export "instruction-module-$kind.cue" "instruction-module-$kind-export.cue" | json > oracle.json
    cmp "$kind.json" oracle.json
  done
  printf '%s\n' '{"op":"firstRule"}' | json > expected-first.json
  printf '%s\n' '{"op":"nextRule"}' | json > expected-step.json
  cmp first.json expected-first.json
  cmp step.json expected-step.json
  place first.json First first-placed.cue
  place step.json Step step-placed.cue
  consume_right() { selected right-backfill.cue; }
  ${rightFieldConsumerProbe}
  consume_operand() { consume_right; }
  ${instructionOperandConsumerProbe}
  consume_core() { selected "$selector"; }
  ${instructionCoreConsumerProbe}
  ${instructionRuntimeConsumerProbe}
  if grep -E '#InstructionModule(First|Step)' "$schema"; then exit 1; fi
  selected "$selector" | json > canonical.json
  raw "$selector" | json > raw.json
  cmp canonical.json raw.json
  cmp canonical.json ${jsonExports}/lowering.json
  controlProviders=(first-placed.cue step-placed.cue)
  binary_export "$selector" step-placed.cue first-placed.cue "$unary" "$text" "$bridge" "$schema" | json > reversed.json
  cmp canonical.json reversed.json
  for control in left-twice reverse; do
    context=${bootstrapRoot + "/tests/valid"}/lowering-"$control.cue"
    raw "$context" | json > "$control.json"
    controlProviders=("$first" "$step")
    binary_export "$context" "$step" "$first" "$unary" "$text" "$bridge" "$schema" | json > reversed.json
    cmp "$control.json" reversed.json
    cmp "$control.json" ${jsonExports}/tests/valid/lowering-"$control.json"
    generate ${jsonExports}/evaluation.json "$control.json" > "evaluation-$control.rs"
    cmp "evaluation-$control.rs" ${bootstrapRoot + "/generated"}/evaluation-"$control.rs"
  done
  if selected ${
    bootstrapRoot + "/tests/valid/lowering-reverse.cue"
  } > failed.json 2> failed.err; then exit 1; fi
  test ! -s failed.json && test -s failed.err
  grep -F 'conflicting values' failed.err
  ${pkgs.lib.removeSuffix "\n" (
    import ./instruction-module-controls-rejection-checks.nix { inherit candidate; }
  )}
  ${pkgs.lib.removeSuffix "\n" (import ./instruction-module-controls-mutations.nix)}
  generate ${jsonExports}/evaluation.json canonical.json > evaluation.rs
  cmp evaluation.rs ${bootstrapRoot + "/generated/evaluation.rs"}
  generate ${
    bootstrapRoot + "/executor/tests/fixtures/codegen-escaped-rules.json"
  } canonical.json > escaped.rs
  cmp escaped.rs ${bootstrapRoot + "/generated/codegen-escaped-rules.rs"}
  for policy in ${loweringNames}; do
    name=$(basename "$policy")
    env -i HOME="$PWD/home" PATH=/nonexistent "$driver" ${jsonExports}/"$policy.json" | format > "$name.rs"
    cmp "$name.rs" ${bootstrapRoot + "/generated"}/"$name.rs"
  done
  cp first.json step.json canonical.json left-twice.json reverse.json *-expected.rs first-next.rs last-previous.rs last-next.rs first-previous.rs "$out/"
  cp ${controls.buildClosure}/store-paths "$out/native-build-paths"
  cp ${controls.buildClosure}/registration "$out/native-build-registration"
  printf '%s\n' ${specExporter.drvPath} ${controls.artifact.drvPath} > "$out/native-build-roots"
''
