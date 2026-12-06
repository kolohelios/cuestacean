# Independent verification of canonical and raw AST integer policy routes.
{
  pkgs,
  bootstrapRoot,
  astIntegerPolicy,
  specExporter,
  jsonExports,
  executor,
  defaultObserver,
  defaultTrace,
  builderNames,
  candidateCue ? null,
}:
let
  inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
  name =
    if candidateCue == null then
      "cuestacean-native-ast-integer-policy-verification"
    else
      "cue-v018-candidate-ast-integer-policy";
in
pkgs.runCommand name
  {
    nativeBuildInputs = [
      pkgs.jq
      pkgs.rustfmt
    ];
  }
  ''
    set -euo pipefail
    # This check may use Go CUE and the executor; construction may not.
    for forbidden in ${pkgs.cue} ${pkgs.cue.drvPath} ${pkgs.cue.src}${extraForbidden} \
      ${jsonExports} ${jsonExports.drvPath} \
      ${executor} ${executor.drvPath} \
      ${defaultObserver} ${defaultObserver.drvPath} \
      ${defaultTrace} ${defaultTrace.drvPath}; do
      if grep -Fx "$forbidden" ${astIntegerPolicy.buildClosure}/store-paths; then
        echo "forbidden integer-policy construction dependency: $forbidden" >&2
        exit 1
      fi
    done
    mkdir -p "$out" "$PWD/probe/home"
    cd probe
    exporter=${specExporter}/bin/cuestacean-spec-export
    oracle=${goCue}/bin/cue
    codegen=${executor}/bin/bootstrap-ast-codegen
    for binary in "$exporter" "$oracle" "$codegen"; do
      test -r "$binary" && test -x "$binary"
      case "$binary" in /*) ;; *) exit 1 ;; esac
    done
    native() { env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$@"; }
    cue() { env -i HOME="$PWD/home" PATH=/nonexistent "$oracle" "$@"; }
    generate() {
      env -i HOME="$PWD/home" PATH=/nonexistent "$codegen" "$@" | rustfmt --edition 2024
    }
    no_export() {
      if cue export "$@" > failed.json 2> failed.err; then
        echo "unexpected concrete policy" >&2; exit 1
      fi
      test ! -s failed.json && test -s failed.err
    }
    cp ${astIntegerPolicy.sources}/native-policy-package.cue renamed-package.cue
    cp ${astIntegerPolicy.sources}/ast-integer-policy.cue renamed-owner.cue
    # Complete independent answers; neither is a construction input.
    answer='{"cases":{"integer":{"op":"concat","parts":[{"op":"text","value":"Value::from("},{"op":"signed","field":"value"},{"op":"text","value":"i64)"}]}}}'
    printf '%s\n' "$answer" | jq -S . > expected.json
    native renamed-package.cue renamed-owner.cue > default.json
    native renamed-owner.cue renamed-package.cue > reversed.json
    cmp default.json reversed.json
    cmp default.json expected.json
    cmp default.json ${astIntegerPolicy.artifact}/ast-integer-policy.json
    cue export renamed-package.cue renamed-owner.cue | jq -S . > oracle.json
    cmp default.json oracle.json

    # Both forced paths still observe the RAW preference, in two files.
    printf 'package bootstrap\n{cases:{integer:{op:"text",value:"Value::from(99i64)"}}}\n' > forced.cue
    native renamed-owner.cue forced.cue > forced.json
    printf '%s\n' '{"cases":{"integer":{"op":"text","value":"Value::from(99i64)"}}}' | jq -S . > expected-forced.json
    cmp forced.json expected-forced.json
    cue export renamed-owner.cue forced.cue | jq -S . > oracle-forced.json
    cmp forced.json oracle-forced.json
    printf 'package bootstrap\n{cases:{integer:{op:"text"}}}\n' > incomplete.cue
    if native renamed-owner.cue incomplete.cue > incomplete.json 2> incomplete.err; then exit 1; fi
    test ! -s incomplete.json
    grep -F 'incomplete export demand' incomplete.err
    no_export renamed-owner.cue incomplete.cue
    cue eval renamed-owner.cue incomplete.cue > /dev/null

    schema=${bootstrapRoot + "/schema.cue"}
    fragments=${bootstrapRoot + "/ast-lowering-fragments.cue"}
    body=${bootstrapRoot + "/ast-lowering-body.cue"}
    selector=${bootstrapRoot + "/ast-lowering.cue"}
    # Whole policies, under the existing canonicalization, not subtrees.
    cue export "$schema" "$fragments" "$body" "$selector" renamed-owner.cue | jq -S . > raw-policy.json
    cue export "$schema" "$fragments" "$body" "$selector" \
      ${astIntegerPolicy.artifact}/ast-integer-policy.json | jq -S . > assembled-policy.json
    cmp raw-policy.json assembled-policy.json
    cmp assembled-policy.json ${jsonExports}/ast-lowering.json
    no_export "$schema" "$fragments" "$body" "$selector"
    cp failed.err missing-provider.err
    grep -F 'incomplete value' missing-provider.err
    no_export "$schema" "$fragments" "$body" "$selector" renamed-owner.cue incomplete.cue
    cue eval "$schema" "$fragments" "$body" "$selector" renamed-owner.cue incomplete.cue > /dev/null
    no_export "$schema" "$fragments" "$body" "$selector" \
      ${astIntegerPolicy.artifact}/ast-integer-policy.json forced.cue
    cue export "$schema" "$fragments" "$body" renamed-owner.cue \
      ${bootstrapRoot + "/tests/valid/ast-lowering-forced.cue"} | jq -S . > forced-policy.json
    cmp forced-policy.json ${jsonExports}/tests/valid/ast-lowering-forced.json
    generate ${jsonExports}/tests/valid/ast-literal.json forced-policy.json > forced.rs
    cmp forced.rs ${bootstrapRoot + "/generated/ast-forced-integer.rs"}
    for builder in ${builderNames}; do
      name=$(basename "$builder")
      generate ${jsonExports}/"$builder.json" assembled-policy.json > "$name.rs"
      cmp "$name.rs" ${bootstrapRoot + "/generated"}/"$name.rs"
    done

    # Verifier-only source mutation. BOTH alternatives remain in place;
    # preferred source data must affect native JSON, full policy and Rust.
    substitute renamed-owner.cue variant.cue \
      --replace-fail 'Value::from(' 'Value::from(1 + '
    native renamed-package.cue variant.cue > variant.json
    printf '%s\n' '{"cases":{"integer":{"op":"concat","parts":[{"op":"text","value":"Value::from(1 + "},{"op":"signed","field":"value"},{"op":"text","value":"i64)"}]}}}' | jq -S . > expected-variant.json
    cmp variant.json expected-variant.json
    if cmp -s default.json variant.json; then exit 1; fi
    cue export renamed-package.cue variant.cue | jq -S . > oracle-variant.json
    cmp variant.json oracle-variant.json
    cue export "$schema" "$fragments" "$body" "$selector" variant.json | jq -S . > variant-policy.json
    cue export "$schema" "$fragments" "$body" "$selector" variant.cue | jq -S . > raw-variant-policy.json
    cmp variant-policy.json raw-variant-policy.json
    if cmp -s assembled-policy.json variant-policy.json; then exit 1; fi
    generate ${jsonExports}/tests/valid/ast-literal.json variant-policy.json > variant.rs
    printf '%s\n' \
      '// Generated by bootstrap-ast-codegen. Do not edit by hand.' \
      'use serde_json::Value;' \
      'pub fn build() -> Value {' \
      '    Value::from(1 + 7i64)' \
      '}' > expected-variant.rs
    cmp variant.rs expected-variant.rs
    cp default.json forced.json incomplete.err missing-provider.err \
      raw-policy.json assembled-policy.json variant.json variant-policy.json variant.rs "$out/"
    cp ${astIntegerPolicy.buildClosure}/store-paths "$out/native-build-paths"
    cp ${astIntegerPolicy.buildClosure}/registration "$out/native-build-registration"
    printf '%s\n' ${specExporter.drvPath} ${astIntegerPolicy.artifact.drvPath} > "$out/native-build-roots"
  ''
