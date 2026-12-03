# Select the fixture's Go definition closure or copy its native Pratt overlay.
{
  scannerFixtures,
  fileProfile,
  vetProfile,
}:
''
  # Load only the fixture's definition closure. Loading every compiler
  # for a literal can exhaust the CI runner while checking unused CUE.
  schema=schema
  case "$fixture" in
    ${builtins.concatStringsSep "|" scannerFixtures}) schema=scanner-schema ;;
  esac
  fragments=()
  case "$fixture" in
    file-pratt-lowering)
      cp ${fileProfile}/file-pratt-lowering.json "$out/$fixture.json"
      continue ;;
    vet-pratt-lowering)
      cp ${vetProfile}/vet-pratt-lowering.json "$out/$fixture.json"
      continue ;;
    file-pratt) fragments=(pratt-fragments) ;;
    vet-grammar) fragments=(grammar) ;;
    vet-primary|vet-primary-high-minimum) fragments=(primary-fragments) ;;
    file-label|file-colon|file-boundary|file-tail|package-label) fragments=(scanner-fragments file-scanner-fragments) ;;
    pratt|tests/valid/pratt-no-slices|tests/valid/pratt-slice-high-minimum|tests/valid/pratt-no-selectors|tests/valid/pratt-no-index|tests/valid/pratt-index-high-minimum|tests/valid/pratt-right) fragments=(pratt-fragments) ;;
    list-control|tests/valid/list-control-reverse|tests/valid/list-control-scalars|tests/valid/list-control-homogeneous) fragments=(list-control-fragments) ;;
    slice-control|tests/valid/slice-control-lower-one|tests/valid/slice-control-tail) fragments=(slice-control-fragments) ;;
    conjunction-control|tests/valid/conjunction-control-reverse|tests/valid/conjunction-control-tail) fragments=(conjunction-control-fragments) ;;
    record-control|tests/valid/record-control-reverse|tests/valid/record-control-scalars|tests/valid/record-control-homogeneous) fragments=(record-control-fragments) ;;
    conjunction-primary|tests/valid/conjunction-primary-high-minimum) fragments=(conjunction-primary-fragments) ;;
    record-primary|tests/valid/record-primary-high-minimum) fragments=(record-primary-fragments) ;;
    primary|tests/valid/primary-no-conjunction|tests/valid/primary-bound-high-minimum|tests/valid/primary-call-high-minimum|tests/valid/primary-no-lists|tests/valid/primary-no-records) fragments=(primary-fragments) ;;
    decimal|integer-literal) fragments=(decimal-fragments) ;;
    string-literal|tests/valid/string-no-unicode|tests/valid/string-no-wide|tests/valid/string-nested|tests/valid/string-unrolled) fragments=(string-literal-fragments) ;;
    whitespace|after-operand|after-word-operator|group-close|call-open|index-close)
      fragments=(scanner-fragments) ;;
    lowering|tests/valid/lowering-left-twice|tests/valid/lowering-reverse)
      fragments=(lowering-fragments) ;;
    pratt-lowering|tests/valid/pratt-lowering-*) fragments=(pratt-lowering-fragments) ;;
    unify-lowering|tests/valid/unify-lowering-*|tests/valid/integer-kernel-alternate|tests/valid/division-kernel-alternate) fragments=(unify-lowering-fragments) ;;
    ast-lowering|tests/valid/ast-lowering-*) fragments=(ast-lowering-fragments) ;;
    scan-lowering|tests/valid/scan-lowering-*) fragments=(scan-lowering-fragments) ;;
    meta-lowering|tests/valid/meta-lowering-*|tests/valid/meta-driver-previous)
      fragments=(meta-lowering-fragments) ;;
    equal|not-equal) fragments=(equality-fragments) ;;
    less|less-equal|greater|greater-equal) fragments=(ordering-fragments) ;;
    logical-and|logical-or) fragments=(equality-fragments logic-fragments) ;;
    json-output|integer-output) fragments=(output-control-fragments) ;;
    lower-exclusive-bound|upper-exclusive-bound|tests/valid/exclusive-reversed) fragments=(exclusive-bound-fragments) ;;
    lower-bound|upper-bound|tests/valid/bound-reversed) fragments=(bound-control-fragments) ;;
    difference-control|product-control) fragments=(integer-control-fragments) ;;
    divide-control|modulo-control|quotient-control|remainder-control) fragments=(division-control-fragments) ;;
  esac
''
