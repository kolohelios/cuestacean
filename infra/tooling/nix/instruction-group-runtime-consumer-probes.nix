# Verification-only probes for the shared operand-group and binary-runtime gates.
{
  instructionRuntimeConsumerProbe = ''
    savedRuntime=$runtime
    printf '%s\n' 'package bootstrap' '#InstructionBinaryRuntime:{}' > runtime-missing.cue
    runtime=runtime-missing.cue
    rm -f full-export-started
    set +e
    consume_core > runtime-stopped-normal.json 2> runtime-stopped-normal.err
    runtimeStatus=$?
    set -e
    test "$runtimeStatus" -eq 1
    runtimeStatus=0
    (if consume_core; then exit 99; else exit 17; fi) > runtime-stopped-if.json 2> runtime-stopped-if.err || runtimeStatus=$?
    test "$runtimeStatus" -eq 17
    runtimeStatus=0
    (consume_core || exit 17) > runtime-stopped-or.json 2> runtime-stopped-or.err || runtimeStatus=$?
    test "$runtimeStatus" -eq 17
    for mode in normal if or; do
      test ! -s "runtime-stopped-$mode.json" && test -s "runtime-stopped-$mode.err"
    done
    test ! -e full-export-started
    runtime=$savedRuntime
    consume_core > runtime-recovery.json
    test -s runtime-recovery.json && test -e full-export-started
  '';
  instructionGroupConsumerProbe = ''
    savedGroup=$group
    printf '%s\n' 'package bootstrap' '#InstructionOperandCases:{}' > group-missing.cue
    group=group-missing.cue
    rm -f full-export-started
    set +e
    consume_operand > group-stopped-normal.json 2> group-stopped-normal.err
    groupStatus=$?
    set -e
    test "$groupStatus" -ne 0
    if consume_operand > group-stopped-if.json 2> group-stopped-if.err; then exit 1; fi
    groupStatus=0
    consume_operand > group-stopped-or.json 2> group-stopped-or.err || groupStatus=$?
    test "$groupStatus" -ne 0
    for mode in normal if or; do
      test ! -s "group-stopped-$mode.json" && test -s "group-stopped-$mode.err"
    done
    test ! -e full-export-started
    group=$savedGroup
  '';
}
