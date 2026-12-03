# Verification-only probes for the shared right-field and operand gates.
{ bootstrapRoot, instructionGroupConsumerProbe }:
{
  # Verification of the real consumer functions, not a native input/seed.
  # The all-left context would conceal an absent provider without isolation.
  rightFieldConsumerProbe = ''
    printf '%s\n' 'package bootstrap' '#InstructionLowering & {' \
      'cases:{binaryRuntime:{parts:[_,_,_,_,{value:{value:{field:"left"}}},_]}}' \
      'cases:{sum:{args:[_,{value:{value:{field:"left"}}}]}}' \
      'cases:{less:{args:[_,{value:{value:{field:"left"}}}]}}' \
      'cases:{lessEqual:{args:[_,{value:{value:{field:"left"}}}]}}' \
      'cases:{greater:{args:[_,{value:{value:{field:"left"}}}]}}' \
      'cases:{greaterEqual:{args:[_,{value:{value:{field:"left"}}}]}}' \
      'cases:{notEqual:{args:[_,{value:{value:{field:"left"}}}]}}' \
      'cases:{remainder:{args:[_,{value:{value:{field:"left"}}}]}}' \
      'cases:{unify:{parts:[_,{args:[_,{value:{value:{field:"left"}}}]},_]}}' \
      '}' > right-backfill.cue
    savedRight=$right
    right=${bootstrapRoot + "/instruction-right-field.cue"}
    consume_right > right-backfill-positive.json
    test -s right-backfill-positive.json
    printf '%s\n' 'package bootstrap' '#InstructionRightField:{}' > right-missing.cue
    right=right-missing.cue
    if consume_right > right-stopped.json 2> right-stopped.err; then exit 1; fi
    test ! -s right-stopped.json && test -s right-stopped.err
    rightStatus=0
    consume_right > right-stopped-or.json 2> right-stopped-or.err || rightStatus=$?
    test "$rightStatus" -ne 0
    test ! -s right-stopped-or.json && test -s right-stopped-or.err
    right=$savedRight
  '';
  instructionOperandConsumerProbe = ''
    savedOperand=$operand
    printf '%s\n' 'package bootstrap' '#InstructionRightOperand:{}' > operand-missing.cue
    operand=operand-missing.cue
    rm -f full-export-started
    set +e
    consume_operand > operand-stopped-normal.json 2> operand-stopped-normal.err
    operandStatus=$?
    set -e
    test "$operandStatus" -ne 0
    if consume_operand > operand-stopped-if.json 2> operand-stopped-if.err; then exit 1; fi
    operandStatus=0
    consume_operand > operand-stopped-or.json 2> operand-stopped-or.err || operandStatus=$?
    test "$operandStatus" -ne 0
    for mode in normal if or; do
      test ! -s "operand-stopped-$mode.json" && test -s "operand-stopped-$mode.err"
    done
    test ! -e full-export-started
    operand=$savedOperand
    ${instructionGroupConsumerProbe}
  '';
}
