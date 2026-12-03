# Verifier-only right-field export routes and isolated provider gates.
{
  bootstrapRoot,
  rightFieldSources,
  instructionCoreConsumer,
  instructionRuntimeConsumer,
}:
''
  cp ${rightFieldSources}/*.cue .
  schema=${bootstrapRoot + "/schema.cue"}
  bridge=${bootstrapRoot + "/lowering-fragments.cue"}
  unary=${bootstrapRoot + "/instruction-unary-tables.cue"}
  text=${bootstrapRoot + "/instruction-module-text.cue"}
  first=${bootstrapRoot + "/instruction-module-first.cue"}
  step=${bootstrapRoot + "/instruction-module-step.cue"}
  selector=${bootstrapRoot + "/lowering.cue"}
  owner=instruction-right-field.cue
  rightSelector=instruction-right-field-export.cue
  cue export ${bootstrapRoot + "/native-policy-package.cue"} ${
    bootstrapRoot + "/instruction-binary-tables.cue"
  } > binary.json
  cue import -p bootstrap -l '#InstructionBinaryTables:' -o binary-placed.cue binary.json
  binary_gate() { cue export "$schema" "$bridge" binary-placed.cue -e '#InstructionBinaryTables' > /dev/null; }
  isolated() { cue "$1" "$schema" "$bridge" "''${@:2}" -e '#InstructionRightField'; }
  operand=${bootstrapRoot + "/instruction-right-operand.cue"}
  group=${bootstrapRoot + "/instruction-operand-cases.cue"}
  right_gate() {
    isolated export "$@" > /dev/null || return
    cue export "$schema" "$bridge" "$operand" "$@" -e '#InstructionRightOperand' > /dev/null || return
    cue export "$schema" "$bridge" "$operand" "$group" "$@" -e '#InstructionOperandCases' > /dev/null
  }
  ${instructionCoreConsumer}
  ${instructionRuntimeConsumer}
  # All checks are fail-stop even when the caller uses if or ||.
  # Raw validation discards selected stdout and reloads the SAME owner.
  policy() {
    right=$1; context=$2; order=$3
    rightInputs=()
    if test -n "$right"; then rightInputs=("$right"); fi
    core_gate || return
    right_gate "''${rightInputs[@]}" || return
    binary_gate || return
    runtime_gate binary-placed.cue || return
    module_gate "$text" "$first" "$step" || return
    touch full-export-started
    inputs=("$module" "$schema" "$bridge" "$core" "$operand" "$group" "$runtime" "''${rightInputs[@]}" binary-placed.cue "$unary" "$text" "$first" "$step" "$context")
    if test "$order" = reverse; then
      cue export "$module" "$context" "$step" "$first" "$text" "$unary" binary-placed.cue "$runtime" "$group" "$operand" "''${rightInputs[@]}" "$core" "$bridge" "$schema"
    else
      cue export "''${inputs[@]}"
    fi
  }
''
