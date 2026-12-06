# Scanner PROGRAM exports are verification inputs, not compiler inputs.
{
  pkgs,
  scanner,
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
  scannerNames,
  bootstrapRoot,
}:
let
  closure = pkgs.closureInfo { rootPaths = [ scanner.drvPath ]; };
in
pkgs.runCommand "cuestacean-native-scan-codegen-verification"
  {
    nativeBuildInputs = [ pkgs.rustfmt ];
    # Retain all prior source-effect/typed gates and real compiled Unicode control.
    inherit featureTests policyVerification fullExecutor;
  }
  ''
    set -euo pipefail
    mkdir -p "$out" "$TMPDIR/scanner-home"
    for tool in ${scanner}/bin/bootstrap-scan-codegen ${pkgs.rustfmt}/bin/rustfmt; do
      case "$tool" in /*) ;; *) echo "nonabsolute verifier tool: $tool" >&2; exit 1 ;; esac
      test -r "$tool" && test -x "$tool"
    done
    test -d "$featureTests" && test -d "$policyVerification" && test -d "$fullExecutor"
    test "$(find ${sources false} -type f | wc -l)" -eq 7
    test "$(find ${sources true} -type f | wc -l)" -eq 8
    printf '%s\n' meta-lowering.json scan-lowering.json > expected-policies
    find ${policies} -type f -printf '%f\n' | sort > policies
    cmp expected-policies policies
    for forbidden in ${pkgs.cue} ${pkgs.cue.drvPath} ${pkgs.cue.src} \
      ${jsonExports} ${jsonExports.drvPath} \
      ${fullExecutor} ${fullExecutor.drvPath} \
      ${legacyCodegenSeed} ${legacyCodegenSeed.drvPath} \
      ${codegenSeed} ${codegenSeed.drvPath} \
      ${defaultObserver} ${defaultObserver.drvPath} \
      ${instructionCodegen} ${instructionCodegen.drvPath} \
      ${defaultTrace} ${defaultTrace.drvPath}${extraForbidden}; do
      if grep -Fx "$forbidden" ${closure}/store-paths; then
        echo "forbidden native scanner compiler dependency: $forbidden" >&2; exit 1
      fi
    done
    test -x ${codegenSeed}/bin/bootstrap-scan-codegen
    generate() {
      env -i PATH=/nonexistent HOME="$TMPDIR/scanner-home" \
        ${scanner}/bin/bootstrap-scan-codegen "$@" | \
        env -i PATH=/nonexistent HOME="$TMPDIR/scanner-home" ${pkgs.rustfmt}/bin/rustfmt --edition 2024
    }
    for machine in ${scannerNames}; do
      generate ${jsonExports}/"$machine.json" > first.rs
      generate ${jsonExports}/"$machine.json" > second.rs
      cmp first.rs second.rs
      cmp first.rs ${bootstrapRoot + "/generated"}/"$(basename "$machine").rs"
      cp first.rs "$out/$(basename "$machine").rs"
    done
    generate ${jsonExports}/tests/valid/scanner-advance.json \
      ${jsonExports}/tests/valid/scan-lowering-unicode.json > "$out/unicode.rs"
    cmp "$out/unicode.rs" ${bootstrapRoot + "/generated/scan-unicode-advance.rs"}
    cp ${closure}/store-paths "$out/native-build-paths"
    cp ${closure}/registration "$out/native-build-registration"
    printf '%s\n' ${scanner.drvPath} > "$out/native-build-roots"
  ''
