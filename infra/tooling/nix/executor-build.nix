# Regenerate the final executor from the joined seed, not committed Rust.
{
  pkgs,
  rustPackage,
  codegenSeed,
  jsonExports,
  defaultObserver,
  defaultTrace,
  clearArtifacts,
  loweringNames,
  scannerNames,
  builderNames,
  prattNames,
  filePrattNames,
  vetPrattNames,
  unifyNames,
}:
rustPackage.overrideAttrs (old: {
  nativeBuildInputs = (old.nativeBuildInputs or [ ]) ++ [
    pkgs.rustfmt
    codegenSeed
  ];
  CUESTACEAN_BOOTSTRAP_JSON = jsonExports;
  CUESTACEAN_DEFAULT_OBSERVER = "${defaultObserver}/bin/cuestacean-default-observer";
  CUESTACEAN_DEFAULT_TRACE = "${defaultTrace}/bin/cuestacean-default-trace";
  preCheck = old.preCheck + ''
    cargo test --offline --no-default-features --test default_observer
    cargo test --offline --no-default-features --test default_trace
    cargo test --offline --no-default-features --test batch_defaults
    cargo test --offline --no-default-features --test flat_default_sources
    cargo test --offline --no-default-features --test recursive_default_scheduling
    cargo test --offline --no-default-features --test default_equality_trace
    cargo test --offline --no-default-features --test native_coalescing_audit
  '';
  postPatch = clearArtifacts + ''
    # Do not leak strict shell options into later stdenv hooks.
    (
      set -euo pipefail
      for policy in ${loweringNames}; do
        name=$(basename "$policy")
        bootstrap-lower-codegen "$CUESTACEAN_BOOTSTRAP_JSON/$policy.json" | rustfmt --edition 2024 > "../generated/$name.rs"
      done
      for rules in ${jsonExports}/evaluation.json ${jsonExports}/tests/valid/evaluation-left-twice.json tests/fixtures/codegen-escaped-rules.json; do
        name=$(basename "$rules" .json)
        bootstrap-codegen "$rules" | rustfmt --edition 2024 > "../generated/$name.rs"
      done
      bootstrap-codegen "$CUESTACEAN_BOOTSTRAP_JSON/evaluation.json" "$CUESTACEAN_BOOTSTRAP_JSON/tests/valid/lowering-left-twice.json" | rustfmt --edition 2024 > policy-generated.rs
      cmp policy-generated.rs ../generated/evaluation-left-twice.rs
      mv policy-generated.rs ../generated/evaluation-left-twice.rs
      bootstrap-lower-codegen "$CUESTACEAN_BOOTSTRAP_JSON/tests/valid/lowering-numbers.json" "$CUESTACEAN_BOOTSTRAP_JSON/tests/valid/meta-lowering-forced.json" | rustfmt --edition 2024 > ../generated/lowering-meta-forced.rs
      bootstrap-lower-codegen "$CUESTACEAN_BOOTSTRAP_JSON/tests/valid/meta-driver-keys.json" "$CUESTACEAN_BOOTSTRAP_JSON/tests/valid/meta-driver-previous.json" | rustfmt --edition 2024 > ../generated/meta-driver-previous.rs
      bootstrap-codegen "$CUESTACEAN_BOOTSTRAP_JSON/evaluation.json" "$CUESTACEAN_BOOTSTRAP_JSON/tests/valid/lowering-reverse.json" | rustfmt --edition 2024 > ../generated/evaluation-reverse.rs
      for machine in ${scannerNames}; do
        name=$(basename "$machine")
        bootstrap-scan-codegen "$CUESTACEAN_BOOTSTRAP_JSON/$machine.json" | rustfmt --edition 2024 > "../generated/$name.rs"
      done
      bootstrap-scan-codegen "$CUESTACEAN_BOOTSTRAP_JSON/tests/valid/scanner-advance.json" "$CUESTACEAN_BOOTSTRAP_JSON/tests/valid/scan-lowering-unicode.json" | rustfmt --edition 2024 > ../generated/scan-unicode-advance.rs
      for builder in ${builderNames}; do
        name=$(basename "$builder")
        bootstrap-ast-codegen "$CUESTACEAN_BOOTSTRAP_JSON/$builder.json" | rustfmt --edition 2024 > "../generated/$name.rs"
      done
      bootstrap-ast-codegen "$CUESTACEAN_BOOTSTRAP_JSON/tests/valid/ast-literal.json" "$CUESTACEAN_BOOTSTRAP_JSON/tests/valid/ast-lowering-forced.json" | rustfmt --edition 2024 > ../generated/ast-forced-integer.rs
      for control in ${prattNames}; do
        name=$(basename "$control")
        bootstrap-pratt-codegen "$CUESTACEAN_BOOTSTRAP_JSON/$control.json" | rustfmt --edition 2024 > "../generated/$name.rs"
      done
      for control in ${filePrattNames}; do
        bootstrap-pratt-codegen "$CUESTACEAN_BOOTSTRAP_JSON/$control.json" "$CUESTACEAN_BOOTSTRAP_JSON/file-pratt-lowering.json" | rustfmt --edition 2024 > "../generated/$control.rs"
      done
      for control in ${vetPrattNames}; do
        bootstrap-pratt-codegen "$CUESTACEAN_BOOTSTRAP_JSON/$control.json" "$CUESTACEAN_BOOTSTRAP_JSON/vet-pratt-lowering.json" | rustfmt --edition 2024 > "../generated/$control.rs"
      done
      bootstrap-pratt-codegen "$CUESTACEAN_BOOTSTRAP_JSON/pratt.json" "$CUESTACEAN_BOOTSTRAP_JSON/tests/valid/pratt-lowering-no-increment.json" | rustfmt --edition 2024 > ../generated/pratt-no-increment.rs
      for control in ${unifyNames}; do
        name=$(basename "$control")
        bootstrap-unify-codegen "$CUESTACEAN_BOOTSTRAP_JSON/$control.json" | rustfmt --edition 2024 > "../generated/$name.rs"
      done
      bootstrap-unify-codegen "$CUESTACEAN_BOOTSTRAP_JSON/tests/valid/unify-equality-probe.json" "$CUESTACEAN_BOOTSTRAP_JSON/tests/valid/unify-lowering-permissive.json" | rustfmt --edition 2024 > ../generated/unify-permissive-bool.rs
      bootstrap-unify-codegen "$CUESTACEAN_BOOTSTRAP_JSON/difference-control.json" "$CUESTACEAN_BOOTSTRAP_JSON/tests/valid/integer-kernel-alternate.json" | rustfmt --edition 2024 > ../generated/difference-as-product.rs
      bootstrap-unify-codegen "$CUESTACEAN_BOOTSTRAP_JSON/divide-control.json" "$CUESTACEAN_BOOTSTRAP_JSON/tests/valid/division-kernel-alternate.json" | rustfmt --edition 2024 > ../generated/divide-as-quotient.rs
    )
  '';
})
