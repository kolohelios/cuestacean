# Scanner and AST builder fixture inventories shared across build and check routes.
{ bootstrapRoot }:
rec {
  scannerFixtures = [
    "file-label"
    "package-label"
    "package-reference"
    "package-disjunction"
    "package-preference"
    "file-colon"
    "file-boundary"
    "file-tail"
    "selector-open"
    "slice-separator"
    "selector-identifier"
    "record-open"
    "conjunction-open"
    "record-close"
    "record-label"
    "record-colon"
    "record-tail"
    "tests/valid/bound-inclusive-only"
    "index-close"
    "list-open"
    "list-close"
    "list-tail"
    "list-ellipsis"
    "list-ellipsis-close"
    "call-open"
    "whitespace"
    "after-operand"
    "after-word-operator"
    "group-open"
    "group-close"
    "negation-prefix"
    "not-prefix"
    "bound-prefix"
    "infix"
    "decimal"
    "integer-literal"
    "identifier"
    "string-literal"
    "tests/valid/string-no-unicode"
    "tests/valid/string-no-wide"
    "tests/valid/string-nested"
    "tests/valid/scanner-predicates"
    "tests/valid/scanner-repeat"
    "tests/valid/repeat-scopes"
    "tests/valid/repeat-zero"
    "tests/valid/repeat-fuel"
    "tests/valid/repeat-fuel-over"
    "tests/valid/string-unrolled"
    "tests/valid/scanner-horizontal"
    "tests/valid/scanner-stalled"
    "tests/valid/scanner-advance"
    "tests/valid/scanner-decimal-permissive"
    "tests/valid/scanner-reject"
    "tests/valid/scanner-state"
    "tests/valid/scanner-lookahead"
    "tests/valid/scanner-char-break"
  ];
  scannerNames = builtins.concatStringsSep " " scannerFixtures;
  inherit
    (import ./builder-fixture-inventory.nix {
      inherit bootstrapRoot;
      regenerate = [
        "ast-program"
        "ast-atom"
        "ast-integer"
        "ast-text"
        "ast-binary"
        "ast-ternary"
        "ast-unary"
        "ast-record-field"
        "tests/valid/ast-program-v2"
        "tests/valid/ast-escaped"
        "tests/valid/ast-duplicate"
      ];
      # This fixture is exported and verified with a handwritten alternate policy.
      alternatePolicy = [ "tests/valid/ast-literal" ];
    })
    builderFixtures
    builderNames
    builderExportFixtures
    builderExportNames
    ;
}
