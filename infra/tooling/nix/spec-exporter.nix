# The test derivative adds fixtures and pinned oracles; the exporter does not.
{
  pkgs,
  bootstrapRoot,
  builderExportFixtures,
}:
let
  delimiterFiles = map (name: bootstrapRoot + "/${name}") [
    "spec-export/src/scanner_syntax_tests.rs"
    "scanner-schema.cue"
    "group-open.cue"
    "list-open.cue"
    "list-close.cue"
    "record-open.cue"
    "record-close.cue"
  ];
  sourceWith =
    extra:
    pkgs.lib.fileset.toSource {
      root = bootstrapRoot;
      fileset = pkgs.lib.fileset.unions (
        [
          (bootstrapRoot + "/spec-export/src/lib.rs")
          (bootstrapRoot + "/spec-export/src/main.rs")
          (bootstrapRoot + "/spec-export/src/model.rs")
          (bootstrapRoot + "/spec-export/src/parser.rs")
          (bootstrapRoot + "/spec-export/src/eval.rs")
          (bootstrapRoot + "/spec-export/src/scanner_delimiter.rs")
          (bootstrapRoot + "/spec-export/src/bindings.rs")
          (bootstrapRoot + "/spec-export/src/comprehension.rs")
          (bootstrapRoot + "/spec-export/src/projection.rs")
          (bootstrapRoot + "/spec-export/Cargo.toml")
          (bootstrapRoot + "/spec-export/Cargo.lock")
        ]
        ++ extra
      );
    };
