# Legacy and raw-policy comparisons belong only to verification.
{
  pkgs,
  compiler,
  sources,
  policies,
  featureTests,
  policyVerification,
  instructionLoweringPolicy,
  metaLoweringPolicy,
  executor,
  jsonExports,
  legacyCodegenSeed,
  codegenSeed,
  defaultObserver,
  defaultTrace,
  core,
  scanner,
  unifier,
  pratt,
  bootstrapRoot,
}:
let
  closure = pkgs.closureInfo { rootPaths = [ compiler.drvPath ]; };
  featureClosure = pkgs.closureInfo { rootPaths = [ featureTests.drvPath ]; };
in
pkgs.runCommand "cuestacean-native-instruction-codegen-verification"
  {
    nativeBuildInputs = [ pkgs.rustfmt ];
    inherit featureTests policyVerification;
  }
  ''
    set -euo pipefail
    mkdir -p "$out" "$TMPDIR/instruction-home"
    native=${compiler}/bin/bootstrap-codegen
    legacy=${legacyCodegenSeed}/bin/bootstrap-codegen
    formatter=${pkgs.rustfmt}/bin/rustfmt
    for tool in "$native" "$legacy" "$formatter"; do
      case "$tool" in /*) ;; *) echo "nonabsolute verifier tool: $tool" >&2; exit 1 ;; esac
      test -f "$tool"; test -r "$tool"; test -x "$tool"
    done
    test -d "$featureTests"
    test -d "$policyVerification"
    printf '%s\n' executor/src/bin/bootstrap-codegen.rs executor/src/codegen/compiler.rs \
      executor/src/lowering.rs executor/src/module.rs native-instruction-codegen/Cargo.lock \
      native-instruction-codegen/Cargo.toml native-instruction-codegen/src/lib.rs > expected-sources
    printf '%s\n' executor executor/src executor/src/bin executor/src/codegen \
      native-instruction-codegen native-instruction-codegen/src > expected-directories
    for variant in constructor test; do
      sources=${sources false}
      if [ "$variant" = test ]; then
        sources=${sources true}
        printf '%s\n' native-instruction-codegen/tests/compiler.rs >> expected-sources
        printf '%s\n' native-instruction-codegen/tests >> expected-directories
        cmp "$sources/native-instruction-codegen/tests/compiler.rs" ${
          bootstrapRoot + "/native-instruction-codegen/tests/compiler.rs"
        }
      fi
      (cd "$sources"; find . -type f -printf '%P\n' | sort) > "$out/$variant-source-paths"
      (cd "$sources"; find . -mindepth 1 -type d -printf '%P\n' | sort) > "$out/$variant-directories"
      cmp expected-sources "$out/$variant-source-paths"
      cmp expected-directories "$out/$variant-directories"
      test -z "$(find "$sources" ! -type f ! -type d -print)"
      for shared in bin/bootstrap-codegen.rs codegen/compiler.rs lowering.rs module.rs; do
        cmp "$sources/executor/src/$shared" ${bootstrapRoot + "/executor/src"}/"$shared"
      done
      for facade in Cargo.toml Cargo.lock src/lib.rs; do
        cmp "$sources/native-instruction-codegen/$facade" ${
          bootstrapRoot + "/native-instruction-codegen"
        }/"$facade"
      done
    done
    substitute ${bootstrapRoot + "/native-pratt-codegen/Cargo.lock"} expected-lock \
      --replace-fail cuestacean-native-pratt-codegen cuestacean-native-instruction-codegen
    cmp expected-lock ${bootstrapRoot + "/native-instruction-codegen/Cargo.lock"}
    printf '%s\n' lowering.json meta-lowering.json > expected-policies
    find ${policies} -type f -printf '%P\n' | sort > "$out/policy-files"
    cmp expected-policies "$out/policy-files"
    test -z "$(find ${policies} -mindepth 1 ! -type f -print)"
    cmp ${policies}/lowering.json ${instructionLoweringPolicy}/lowering.json
    cmp ${policies}/meta-lowering.json ${metaLoweringPolicy}/meta-lowering.json
    for paths in ${closure}/store-paths ${featureClosure}/store-paths; do
      for forbidden in ${pkgs.cue} ${pkgs.cue.drvPath} ${pkgs.cue.src} ${pkgs.cue.src.drvPath} \
        ${jsonExports} ${jsonExports.drvPath} \
        ${executor} ${executor.drvPath} \
        ${legacyCodegenSeed} ${legacyCodegenSeed.drvPath} \
        ${codegenSeed} ${codegenSeed.drvPath} \
        ${defaultObserver} ${defaultObserver.drvPath} \
        ${defaultTrace} ${defaultTrace.drvPath} \
        ${scanner} ${scanner.drvPath} \
        ${unifier} ${unifier.drvPath} \
        ${pratt} ${pratt.drvPath}; do
        if grep -Fx "$forbidden" "$paths"; then
          echo "forbidden native instruction construction dependency: $forbidden" >&2; exit 1
        fi
      done
    done
    # Only feature generation may use the native core lower compiler.
    for forbidden in ${core} ${core.drvPath} \
      ${featureTests} ${featureTests.drvPath}; do
      if grep -Fx "$forbidden" ${closure}/store-paths; then
        echo "feature or sibling compiler in instruction constructor: $forbidden" >&2; exit 1
      fi
    done
    invoke() { env -i PATH=/nonexistent HOME="$TMPDIR/instruction-home" "$@"; }
    for mode in default left-twice reverse; do
      args=(${jsonExports}/evaluation.json)
      golden=evaluation
      case "$mode" in
        left-twice) args+=(${jsonExports}/tests/valid/lowering-left-twice.json); golden=evaluation-left-twice ;;
        reverse) args+=(${jsonExports}/tests/valid/lowering-reverse.json); golden=evaluation-reverse ;;
      esac
      invoke "$native" "''${args[@]}" > "$mode.rs"
      invoke "$native" "''${args[@]}" > repeat.rs
      invoke "$legacy" "''${args[@]}" > legacy.rs
      cmp "$mode.rs" repeat.rs
      cmp "$mode.rs" legacy.rs
      invoke "$formatter" --edition 2024 < "$mode.rs" > formatted.rs
      cmp formatted.rs ${bootstrapRoot + "/generated"}/"$golden.rs"
      cp "$mode.rs" "$out/$mode.rs"
    done
    for variant in canonical core unary binary-method binary-keys right r group runtime text footer-source first step module separator body-order reverse; do
      fixture="$policyVerification/source-$variant"
      for route in native raw; do
        invoke "$native" "$fixture/tiny.json" "$fixture/$route-policy.json" > actual.rs
        cmp actual.rs "$fixture/expected.rs"
        cp actual.rs "$out/$variant-$route.rs"
      done
      if [ "$variant" = canonical ]; then
        invoke "$native" "$fixture/tiny.json" > actual.rs
        cmp actual.rs "$fixture/expected.rs"
        cp actual.rs "$out/canonical-default.rs"
      fi
    done
    fixture="$policyVerification/source-canonical"
    for negative in oversize-module cursor-protocol; do
      status=0
      invoke "$native" "$fixture/tiny.json" "$policyVerification/$negative.json" > invalid.rs 2> invalid.err || status=$?
      test "$status" -eq 2
      test ! -s invalid.rs
      case "$negative" in
        oversize-module) printf '%s\n' 'lowering: module text exceeds 64 KiB' > expected.err ;;
        cursor-protocol) printf '%s\n' 'lowering: no current rule' > expected.err ;;
      esac
      cmp expected.err invalid.err
      cp invalid.err "$out/$negative.err"
      invoke "$native" "$fixture/tiny.json" "$fixture/native-policy.json" > recovery.rs
      cmp recovery.rs "$fixture/expected.rs"
      cp recovery.rs "$out/$negative-recovery.rs"
    done
    test "$(readlink -f ${codegenSeed}/bin/bootstrap-codegen)" = "$(readlink -f "$native")"
    cp ${closure}/store-paths "$out/native-build-paths"
    cp ${closure}/registration "$out/native-build-registration"
    printf '%s\n' ${compiler.drvPath} > "$out/native-build-roots"
    cp ${featureClosure}/store-paths "$out/feature-build-paths"
    cp ${featureClosure}/registration "$out/feature-build-registration"
    printf '%s\n' ${featureTests.drvPath} > "$out/feature-build-roots"
  ''
