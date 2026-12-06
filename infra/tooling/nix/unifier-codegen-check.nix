# Only verification consumes feature tests and independent expected outputs.
{
  pkgs,
  unifyNames,
  unifier,
  sources,
  policies,
  featureTests,
  policyVerification,
  fullExecutor,
  jsonExports,
  extraForbidden ? "",
  legacyCodegenSeed,
  codegenSeed,
  defaultObserver,
  instructionCodegen,
  defaultTrace,
  core,
  scanner,
  bootstrapRoot,
}:
let
  closure = pkgs.closureInfo { rootPaths = [ unifier.drvPath ]; };
  featureClosure = pkgs.closureInfo { rootPaths = [ featureTests.drvPath ]; };
in
pkgs.runCommand "cuestacean-native-unify-codegen-verification"
  {
    nativeBuildInputs = [ pkgs.rustfmt ];
    inherit featureTests policyVerification fullExecutor;
  }
  ''
    set -euo pipefail
    mkdir -p "$out" "$TMPDIR/unifier-home"
    for tool in ${unifier}/bin/bootstrap-unify-codegen ${pkgs.rustfmt}/bin/rustfmt; do
      case "$tool" in /*) ;; *) echo "nonabsolute verifier tool: $tool" >&2; exit 1 ;; esac
      test -r "$tool" && test -x "$tool"
    done
    test -d "$featureTests" && test -d "$policyVerification" && test -d "$fullExecutor"
    find ${sources false} -type f | sort > "$out/constructor-source-paths"
    find ${sources true} -type f | sort > "$out/test-source-paths"
    test "$(wc -l < "$out/constructor-source-paths")" -eq 8
    test "$(wc -l < "$out/test-source-paths")" -eq 9
    printf '%s\n' meta-lowering.json unify-lowering.json > expected-policies
    find ${policies} -type f -printf '%f\n' | sort > "$out/policy-files"
    cmp expected-policies "$out/policy-files"
    for paths in ${closure}/store-paths ${featureClosure}/store-paths; do
      for forbidden in ${pkgs.cue} ${pkgs.cue.drvPath} ${pkgs.cue.src} ${pkgs.cue.src.drvPath} \
        ${jsonExports} ${jsonExports.drvPath} \
        ${fullExecutor} ${fullExecutor.drvPath} \
        ${legacyCodegenSeed} ${legacyCodegenSeed.drvPath} \
        ${codegenSeed} ${codegenSeed.drvPath} \
        ${defaultObserver} ${defaultObserver.drvPath} \
        ${instructionCodegen} ${instructionCodegen.drvPath} \
        ${defaultTrace} ${defaultTrace.drvPath}${extraForbidden}; do
        if grep -Fx "$forbidden" "$paths"; then
          echo "forbidden native unifier construction dependency: $forbidden" >&2; exit 1
        fi
      done
    done
    # The interpreted constructor consumes policy DATA, not sibling compilers.
    # Feature generation legitimately uses the native core lower compiler.
    for forbidden in ${core} ${core.drvPath} \
      ${scanner} ${scanner.drvPath}; do
      if grep -Fx "$forbidden" ${closure}/store-paths; then
        echo "sibling compiler in native unifier constructor: $forbidden" >&2; exit 1
      fi
    done
    test -x ${codegenSeed}/bin/bootstrap-unify-codegen
    generate() {
      env -i PATH=/nonexistent HOME="$TMPDIR/unifier-home" \
        ${unifier}/bin/bootstrap-unify-codegen "$@" | \
        env -i PATH=/nonexistent HOME="$TMPDIR/unifier-home" ${pkgs.rustfmt}/bin/rustfmt --edition 2024
    }
    for control in ${unifyNames}; do
      generate ${jsonExports}/"$control.json" > first.rs
      generate ${jsonExports}/"$control.json" > second.rs
      cmp first.rs second.rs
      cmp first.rs ${bootstrapRoot + "/generated"}/"$(basename "$control").rs"
      cp first.rs "$out/$(basename "$control").rs"
    done
    for pair in 'unify-lowering-permissive tests/valid/unify-equality-probe unify-permissive-bool' \
      'integer-kernel-alternate difference-control difference-as-product' \
      'division-kernel-alternate divide-control divide-as-quotient'; do
      read -r policy control golden <<< "$pair"
      generate ${jsonExports}/"$control.json" \
        ${jsonExports}/tests/valid/"$policy.json" > first.rs
      generate ${jsonExports}/"$control.json" \
        ${jsonExports}/tests/valid/"$policy.json" > second.rs
      cmp first.rs second.rs
      cmp first.rs ${bootstrapRoot + "/generated"}/"$golden.rs"
      cp first.rs "$out/$golden.rs"
    done
    # Independently predicted whole-source effects, verification inputs ONLY.
    for index in 0 1 2 3 4 5; do
      generate "$policyVerification/tiny.json" "$policyVerification/owner-$index.json" > first.rs
      generate "$policyVerification/tiny.json" "$policyVerification/owner-$index.json" > second.rs
      cmp first.rs second.rs
      cmp first.rs "$policyVerification/$index-expected.rs"
      cp first.rs "$out/owner-$index.rs"
    done
    cp ${closure}/store-paths "$out/native-build-paths"
    cp ${closure}/registration "$out/native-build-registration"
    printf '%s\n' ${unifier.drvPath} > "$out/native-build-roots"
    cp ${featureClosure}/store-paths "$out/feature-build-paths"
    cp ${featureClosure}/registration "$out/feature-build-registration"
    printf '%s\n' ${featureTests.drvPath} > "$out/feature-build-roots"
  ''
