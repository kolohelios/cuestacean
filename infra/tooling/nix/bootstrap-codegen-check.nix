# Compare repeated bootstrap code generation against committed drift baselines.
{
  pkgs,
  executor,
  jsonExports,
  ruleFixtures,
  generatedRoot,
  loweringNames,
  scannerNames,
  builderNames,
  prattNames,
  filePrattNames,
  vetPrattNames,
  unifyNames,
}:
pkgs.runCommand "cuestacean-bootstrap-codegen"
  {
    nativeBuildInputs = [
      executor
      pkgs.rustfmt
    ];
  }
  ''
    set -euo pipefail
    for rules in ${jsonExports}/evaluation.json ${jsonExports}/tests/valid/evaluation-left-twice.json ${ruleFixtures}/codegen-escaped-rules.json; do
      name=$(basename "$rules" .json)
      bootstrap-codegen "$rules" | rustfmt --edition 2024 > first.rs
      bootstrap-codegen "$rules" | rustfmt --edition 2024 > second.rs
      cmp first.rs second.rs
      diff -u ${generatedRoot}/"$name.rs" first.rs
    done
    for policy in ${loweringNames}; do
      name=$(basename "$policy")
      bootstrap-lower-codegen ${jsonExports}/"$policy.json" | rustfmt --edition 2024 > first.rs
      bootstrap-lower-codegen ${jsonExports}/"$policy.json" | rustfmt --edition 2024 > second.rs
      cmp first.rs second.rs
      diff -u ${generatedRoot}/"$name.rs" first.rs
    done
    bootstrap-codegen ${jsonExports}/evaluation.json ${jsonExports}/tests/valid/lowering-left-twice.json | rustfmt --edition 2024 > policy.rs
    diff -u ${generatedRoot}/evaluation-left-twice.rs policy.rs
    bootstrap-codegen ${jsonExports}/evaluation.json ${jsonExports}/tests/valid/lowering-reverse.json | rustfmt --edition 2024 > reverse.rs
    bootstrap-codegen ${jsonExports}/evaluation.json ${jsonExports}/tests/valid/lowering-reverse.json | rustfmt --edition 2024 > reverse-second.rs
    cmp reverse.rs reverse-second.rs
    diff -u ${generatedRoot}/evaluation-reverse.rs reverse.rs
    bootstrap-lower-codegen ${jsonExports}/tests/valid/lowering-numbers.json ${jsonExports}/tests/valid/meta-lowering-forced.json | rustfmt --edition 2024 > meta-forced.rs
    bootstrap-lower-codegen ${jsonExports}/tests/valid/lowering-numbers.json ${jsonExports}/tests/valid/meta-lowering-forced.json | rustfmt --edition 2024 > meta-forced-second.rs
    cmp meta-forced.rs meta-forced-second.rs
    diff -u ${generatedRoot}/lowering-meta-forced.rs meta-forced.rs
    bootstrap-lower-codegen ${jsonExports}/tests/valid/meta-driver-keys.json ${jsonExports}/tests/valid/meta-driver-previous.json | rustfmt --edition 2024 > driver-previous.rs
    bootstrap-lower-codegen ${jsonExports}/tests/valid/meta-driver-keys.json ${jsonExports}/tests/valid/meta-driver-previous.json | rustfmt --edition 2024 > driver-previous-second.rs
    cmp driver-previous.rs driver-previous-second.rs
    diff -u ${generatedRoot}/meta-driver-previous.rs driver-previous.rs
    for machine in ${scannerNames}; do
      name=$(basename "$machine")
      bootstrap-scan-codegen ${jsonExports}/"$machine.json" | rustfmt --edition 2024 > first.rs
      bootstrap-scan-codegen ${jsonExports}/"$machine.json" | rustfmt --edition 2024 > second.rs
      cmp first.rs second.rs
      diff -u ${generatedRoot}/"$name.rs" first.rs
    done
    bootstrap-scan-codegen ${jsonExports}/tests/valid/scanner-advance.json ${jsonExports}/tests/valid/scan-lowering-unicode.json | rustfmt --edition 2024 > scan-alternate.rs
    bootstrap-scan-codegen ${jsonExports}/tests/valid/scanner-advance.json ${jsonExports}/tests/valid/scan-lowering-unicode.json | rustfmt --edition 2024 > scan-alternate-second.rs
    cmp scan-alternate.rs scan-alternate-second.rs
    diff -u ${generatedRoot}/scan-unicode-advance.rs scan-alternate.rs
    for builder in ${builderNames}; do
      name=$(basename "$builder")
      bootstrap-ast-codegen ${jsonExports}/"$builder.json" | rustfmt --edition 2024 > first.rs
      bootstrap-ast-codegen ${jsonExports}/"$builder.json" | rustfmt --edition 2024 > second.rs
      cmp first.rs second.rs
      diff -u ${generatedRoot}/"$name.rs" first.rs
    done
    bootstrap-ast-codegen ${jsonExports}/tests/valid/ast-literal.json ${jsonExports}/tests/valid/ast-lowering-forced.json | rustfmt --edition 2024 > ast-forced.rs
    bootstrap-ast-codegen ${jsonExports}/tests/valid/ast-literal.json ${jsonExports}/tests/valid/ast-lowering-forced.json | rustfmt --edition 2024 > ast-forced-second.rs
    cmp ast-forced.rs ast-forced-second.rs
    diff -u ${generatedRoot}/ast-forced-integer.rs ast-forced.rs
    for control in ${prattNames}; do
      name=$(basename "$control")
      bootstrap-pratt-codegen ${jsonExports}/"$control.json" | rustfmt --edition 2024 > first.rs
      bootstrap-pratt-codegen ${jsonExports}/"$control.json" | rustfmt --edition 2024 > second.rs
      cmp first.rs second.rs
      diff -u ${generatedRoot}/"$name.rs" first.rs
    done
    for control in ${filePrattNames}; do
      bootstrap-pratt-codegen ${jsonExports}/"$control.json" ${jsonExports}/file-pratt-lowering.json | rustfmt --edition 2024 > first.rs
      bootstrap-pratt-codegen ${jsonExports}/"$control.json" ${jsonExports}/file-pratt-lowering.json | rustfmt --edition 2024 > second.rs
      cmp first.rs second.rs
      diff -u ${generatedRoot}/"$control.rs" first.rs
    done
    for control in ${vetPrattNames}; do
      bootstrap-pratt-codegen ${jsonExports}/"$control.json" ${jsonExports}/vet-pratt-lowering.json | rustfmt --edition 2024 > first.rs
      bootstrap-pratt-codegen ${jsonExports}/"$control.json" ${jsonExports}/vet-pratt-lowering.json | rustfmt --edition 2024 > second.rs
      cmp first.rs second.rs
      diff -u ${generatedRoot}/"$control.rs" first.rs
    done
    bootstrap-pratt-codegen ${jsonExports}/pratt.json ${jsonExports}/tests/valid/pratt-lowering-no-increment.json | rustfmt --edition 2024 > pratt-alternate.rs
    bootstrap-pratt-codegen ${jsonExports}/pratt.json ${jsonExports}/tests/valid/pratt-lowering-no-increment.json | rustfmt --edition 2024 > pratt-alternate-second.rs
    cmp pratt-alternate.rs pratt-alternate-second.rs
    diff -u ${generatedRoot}/pratt-no-increment.rs pratt-alternate.rs
    for control in ${unifyNames}; do
      name=$(basename "$control")
      bootstrap-unify-codegen ${jsonExports}/"$control.json" | rustfmt --edition 2024 > first.rs
      bootstrap-unify-codegen ${jsonExports}/"$control.json" | rustfmt --edition 2024 > second.rs
      cmp first.rs second.rs
      diff -u ${generatedRoot}/"$name.rs" first.rs
    done
    bootstrap-unify-codegen ${jsonExports}/tests/valid/unify-equality-probe.json ${jsonExports}/tests/valid/unify-lowering-permissive.json | rustfmt --edition 2024 > unify-alternate.rs
    bootstrap-unify-codegen ${jsonExports}/tests/valid/unify-equality-probe.json ${jsonExports}/tests/valid/unify-lowering-permissive.json | rustfmt --edition 2024 > unify-alternate-second.rs
    cmp unify-alternate.rs unify-alternate-second.rs
    diff -u ${generatedRoot}/unify-permissive-bool.rs unify-alternate.rs
    bootstrap-unify-codegen ${jsonExports}/difference-control.json ${jsonExports}/tests/valid/integer-kernel-alternate.json | rustfmt --edition 2024 > integer-alternate.rs
    bootstrap-unify-codegen ${jsonExports}/difference-control.json ${jsonExports}/tests/valid/integer-kernel-alternate.json | rustfmt --edition 2024 > integer-alternate-second.rs
    cmp integer-alternate.rs integer-alternate-second.rs
    diff -u ${generatedRoot}/difference-as-product.rs integer-alternate.rs
    bootstrap-unify-codegen ${jsonExports}/divide-control.json ${jsonExports}/tests/valid/division-kernel-alternate.json | rustfmt --edition 2024 > division-alternate.rs
    bootstrap-unify-codegen ${jsonExports}/divide-control.json ${jsonExports}/tests/valid/division-kernel-alternate.json | rustfmt --edition 2024 > division-alternate-second.rs
    cmp division-alternate.rs division-alternate-second.rs
    diff -u ${generatedRoot}/divide-as-quotient.rs division-alternate.rs
    touch "$out"
  ''
