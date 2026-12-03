# Right-operand rejection, recovery, and verification-only backfill.
''
  isolated eval > /dev/null
  if isolated export > absent.json 2> absent.err; then exit 1; fi
  test ! -s absent.json && test -s absent.err
  for invalid in '{op:7}' '{op:"unknownInstructionOpcode",value:{op:"group",value:{op:"lower",field:"right"}}}' '{op:"try",value:{op:"group",value:{op:"lower",field:"right",extra:1}}}'; do
    printf '%s\n' 'package bootstrap' "#InstructionRightOperand: $invalid" > invalid.cue
    operand=invalid.cue
    rm -f full-export-started
    if policy accepted "$selector" forward > invalid.json 2> invalid.err; then exit 1; fi
    test ! -s invalid.json && test -s invalid.err
  done
  operand=$originalOperand
  cp "$right" raw-marked.cue
  chmod u+w raw-marked.cue
  printf '\n#InstructionRightOperand\n' >> raw-marked.cue
  status=0
  native raw-marked.cue "$operand" > unsupported.json 2> unsupported.err || status=$?
  test "$status" -eq 2 && test ! -s unsupported.json && test -s unsupported.err
  grep -F 'scalar projection document profile' unsupported.err
  native "$operand" canonical/adapter.cue > recovered.json
  cmp recovered.json canonical/native.json
  for leaf in '[]' '["op"]' '["value","op"]' '["value","value","op"]' '["value","value","field"]'; do
    query --argjson leaf "$leaf" 'if $leaf==[] then {} else delpaths([$leaf]) end' canonical/expected.json > missing.json
    place '#InstructionRightOperand' missing.json missing.cue
    isolated eval missing.cue > /dev/null
    if isolated export missing.cue > missing.out 2> missing.err; then exit 1; fi
    test ! -s missing.out && test -s missing.err
  done
  # Genuine whole-body backfill and missing Right: explicitly bypass BOTH
  # dependent gates, keeping independent Core/Binary isolation live.
  query -n '{op:"try",value:{op:"group",value:{op:"lower",field:"left"}}}' > left.json
  leaf=$(query -c . left.json)
  printf '%s\n' 'package bootstrap' '#InstructionLowering & {cases:{' \
    "binaryRuntime:{parts:[_,_,_,_,$leaf,_]}" \
    "sum:{args:[_,$leaf]},less:{args:[_,$leaf]},lessEqual:{args:[_,$leaf]}" \
    "greater:{args:[_,$leaf]},greaterEqual:{args:[_,$leaf]},notEqual:{args:[_,$leaf]}" \
    "remainder:{args:[_,$leaf]},unify:{parts:[_,{args:[_,$leaf]},_]}" '}}' > all.cue
  policy backfill all.cue forward | json > backfill.json
  policy missing-right all.cue reverse | json > missing-right.json
  cmp backfill.json missing-right.json
  query --slurpfile leaf left.json -e '[.cases.binaryRuntime.parts[4],.cases.sum.args[1],.cases.less.args[1],.cases.lessEqual.args[1],.cases.greater.args[1],.cases.greaterEqual.args[1],.cases.notEqual.args[1],.cases.remainder.args[1],.cases.unify.parts[1].args[1]] == [range(9)|$leaf[0]]' backfill.json > /dev/null
  query -n '{op:"try",value:{op:"group",value:{op:"lower",field:([range(129)|"x"]|join(""))}}}' > long.json
  place '#InstructionRightOperand' long.json long.cue
  operand=long.cue
  policy accepted "$selector" forward > long-policy.json
  status=0
  env -i HOME="$PWD/home" PATH=/nonexistent "$driver" long-policy.json > long.rs 2> long.err || status=$?
  test "$status" -eq 2 && test ! -s long.rs && test -s long.err
  grep -F 'selector must contain 1..=128 bytes' long.err
''
