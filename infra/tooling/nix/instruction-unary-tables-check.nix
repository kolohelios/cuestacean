# Independent instruction unary table verification.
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
  loweringNames,
  candidateCue ? null,
}:
let
  inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
  candidate = candidateCue != null;
  name =
    if candidate then
      "cue-v018-candidate-instruction-unary-tables"
    else
      "cuestacean-native-instruction-unary-tables-verification";
  fullInstruction = if candidate then "full_instruction" else "cue";
in
pkgs.runCommand name { } ''
  set -euo pipefail
  for forbidden in ${pkgs.cue} ${pkgs.cue.drvPath} ${pkgs.cue.src}${extraForbidden} \
    ${jsonExports} ${jsonExports.drvPath} \
    ${executor} ${executor.drvPath} \
    ${legacyCodegenSeed} ${legacyCodegenSeed.drvPath} \
    ${codegenSeed} ${codegenSeed.drvPath} \
    ${defaultObserver} ${defaultObserver.drvPath} \
    ${nativeInstructionCodegen} ${nativeInstructionCodegen.drvPath} \
    ${defaultTrace} ${defaultTrace.drvPath}; do
    if grep -Fx "$forbidden" ${tables.buildClosure}/store-paths; then
      echo "forbidden unary table construction dependency: $forbidden" >&2; exit 1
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
  native() { env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" native-policy-package.cue "$1"; }
  cue() { env -i HOME="$PWD/home" PATH=/nonexistent "$oracle" "$@"; }
  json() { env -i HOME="$PWD/home" PATH=/nonexistent "$jq" -S .; }
  format() { env -i HOME="$PWD/home" PATH=/nonexistent "$rustfmt" --edition 2024; }
  generate() { env -i HOME="$PWD/home" PATH=/nonexistent "$codegen" "$@" | format; }
  ${pkgs.lib.removeSuffix "\n" oracleComparisons}
  for control in left-twice reverse; do
    context=${bootstrapRoot + "/tests/valid"}/lowering-"$control.cue"
    raw "$context" | json > "raw-$control.json"
    complete tables.json "$context" | json > "$control.json"
    cmp "raw-$control.json" "$control.json"
    cmp "$control.json" ${jsonExports}/tests/valid/lowering-"$control.json"
    generate ${jsonExports}/evaluation.json "$control.json" > "evaluation-$control.rs"
    cmp "evaluation-$control.rs" ${bootstrapRoot + "/generated"}/evaluation-"$control.rs"
  done
  generate ${jsonExports}/evaluation.json complete.json > evaluation.rs
  cmp evaluation.rs ${bootstrapRoot + "/generated/evaluation.rs"}
  generate ${jsonExports}/tests/valid/evaluation-left-twice.json complete.json > rules-left-twice.rs
  cmp rules-left-twice.rs ${bootstrapRoot + "/generated/evaluation-left-twice.rs"}
  generate ${
    bootstrapRoot + "/executor/tests/fixtures/codegen-escaped-rules.json"
  } complete.json > escaped.rs
  cmp escaped.rs ${bootstrapRoot + "/generated/codegen-escaped-rules.rs"}
  # All six driver policies plus the retained compiled adversarial controls.
  for policy in ${loweringNames}; do
    name=$(basename "$policy")
    env -i HOME="$PWD/home" PATH=/nonexistent "$driver" ${jsonExports}/"$policy.json" | format > "$name.rs"
    cmp "$name.rs" ${bootstrapRoot + "/generated"}/"$name.rs"
  done
  no_export() {
    if complete "$@" > failed.json 2> failed.err; then exit 1; fi
    test ! -s failed.json && test -s failed.err
    grep -F 'incomplete value' failed.err
    core_gate || return
    binary_gate
    right_gate
    runtime_gate binary-placed.cue || return
    ${fullInstruction} eval "$module" "$schema" "$bridge" "$core" "$right" "$operand" "$group" "$runtime" "$moduleText" "$firstOwner" "$stepOwner" binary-placed.cue "$@" > /dev/null
  }
  no_export "$selector"
  env -i HOME="$PWD/home" PATH=/nonexistent "$jq" -c \
    '([.aliases | keys[] | ["aliases", .]] + [.cases | keys[] | ["cases", .]])[]' tables.json > slots
  test "$(wc -l < slots)" -eq 11
  while read -r slot; do
    env -i HOME="$PWD/home" PATH=/nonexistent "$jq" --argjson slot "$slot" 'delpaths([$slot])' tables.json > missing.json
    no_export missing.json "$selector"
  done < slots
  ${pkgs.lib.removeSuffix "\n" (import ./instruction-unary-tables-controls.nix)}
  cp tables.json complete.json left-twice.json reverse.json *-expected.rs key.rs method.rs affix.rs "$out/"
  cp ${tables.buildClosure}/store-paths "$out/native-build-paths"
  cp ${tables.buildClosure}/registration "$out/native-build-registration"
  printf '%s\n' ${specExporter.drvPath} ${tables.artifact.drvPath} > "$out/native-build-roots"
''
