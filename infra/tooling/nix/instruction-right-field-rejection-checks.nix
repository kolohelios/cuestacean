# Isolated right-field rejection, bypass witness, and typed compiler boundary.
{ candidate }:
let
  fullInstruction = if candidate then "full_instruction" else "cue";
in
''
  # Missing provider/field: eval succeeds in isolation, export is EMPTY.
  printf '%s\n' 'package bootstrap' '#InstructionRightField: {}' > missing.cue
  for missing in owner field; do
    providers=()
    if test "$missing" = field; then providers=(missing.cue); fi
    isolated eval "''${providers[@]}" > "$missing-eval.cue"
    if isolated export "''${providers[@]}" > "$missing.json" 2> "$missing.err"; then exit 1; fi
    test ! -s "$missing.json" && test -s "$missing.err"
  done
  # Explicit verification-only bypass: all nine contexts backfill R.
  core_gate
  binary_gate
  module_gate "$text" "$first" "$step"
  ${fullInstruction} export "$module" "$schema" "$bridge" "$core" "$operand" "$group" "$runtime" "$text" "$unary" "$first" "$step" binary-placed.cue canonical/all/context.cue | json > bypass-all-left.json
  cmp bypass-all-left.json canonical/all/raw-forward.json
  # Exercise the ACTUAL policy wrapper under both if and ||, including
  # the context that could conceal a missing input without isolation.
  for missing in missing.cue ""; do
    rm -f full-export-started
    if policy "$missing" canonical/all/context.cue forward > stopped.json 2> stopped.err; then exit 1; fi
    test ! -e full-export-started && test ! -s stopped.json && test -s stopped.err
    status=0
    policy "$missing" canonical/all/context.cue reverse > stopped-or.json 2> stopped-or.err || status=$?
    test "$status" -ne 0
    test ! -e full-export-started && test ! -s stopped-or.json && test -s stopped-or.err
  done
  for invalid in '{field:1}' '{field:"right",extra:true}'; do
    printf '%s\n' 'package bootstrap' "#InstructionRightField: $invalid" > invalid.cue
    if policy invalid.cue "$selector" forward > invalid.json 2> invalid.err; then exit 1; fi
    test ! -s invalid.json && test -s invalid.err
  done
  # Empty is accepted by the string-only helper, rejected by full schema.
  printf '%s\n' 'package bootstrap' '#InstructionRightField:{field:""}' > empty.cue
  right_gate empty.cue
  if policy empty.cue "$selector" forward > empty.json 2> empty.err; then exit 1; fi
  test ! -s empty.json && test -s empty.err
  # 129 nonempty bytes instead pass Go and reach the REAL typed compiler.
  query -n '{field:([range(129)|"x"]|join(""))}' > long.json
  place long.json long.cue
  policy long.cue "$selector" forward > long-policy.json
  status=0
  env -i HOME="$PWD/home" PATH=/nonexistent "$driver" long-policy.json > long.rs 2> long.err || status=$?
  test "$status" -eq 2 && test ! -s long.rs && test -s long.err
  grep -F 'selector must contain 1..=128 bytes' long.err
''
