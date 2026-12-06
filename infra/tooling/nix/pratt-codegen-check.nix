# Only verification consumes the profile overlays and independent expected outputs.
{
  pkgs,
  prattNames,
  filePrattNames,
  vetPrattNames,
  pratt,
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
  unifier,
  bootstrapRoot,
}:
let
  closure = pkgs.closureInfo { rootPaths = [ pratt.drvPath ]; };
  featureClosure = pkgs.closureInfo { rootPaths = [ featureTests.drvPath ]; };
in
pkgs.runCommand "cuestacean-native-pratt-codegen-verification"
  {
    nativeBuildInputs = [ pkgs.rustfmt ];
    inherit featureTests policyVerification fullExecutor;
  }
  ''
    set -euo pipefail
    mkdir -p "$out" "$TMPDIR/pratt-home"
    for tool in ${pratt}/bin/bootstrap-pratt-codegen ${pkgs.rustfmt}/bin/rustfmt; do
      case "$tool" in /*) ;; *) echo "nonabsolute verifier tool: $tool" >&2; exit 1 ;; esac
      test -f "$tool" && test -r "$tool" && test -x "$tool"
    done
    test -d "$featureTests" && test -d "$policyVerification" && test -d "$fullExecutor"
    printf '%s\n' executor/src/bin/bootstrap-pratt-codegen.rs executor/src/lowering.rs \
      executor/src/module.rs executor/src/pratt/compiler.rs executor/src/unification/kind.rs \
      native-pratt-codegen/Cargo.lock native-pratt-codegen/Cargo.toml \
      native-pratt-codegen/src/lib.rs > expected-sources
    (cd ${sources false}; find . -type f -printf '%P\n' | sort) > "$out/constructor-source-paths"
    cmp expected-sources "$out/constructor-source-paths"
    printf '%s\n' native-pratt-codegen/tests/compiler.rs >> expected-sources
    (cd ${sources true}; find . -type f -printf '%P\n' | sort) > "$out/test-source-paths"
    cmp expected-sources "$out/test-source-paths"
    printf '%s\n' meta-lowering.json pratt-lowering.json > expected-policies
    find ${policies} -type f -printf '%P\n' | sort > "$out/policy-files"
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
          echo "forbidden native Pratt construction dependency: $forbidden" >&2; exit 1
        fi
      done
    done
    # Feature generation legitimately uses the native core lower compiler.
    for forbidden in ${core} ${core.drvPath} \
      ${scanner} ${scanner.drvPath} \
      ${unifier} ${unifier.drvPath}; do
      if grep -Fx "$forbidden" ${closure}/store-paths; then
        echo "sibling compiler in native Pratt constructor: $forbidden" >&2; exit 1
      fi
    done
    test -x ${codegenSeed}/bin/bootstrap-pratt-codegen
    generate() {
      env -i PATH=/nonexistent HOME="$TMPDIR/pratt-home" \
        ${pratt}/bin/bootstrap-pratt-codegen "$@" | \
        env -i PATH=/nonexistent HOME="$TMPDIR/pratt-home" ${pkgs.rustfmt}/bin/rustfmt --edition 2024
    }
    for control in ${prattNames}; do
      generate ${jsonExports}/"$control.json" > first.rs
      generate ${jsonExports}/"$control.json" > second.rs
      cmp first.rs second.rs
      cmp first.rs ${bootstrapRoot + "/generated"}/"$(basename "$control").rs"
      cp first.rs "$out/$(basename "$control").rs"
    done
    # File-only policy is verification input, never a constructor input.
    for control in ${filePrattNames}; do
      generate ${jsonExports}/"$control.json" ${jsonExports}/file-pratt-lowering.json > first.rs
      generate ${jsonExports}/"$control.json" ${jsonExports}/file-pratt-lowering.json > second.rs
      cmp first.rs second.rs
      cmp first.rs ${bootstrapRoot + "/generated"}/"$control.rs"
      cp first.rs "$out/$control.rs"
    done
    for control in ${vetPrattNames}; do
      generate ${jsonExports}/"$control.json" ${jsonExports}/vet-pratt-lowering.json > first.rs
      generate ${jsonExports}/"$control.json" ${jsonExports}/vet-pratt-lowering.json > second.rs
      cmp first.rs second.rs
      cmp first.rs ${bootstrapRoot + "/generated"}/"$control.rs"
      cp first.rs "$out/$control.rs"
    done
    for repeat in 1 2; do
      generate ${jsonExports}/pratt.json \
        ${jsonExports}/tests/valid/pratt-lowering-no-increment.json > "$repeat.rs"
    done
    cmp 1.rs 2.rs
    cmp 1.rs ${bootstrapRoot + "/generated/pratt-no-increment.rs"}
    cp 1.rs "$out/pratt-no-increment.rs"
    # All three raw source owners have independently predicted whole-source effects.
    for owner in body add tables; do
      generate "$policyVerification/tiny.json" "$policyVerification/owner-$owner-policy.json" > first.rs
      generate "$policyVerification/tiny.json" "$policyVerification/owner-$owner-policy.json" > second.rs
      cmp first.rs second.rs
      cmp first.rs "$policyVerification/$owner-expected.rs"
      cp first.rs "$out/owner-$owner.rs"
    done
    for invalid in opcode shape unbound; do
      status=0
      env -i PATH=/nonexistent HOME="$TMPDIR/pratt-home" \
        ${pratt}/bin/bootstrap-pratt-codegen "$policyVerification/tiny.json" \
        "$policyVerification/malformed-$invalid-policy.json" > invalid.rs 2> invalid.err || status=$?
      test "$status" -eq 2
      test ! -s invalid.rs
      cmp invalid.err "$policyVerification/$invalid-typed.err"
      cp invalid.err "$out/$invalid-typed.err"
    done
    cp ${closure}/store-paths "$out/native-build-paths"
    cp ${closure}/registration "$out/native-build-registration"
    printf '%s\n' ${pratt.drvPath} > "$out/native-build-roots"
    cp ${featureClosure}/store-paths "$out/feature-build-paths"
    cp ${featureClosure}/registration "$out/feature-build-registration"
    printf '%s\n' ${featureTests.drvPath} > "$out/feature-build-roots"
  ''
