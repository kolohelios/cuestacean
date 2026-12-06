# Module-text readiness and rejection controls.
{ candidate }:
let
  fullInstruction = if candidate then "full_instruction" else "cue";
in
''
  # Missing slots are readiness failures, not schema conflicts. A header
  # operand of + reports non-concreteness rather than 'incomplete value'.
  not_ready() {
    local textProviders=("$@")
    core_gate || return
    binary_gate
    right_gate
    runtime_gate binary-placed.cue || return
    ${fullInstruction} eval "$module" "$schema" "$bridge" "$core" "$right" "$operand" "$group" "$runtime" "$unary" "$firstOwner" "$stepOwner" binary-placed.cue "$@" "$selector" > /dev/null
    if binary_export "$schema" "$bridge" "$unary" "$firstOwner" "$stepOwner" "$@" "$selector" > failed.json 2> failed.err; then exit 1; fi
    test ! -s failed.json && test -s failed.err
    grep -E 'non-concrete value string in operand to \+|incomplete value string' failed.err
  }
  not_ready
  printf '%s\n' 'package bootstrap' '#InstructionModuleText: {header:string,footer:string}' > shape.cue
  not_ready shape.cue
  for slot in header footer; do
    env -i HOME="$PWD/home" PATH=/nonexistent "$jq" --arg slot "$slot" 'del(.[$slot])' text.json > missing.json
    place missing.json
    not_ready placed.cue
  done
  for invalid in '.header=1' '.footer=false' '.extra="unexpected"'; do
    env -i HOME="$PWD/home" PATH=/nonexistent "$jq" "$invalid" text.json > invalid.json
    place invalid.json
    core_gate
    binary_gate
    right_gate
    runtime_gate binary-placed.cue
    if ${fullInstruction} eval "$module" "$schema" "$bridge" "$core" "$right" "$operand" "$group" "$runtime" "$unary" "$firstOwner" "$stepOwner" binary-placed.cue placed.cue "$selector" > failed.eval 2> failed.err; then exit 1; fi
    if complete "$selector" > failed.json 2> failed.err; then exit 1; fi
    test ! -s failed.json && test -s failed.err
    grep -E 'conflicting values|field not allowed' failed.err
  done
  substitute "$textSelector" unknown.cue --replace-fail '#InstructionModuleText' '#MissingInstructionModuleText'
  if env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$helper" unknown.cue > failed.json 2> failed.err; then exit 1; fi
  test ! -s failed.json && test -s failed.err
  grep -F 'unknown' failed.err
''
