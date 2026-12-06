# Independent instruction right-field verification.
{
  pkgs,
  bootstrapRoot,
  rightField,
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
  instructionCoreConsumerProbe,
  instructionRuntimeConsumerProbe,
  instructionOperandConsumerProbe,
  loweringNames,
  candidateCue ? null,
}:
let
  inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
  candidate = candidateCue != null;
  name =
    if candidate then
      "cue-v018-candidate-instruction-right-field"
    else
      "cuestacean-native-instruction-right-field-verification";
  # The candidate denylist already includes the reviewed source drv.
  forbiddenSourceDrvs = if candidate then extraForbidden else " ${pkgs.cue.src.drvPath}";
  leftTwice = bootstrapRoot + "/tests/valid/lowering-left-twice.cue";
  conflictCheck =
    if candidate then
      ''
        rm -f full-export-started
        status=0
        policy selected.cue ${leftTwice} forward > selected-conflict.json 2> selected-conflict.err || status=$?
        test "$status" -eq 1 && test -f full-export-started && test ! -s selected-conflict.json || exit 1
        IFS= read -r heading < selected-conflict.err
        test "$heading" = 'cases.sum.args.1.value.value.field: conflicting values "right" and "left":'
        printf '%s\n' "$heading"
        rm instruction-right-field-conflict.cue
      ''
    else
      ''
        if policy selected.cue ${leftTwice} forward > selected-conflict.json 2> selected-conflict.err; then exit 1; fi
        test ! -s selected-conflict.json && test -s selected-conflict.err
        grep -F 'conflicting values' selected-conflict.err
      '';
  discardStagedBridge = pkgs.lib.optionalString candidate ''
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
    if grep -Fx "$forbidden" ${rightField.buildClosure}/store-paths; then
      echo "forbidden right-field construction dependency: $forbidden" >&2; exit 1
    fi
  done
  test "$(find ${rightField.sources} -type f | wc -l)" -eq 2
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
  native() { env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$@"; }
  place() { cue import -f -p bootstrap -l '#InstructionRightField:' -o "$2" "$1"; }
  ${pkgs.lib.removeSuffix "\n" (
    import ./instruction-right-field-oracle.nix {
      inherit instructionCoreConsumer instructionRuntimeConsumer;
      inherit
        pkgs
        bootstrapRoot
        candidate
        leftTwice
        ;
      rightFieldSources = rightField.sources;
    }
  )}
  native "$owner" "$rightSelector" > right.json
  native "$rightSelector" "$owner" > right-reversed.json
  native "$owner" "$rightSelector" > right-repeat.json
  printf '%s\n' '{"field":"right"}' | json > right-expected.json
  cue export "$owner" "$rightSelector" | json > right-oracle.json
  for result in right-reversed right-repeat right-expected right-oracle; do cmp right.json "$result.json"; done
  cmp right.json ${rightField.artifact}/right-field.json
  test "$(wc -c < right.json)" -eq 23
  place right.json selected.cue
  consume_core() { policy "$owner" "$selector" forward; }
  ${instructionCoreConsumerProbe}
  ${instructionRuntimeConsumerProbe}
  consume_operand() { policy "$owner" "$selector" forward; }
  ${instructionOperandConsumerProbe}
  policy selected.cue "$selector" forward | json > canonical.json
  policy "$owner" "$selector" reverse | json > canonical-raw.json
  cmp canonical.json canonical-raw.json
  cmp canonical.json ${jsonExports}/lowering.json
  # Arbitrary names and ordinary literals use the SAME existing profile.
  printf '%s\n' 'package arbitrary' '#Pick: {answer: "cold" | *"warm"}' > arbitrary.cue
  printf '%s\n' 'package arbitrary' '#Pick' > arbitrary-export.cue
  native arbitrary.cue arbitrary-export.cue > arbitrary.json
  native arbitrary-export.cue arbitrary.cue > arbitrary-reversed.json
  printf '%s\n' '{"answer":"warm"}' | json > arbitrary-expected.json
  cmp arbitrary.json arbitrary-expected.json
  cmp arbitrary.json arbitrary-reversed.json
  ${pkgs.lib.removeSuffix "\n" (import ./instruction-right-field-expectations.nix)}
  ${pkgs.lib.removeSuffix "\n" (import ./instruction-right-field-mutations.nix)}
  ${pkgs.lib.removeSuffix "\n" (
    import ./instruction-right-field-rejection-checks.nix { inherit candidate; }
  )}
  for control in left-twice reverse; do
    context=${bootstrapRoot + "/tests/valid"}/lowering-"$control.cue"
    cp "$context" "$control-context.cue"
    policy "$owner" "$context" forward | json > "$control.json"
    policy "$owner" "$context" reverse | json > "$control-reversed.json"
    cmp "$control.json" "$control-reversed.json"
    cmp "$control.json" ${jsonExports}/tests/valid/lowering-"$control.json"
    generate ${jsonExports}/evaluation.json "$control.json" > "evaluation-$control.rs"
    cmp "evaluation-$control.rs" ${bootstrapRoot + "/generated"}/evaluation-"$control.rs"
  done
  ${pkgs.lib.removeSuffix "\n" conflictCheck}
  # Both mixed cursor contexts retain the existing output exactly.
  for state in last-next first-previous; do
    case "$state" in last-next) initial=lastRule; advance=nextRule ;; first-previous) initial=firstRule; advance=previousRule ;; esac
    printf '%s\n' 'package bootstrap' "#InstructionLowering & {module:[_,{op:\"$initial\"},{body:[_,_,_,_,{op:\"$advance\"}]},_]}" > "$state.cue"
    policy "$owner" "$state.cue" forward | json > "$state.json"
    policy selected.cue "$state.cue" reverse | json > "$state-selected.json"
    cmp "$state.json" "$state-selected.json"
  done
  generate ${jsonExports}/evaluation.json canonical.json > evaluation.rs
  cmp evaluation.rs ${bootstrapRoot + "/generated/evaluation.rs"}
  generate ${jsonExports}/tests/valid/evaluation-left-twice.json canonical.json > rules-left-twice.rs
  cmp rules-left-twice.rs ${bootstrapRoot + "/generated/evaluation-left-twice.rs"}
  generate ${
    bootstrapRoot + "/executor/tests/fixtures/codegen-escaped-rules.json"
  } canonical.json > escaped.rs
  cmp escaped.rs ${bootstrapRoot + "/generated/codegen-escaped-rules.rs"}
  for policyName in ${loweringNames}; do
    name=$(basename "$policyName")
    env -i HOME="$PWD/home" PATH=/nonexistent "$driver" ${jsonExports}/"$policyName.json" | format > "$name.rs"
    cmp "$name.rs" ${bootstrapRoot + "/generated"}/"$name.rs"
  done
  ${discardStagedBridge}cp -R . "$out/evidence"
  rm -rf "$out/evidence/home"
  cp ${rightField.buildClosure}/store-paths "$out/native-build-paths"
  cp ${rightField.buildClosure}/registration "$out/native-build-registration"
  printf '%s\n' ${specExporter.drvPath} ${rightField.artifact.drvPath} > "$out/native-build-roots"
''
