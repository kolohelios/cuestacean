# Module-control provider completeness and schema rejection.
{ candidate }:
let
  fullInstruction = if candidate then "full_instruction" else "cue";
in
''
  # Missing providers AND missing op slots stay incomplete, never filled
  # by the literals removed from the bridge.
  for missing in both first step first-op step-op; do
    providers=()
    case "$missing" in
      first) providers=(step-placed.cue) ;;
      step) providers=(first-placed.cue) ;;
      first-op)
        printf '%s\n' 'package bootstrap' '#InstructionModuleFirst: {}' > shape.cue
        providers=(shape.cue step-placed.cue) ;;
      step-op)
        printf '%s\n' 'package bootstrap' '#InstructionModuleStep: {}' > shape.cue
        providers=(first-placed.cue shape.cue) ;;
    esac
    core_gate
    binary_gate
    right_gate
    runtime_gate binary-placed.cue
    ${fullInstruction} eval "$module" "$schema" "$bridge" "$core" "$right" "$operand" "$group" "$runtime" "$text" "$unary" binary-placed.cue "''${providers[@]}" "$selector" > /dev/null
    controlProviders=("''${providers[@]}")
    if base "''${providers[@]}" "$selector" > failed.json 2> failed.err; then exit 1; fi
    test ! -s failed.json && test -s failed.err
    grep -F 'incomplete value' failed.err
  done
  for kind in First Step; do
    case "$kind" in First) data=first.json; other=step-placed.cue ;; Step) data=step.json; other=first-placed.cue ;; esac
    for invalid in '.op=1' '.extra=true' '.op="unknownModuleOp"'; do
      env -i HOME="$PWD/home" PATH=/nonexistent "$jq" "$invalid" "$data" > invalid.json
      place invalid.json "$kind" invalid.cue
      controlProviders=(invalid.cue "$other")
      if base invalid.cue "$other" "$selector" > failed.json 2> failed.err; then exit 1; fi
      test ! -s failed.json && test -s failed.err
    done
  done
''
