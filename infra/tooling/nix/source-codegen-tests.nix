# Feature derivatives for the two compiler crates that also expose `source`.
{
  pkgs,
  core,
  coreSources,
  corePolicies,
  nativeBuilders,
  scanner,
  scannerSources,
  scannerPolicies,
  scannerFixtures,
  jsonExports,
}:
{
  coreTests = core.overrideAttrs (_: {
    pname = "cuestacean-native-codegen-core-tests";
    src = coreSources true;
    nativeCheckInputs = [ pkgs.clippy ];
    doCheck = true;
    postPatch = ''
      (
        set -euo pipefail
        mkdir -p ../generated "$TMPDIR/core-home"
        for tool in ${core}/bin/bootstrap-ast-codegen ${core}/bin/bootstrap-lower-codegen; do
          case "$tool" in /*) ;; *) echo "nonabsolute compiler provider: $tool" >&2; exit 1 ;; esac
          test -r "$tool" && test -x "$tool"
        done
        for name in ast-program ast-atom ast-integer ast-text ast-unary ast-record-field ast-binary ast-ternary; do
          env -i PATH=/nonexistent HOME="$TMPDIR/core-home" \
            ${core}/bin/bootstrap-ast-codegen \
            ${nativeBuilders}/"$name.json" > "../generated/$name.rs"
        done
        for name in ast-lowering meta-lowering; do
          env -i PATH=/nonexistent HOME="$TMPDIR/core-home" \
            ${core}/bin/bootstrap-lower-codegen \
            ${corePolicies}/"$name.json" > "../generated/$name.rs"
        done
      )
    '';
    checkPhase = ''
      runHook preCheck
      for profile in debug release; do
        releaseFlag=
        if [ "$profile" = release ]; then releaseFlag=--release; fi
        for features in "" source compiled-lowering source,compiled-lowering; do
          cargo test --offline --locked --all-targets --no-default-features \
            $releaseFlag --features "$features"
          cargo clippy --offline --locked --all-targets --no-default-features \
            $releaseFlag --features "$features" -- -D warnings
        done
      done
      runHook postCheck
    '';
  });
  scannerTests = scanner.overrideAttrs (_: {
    pname = "cuestacean-native-scan-codegen-tests";
    src = scannerSources true;
    nativeCheckInputs = [ pkgs.clippy ];
    doCheck = true;
    postPatch = ''
      (
        set -euo pipefail
        mkdir -p ../generated "$TMPDIR/scanner-home"
        for tool in ${scanner}/bin/bootstrap-scan-codegen ${core}/bin/bootstrap-lower-codegen; do
          case "$tool" in /*) ;; *) echo "nonabsolute compiler provider: $tool" >&2; exit 1 ;; esac
          test -r "$tool" && test -x "$tool"
        done
        # PROGRAM specifications are Go-exported: this derivative is a VERIFIER.
        # Only the 27 production wrappers, never copied committed Rust.
        for name in ${
          builtins.concatStringsSep " " (
            builtins.filter (name: !(pkgs.lib.hasPrefix "tests/" name)) scannerFixtures
          )
        }; do
          env -i PATH=/nonexistent HOME="$TMPDIR/scanner-home" \
            ${scanner}/bin/bootstrap-scan-codegen \
            ${jsonExports}/"$name.json" > "../generated/$name.rs"
        done
        for name in scan-lowering meta-lowering; do
          env -i PATH=/nonexistent HOME="$TMPDIR/scanner-home" \
            ${core}/bin/bootstrap-lower-codegen \
            ${scannerPolicies}/"$name.json" > "../generated/$name.rs"
        done
      )
    '';
    checkPhase = ''
      runHook preCheck
      for profile in debug release; do
        releaseFlag=
        if [ "$profile" = release ]; then releaseFlag=--release; fi
        for features in "" source compiled-lowering source,compiled-lowering; do
          cargo test --offline --locked --all-targets --no-default-features \
            $releaseFlag --features "$features"
          cargo clippy --offline --locked --all-targets --no-default-features \
            $releaseFlag --features "$features" -- -D warnings
        done
      done
      runHook postCheck
    '';
  });
}