in
rec {
  sources =
    tests:
    sourceWith (
      pkgs.lib.optionals tests (
        delimiterFiles
        ++ [
          (bootstrapRoot + "/spec-export/tests")
          (bootstrapRoot + "/instruction-policy-group.cue")
          (bootstrapRoot + "/instruction-policy-shell.cue")
          (bootstrapRoot + "/instruction-module.cue")
          (bootstrapRoot + "/instruction-module-export.cue")
          (bootstrapRoot + "/instruction-module-schema.cue")
          (bootstrapRoot + "/instruction-core-cases.cue")
          (bootstrapRoot + "/instruction-core-cases-schema.cue")
          (bootstrapRoot + "/instruction-right-field.cue")
          (bootstrapRoot + "/instruction-right-field-export.cue")
          (bootstrapRoot + "/instruction-right-operand.cue")
          (bootstrapRoot + "/instruction-right-operand-export.cue")
          (bootstrapRoot + "/instruction-operand-cases.cue")
          (bootstrapRoot + "/instruction-operand-cases-export.cue")
          (bootstrapRoot + "/instruction-binary-runtime-export.cue")
          (bootstrapRoot + "/instruction-binary-runtime.cue")
          (bootstrapRoot + "/instruction-unary-tables.cue")
          (bootstrapRoot + "/instruction-binary-tables.cue")
          (bootstrapRoot + "/instruction-module-text.cue")
          (bootstrapRoot + "/instruction-module-text-export.cue")
          (bootstrapRoot + "/instruction-module-first.cue")
          (bootstrapRoot + "/instruction-module-first-export.cue")
          (bootstrapRoot + "/instruction-module-step.cue")
          (bootstrapRoot + "/instruction-module-step-export.cue")
          (bootstrapRoot + "/lowering-fragments.cue")
          (bootstrapRoot + "/lowering.cue")
          (bootstrapRoot + "/tests/valid/lowering-left-twice.cue")
          (bootstrapRoot + "/tests/valid/lowering-reverse.cue")
          (bootstrapRoot + "/pratt-lowering-tables.cue")
          (bootstrapRoot + "/pratt-lowering-body.cue")
          (bootstrapRoot + "/pratt-add-policy.cue")
          (bootstrapRoot + "/pratt-lowering-fragments.cue")
          (bootstrapRoot + "/pratt-lowering.cue")
          (bootstrapRoot + "/tests/valid/pratt-lowering-no-increment.cue")
          (bootstrapRoot + "/ast-integer-policy.cue")
          (bootstrapRoot + "/native-policy-package.cue")
          (bootstrapRoot + "/schema.cue")
          (bootstrapRoot + "/ast-lowering.cue")
          (bootstrapRoot + "/tests/valid/ast-lowering-forced.cue")
          (bootstrapRoot + "/ast-lowering-fragments.cue")
          (bootstrapRoot + "/ast-lowering-body.cue")
          (bootstrapRoot + "/compose-policy.jq")
          (bootstrapRoot + "/meta-lowering-body.cue")
          (bootstrapRoot + "/meta-text-alias.cue")
          (bootstrapRoot + "/meta-next-rule-alias.cue")
          (bootstrapRoot + "/meta-lowering-fragments.cue")
          (bootstrapRoot + "/meta-lowering.cue")
          (bootstrapRoot + "/tests/valid/meta-lowering-forced.cue")
          (bootstrapRoot + "/tests/valid/meta-driver-previous.cue")
          (bootstrapRoot + "/scan-lowering.cue")
          (bootstrapRoot + "/scan-lowering-fragments.cue")
          (bootstrapRoot + "/scan-lowering-helpers.cue")
          (bootstrapRoot + "/scan-lowering-flow.cue")
          (bootstrapRoot + "/scan-lowering-predicates.cue")
          (bootstrapRoot + "/scan-advance-policy.cue")
          (bootstrapRoot + "/tests/valid/scan-lowering-unicode.cue")
          (bootstrapRoot + "/unify-lowering-helpers.cue")
          (bootstrapRoot + "/unify-lowering-values.cue")
          (bootstrapRoot + "/unify-lowering-control.cue")
          (bootstrapRoot + "/unify-difference-policy.cue")
          (bootstrapRoot + "/unify-divide-policy.cue")
          (bootstrapRoot + "/unify-same-policy.cue")
          (bootstrapRoot + "/unify-lowering-fragments.cue")
          (bootstrapRoot + "/unify-lowering.cue")
          (bootstrapRoot + "/tests/valid/integer-kernel-alternate.cue")
          (bootstrapRoot + "/tests/valid/division-kernel-alternate.cue")
          (bootstrapRoot + "/tests/valid/unify-lowering-permissive.cue")
          (bootstrapRoot + "/ast-schema.cue")
          (bootstrapRoot + "/tests/invalid/ast-operation.cue")
          (bootstrapRoot + "/spikes/demand-policy-schema.cue")
          (bootstrapRoot + "/spikes/demand-policy.cue")
          (bootstrapRoot + "/spikes/demand-policy-defer.cue")
          (bootstrapRoot + "/spikes/preference-projection-schema.cue")
          (bootstrapRoot + "/spikes/preference-projection.cue")
          (bootstrapRoot + "/spikes/preference-projection-defer.cue")
        ]
        ++ map (fixture: bootstrapRoot + "/${fixture}.cue") builderExportFixtures
      )
    );
  exporter = pkgs.rustPlatform.buildRustPackage {
    pname = "cuestacean-spec-export";
    version = "0.1.0";
    src = sources false;
    postUnpack = ''sourceRoot="$sourceRoot/spec-export"'';
    cargoLock.lockFile = "${sources false}/spec-export/Cargo.lock";
    cargoBuildFlags = [
      "--bin"
      "cuestacean-spec-export"
    ];
    # Expected answers/oracles belong only to the separate check derivation.
    doCheck = false;
  };
  delimiterProbe = exporter.overrideAttrs (_: {
    pname = "cuestacean-delimiter-program-probe";
    src = sourceWith delimiterFiles;
    doCheck = true;
    checkPhase = ''
      runHook preCheck
      export CUESTACEAN_DELIMITER_PROGRAMS="$PWD/delimiter-proof"
      mkdir "$CUESTACEAN_DELIMITER_PROGRAMS"
      cargo test --offline --locked --lib --release \
        parser::scanner_syntax_tests::emit_delimiter_programs -- --ignored --exact
      runHook postCheck
    '';
    installPhase = ''
      runHook preInstall
      mkdir "$out"
      for name in group-open list-open list-close record-open record-close altered-group-open; do
        test -s "delimiter-proof/$name.json"
        cp "delimiter-proof/$name.json" "$out/$name.json"
      done
      runHook postInstall
    '';
  });
  tests =
    exporterPackage:
    exporterPackage.overrideAttrs (_: {
      pname = "cuestacean-spec-export-tests";
      src = sources true;
      doCheck = true;
      nativeCheckInputs = [
        pkgs.rustfmt
        pkgs.clippy
        pkgs.cue
        pkgs.jq
      ];
      checkPhase = ''
        cargo fmt --check
        cargo clippy --offline --all-targets -- -D warnings
        cargo test --offline --all-targets
        cargo test --offline --all-targets --release
      '';
    });
}
