# Binary-runtime rejection by phase and recovery through the original routes.
''
  for invalid in opcode type shape; do
    case "$invalid" in
      opcode) expression='.op = "notAnInstructionOpcode"' ;;
      type) expression='.op = 7' ;;
      shape) expression='.parts = []' ;;
    esac
    query "$expression" canonical/expected-runtime.json > "$invalid.json"
    place '#InstructionBinaryRuntime' "$invalid.json" "$invalid.cue"
    runtime="$invalid.cue"
    rm -f full-export-started
    status=0
    policy forward > "$invalid-policy.json" 2> "$invalid.err" || status=$?
    test "$status" -eq 1 && test ! -s "$invalid-policy.json" && test -s "$invalid.err"
    if test "$invalid" = opcode; then test -e full-export-started; else test ! -e full-export-started; fi
  done
  # A new long R must reach BOTH Group and Runtime: selected old DATA would
  # conceal the dependency. Go accepts this; the REAL typed driver rejects.
  query '.value.value.field = ([range(129)|"x"]|join(""))' canonical/operand-forward-first.json > long.json
  place '#InstructionRightOperand' long.json long.cue
  operand=long.cue; group=canonical/group.cue; runtime=canonical/runtime.cue
  policy forward > long-policy.json
  status=0
  env -i HOME="$PWD/home" PATH=/nonexistent "$driver" long-policy.json > long.rs 2> long.err || status=$?
  test "$status" -eq 2 && test ! -s long.rs && test -s long.err
  grep -F 'selector must contain 1..=128 bytes' long.err
  operand=canonical/placed-operand.cue; group=canonical/placed-group.cue; runtime=canonical/placed-runtime.cue
  policy reverse | json > recovered.json
  cmp recovered.json canonical/native-forward.json
  env -i HOME="$PWD/home" PATH=/nonexistent "$driver" recovered.json > recovered-driver.rs
  test -s recovered-driver.rs
  native canonical/runtime.cue canonical/runtime-adapter.cue > recovered-native.json
  cmp recovered-native.json canonical/runtime-forward-first.json
''
