# Operand-case rejection by phase and recovery through the original routes.
''
  for invalid in opcode type shape; do
    case "$invalid" in
      opcode) expression='.cases.sum.op = "notAnInstructionOpcode"' ;;
      type) expression='.cases.sum.op = 7' ;;
      shape) expression='.cases.sum.args = []' ;;
    esac
    query "$expression" canonical/expected-group.json > "$invalid.json"
    place '#InstructionOperandCases' "$invalid.json" "$invalid.cue"
    group="$invalid.cue"
    rm -f full-export-started
    status=0
    policy forward > "$invalid-policy.json" 2> "$invalid.err" || status=$?
    test "$status" -eq 1 && test ! -s "$invalid-policy.json" && test -s "$invalid.err"
    if test "$invalid" = opcode; then test -e full-export-started; else test ! -e full-export-started; fi
  done
  # Raw Group must consume the SAME long R, not a selected right fixture.
  query '.value.value.field = ([range(129)|"x"]|join(""))' canonical/expected-operand.json > long.json
  place '#InstructionRightOperand' long.json long.cue
  operand=long.cue; group=canonical/group.cue
  policy forward > long-policy.json
  status=0
  env -i HOME="$PWD/home" PATH=/nonexistent "$driver" long-policy.json > long.rs 2> long.err || status=$?
  test "$status" -eq 2 && test ! -s long.rs && test -s long.err
  grep -F 'selector must contain 1..=128 bytes' long.err
  operand=canonical/placed-operand.cue; group=canonical/placed-group.cue
  policy reverse | json > recovered.json
  cmp recovered.json canonical/native-forward.json
  env -i HOME="$PWD/home" PATH=/nonexistent "$driver" recovered.json > recovered-driver.rs
  test -s recovered-driver.rs
  native canonical/group.cue canonical/group-adapter.cue > recovered-native.json
  cmp recovered-native.json canonical/forward-first.json
''
