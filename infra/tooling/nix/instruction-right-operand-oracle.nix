# Right-operand verification routes, isolated provider gates, and legacy comparison.
{
  bootstrapRoot,
  instructionCoreConsumer,
  instructionRuntimeConsumer,
}:
''
  schema=${bootstrapRoot + "/schema.cue"}
  bridge=${bootstrapRoot + "/lowering-fragments.cue"}
  right=${bootstrapRoot + "/instruction-right-field.cue"}
  operand=${bootstrapRoot + "/instruction-right-operand.cue"}
  root=${bootstrapRoot + "/instruction-right-operand-export.cue"}
  rightRoot=${bootstrapRoot + "/instruction-right-field-export.cue"}
  unary=${bootstrapRoot + "/instruction-unary-tables.cue"}
  text=${bootstrapRoot + "/instruction-module-text.cue"}
  first=${bootstrapRoot + "/instruction-module-first.cue"}
  step=${bootstrapRoot + "/instruction-module-step.cue"}
  selector=${bootstrapRoot + "/lowering.cue"}
  ${instructionCoreConsumer}
  cue export ${bootstrapRoot + "/native-policy-package.cue"} ${
    bootstrapRoot + "/instruction-binary-tables.cue"
  } > binary.json
  place '#InstructionBinaryTables' binary.json binary-placed.cue
  binary_gate() { cue export "$schema" "$bridge" binary-placed.cue -e '#InstructionBinaryTables' > /dev/null; }
  right_gate() { cue export "$schema" "$bridge" "$right" -e '#InstructionRightField' > /dev/null; }
  isolated() { cue "$1" "$schema" "$bridge" "$right" "''${@:2}" -e '#InstructionRightOperand'; }
  operand_gate() { isolated export "$operand" > /dev/null; }
  group=${bootstrapRoot + "/instruction-operand-cases.cue"}
  group_gate() { cue export "$schema" "$bridge" "$right" "$operand" "$group" -e '#InstructionOperandCases' > /dev/null; }
  ${instructionRuntimeConsumer}
  policy() {
    mode=$1; context=$2; order=$3
    core_gate || return
    binary_gate || return
    providers=()
    case "$mode" in
      accepted) right_gate || return; operand_gate || return; group_gate || return; runtime_gate binary-placed.cue || return; providers=("$right" "$operand" "$group" "$runtime") ;;
      backfill) right_gate || return; providers=("$right" "$group" "$runtime") ;;
      missing-right) providers=("$operand" "$group" "$runtime") ;;
      legacy) ;;
      *) return 1 ;;
    esac
    module_gate "$text" "$first" "$step" || return
    moduleInputs=("$module")
    if test "$mode" = legacy; then moduleInputs=(); fi
    touch full-export-started
    if test "$order" = reverse; then
      cue export "''${moduleInputs[@]}" "$context" "$step" "$first" "$text" "$unary" binary-placed.cue "''${providers[@]}" "$core" "$bridge" "$schema"
    else
      cue export "''${moduleInputs[@]}" "$schema" "$bridge" "$core" "''${providers[@]}" binary-placed.cue "$unary" "$text" "$first" "$step" "$context"
    fi
  }
''
