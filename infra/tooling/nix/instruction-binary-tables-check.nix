# Independent instruction binary table verification.
{
  pkgs,
  bootstrapRoot,
  tables,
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
  rightFieldConsumerProbe,
  instructionOperandConsumerProbe,
  instructionCoreConsumerProbe,
  instructionRuntimeConsumerProbe,
  instructionOverrideFixtures,
  loweringNames,
  candidateCue ? null,
}:
let
  inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
  candidate = candidateCue != null;
  name =
    if candidate then
      "cue-v018-candidate-instruction-binary-tables"
    else
      "cuestacean-native-instruction-binary-tables-verification";
  # The reviewed denylist already includes the source drv; candidate adds it via the helper.
  sourceDrvAndCandidate = if candidate then extraForbidden else " ${pkgs.cue.src.drvPath}";
  fullInstruction = if candidate then "full_instruction" else "cue";
in
pkgs.runCommand name { } ''
  set -euo pipefail
  for forbidden in ${pkgs.cue} ${pkgs.cue.drvPath} ${pkgs.cue.src}${sourceDrvAndCandidate} \
    ${jsonExports} ${jsonExports.drvPath} \
    ${executor} ${executor.drvPath} \
    ${legacyCodegenSeed} ${legacyCodegenSeed.drvPath} \
    ${codegenSeed} ${codegenSeed.drvPath} \
    ${defaultObserver} ${defaultObserver.drvPath} \
    ${nativeInstructionCodegen} ${nativeInstructionCodegen.drvPath} \
    ${defaultTrace} ${defaultTrace.drvPath}; do
    if grep -Fx "$forbidden" ${tables.buildClosure}/store-paths; then
      echo "forbidden binary table construction dependency: $forbidden" >&2; exit 1
    fi
  done
  test "$(find ${tables.sources} -type f | wc -l)" -eq 2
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
  query() { env -i HOME="$PWD/home" PATH=/nonexistent "$jq" "$@"; }
  format() { env -i HOME="$PWD/home" PATH=/nonexistent "$rustfmt" --edition 2024; }
  generate() { env -i HOME="$PWD/home" PATH=/nonexistent "$codegen" "$@" | format; }
  native() { env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" native-policy-package.cue "$1"; }
  ${pkgs.lib.removeSuffix "\n" oracleComparisons}
  native instruction-binary-tables.cue > tables.json
  cmp tables.json ${tables.artifact}/instruction-binary-tables.json
  test "$(wc -c < tables.json)" -eq 1429
  # Independent complete contract tree, not projected from any producer.
  query -n '
    [["index","index"],["difference","difference"],["product","product"],
     ["divide","divide"],["modulo","modulo"],["quotient","quotient"],
     ["recordIndex","record_index"],["listIndex","list_index"],
     ["logicalAnd","logical_and"],["logicalOr","logical_or"],["equal","equal"]]
    | {aliases:(map({key:.[0],value:"binaryRuntime"})|from_entries),
       select:{op:"select",field:"op",cases:(map({key:.[0],
         value:{op:"text",value:("runtime::"+.[1])}})|from_entries)}}' | json > expected.json
  cmp tables.json expected.json
  place tables.json placed.cue
  consume_right() { policy placed.cue right-backfill.cue; }
  ${rightFieldConsumerProbe}
  consume_operand() { consume_right; }
  ${instructionOperandConsumerProbe}
  consume_core() { policy placed.cue "$selector"; }
  ${instructionCoreConsumerProbe}
  ${instructionRuntimeConsumerProbe}
  for context in lowering tests/valid/lowering-left-twice tests/valid/lowering-reverse; do
    case "$context" in lowering) source="$selector" ;; *) source=${instructionOverrideFixtures}/"$(basename "$context").cue" ;; esac
    name=$(basename "$context")
    policy placed.cue "$source" | json > "$name.json"
    raw instruction-binary-tables.cue "$source" | json > "$name-raw.json"
    cmp "$name.json" "$name-raw.json"
    cmp "$name.json" ${jsonExports}/"$context.json"
    core_gate
    gate placed.cue
    right_gate
    runtime_gate placed.cue
    module_gate "$text" "$first" "$step"
    ${fullInstruction} export "$module" "$source" placed.cue "$step" "$first" "$text" "$unary" "$runtime" "$group" "$operand" "$right" "$core" "$bridge" "$schema" | json > reversed.json
    cmp "$name.json" reversed.json
  done
  ${pkgs.lib.removeSuffix "\n" (
    import ./instruction-binary-tables-gates.nix { inherit fullInstruction; }
  )}
  ${pkgs.lib.removeSuffix "\n" (import ./instruction-binary-tables-mutations.nix)}
  for control in lowering lowering-left-twice lowering-reverse; do
    generate ${jsonExports}/evaluation.json "$control.json" > "$control.rs"
    case "$control" in lowering) golden=evaluation ;; *) golden=evaluation-''${control#lowering-} ;; esac
    cmp "$control.rs" ${bootstrapRoot + "/generated"}/"$golden.rs"
  done
  generate ${
    bootstrapRoot + "/executor/tests/fixtures/codegen-escaped-rules.json"
  } lowering.json > escaped.rs
  cmp escaped.rs ${bootstrapRoot + "/generated/codegen-escaped-rules.rs"}
  for policyName in ${loweringNames}; do
    name=$(basename "$policyName")
    env -i HOME="$PWD/home" PATH=/nonexistent "$driver" ${jsonExports}/"$policyName.json" | format > "$name.rs"
    cmp "$name.rs" ${bootstrapRoot + "/generated"}/"$name.rs"
  done
  cp tables.json expected.json lowering*.json last-next*.json first-previous*.json \
    key-* method-* affix-* key.rs method.rs affix.rs "$out/"
  cp ${tables.buildClosure}/store-paths "$out/native-build-paths"
  cp ${tables.buildClosure}/registration "$out/native-build-registration"
  printf '%s\n' ${specExporter.drvPath} ${tables.artifact.drvPath} > "$out/native-build-roots"
''
