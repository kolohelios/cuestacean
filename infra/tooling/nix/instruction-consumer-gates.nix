# Shared completeness gates for instruction consumers, not producer inputs.
{ bootstrapRoot }:
rec {
  instructionOperandConsumer = ''
    group=${bootstrapRoot + "/instruction-operand-cases.cue"}
    group_gate() { cue export "$schema" "$bridge" "$right" "$operand" "$group" -e '#InstructionOperandCases' > /dev/null; }
    operand=${bootstrapRoot + "/instruction-right-operand.cue"}
    operand_gate() { cue export "$schema" "$bridge" "$right" "$operand" -e '#InstructionRightOperand' > /dev/null; }
    right_gate() {
      cue export "$schema" "$bridge" "$right" -e '#InstructionRightField' > /dev/null || return
      operand_gate || return
      group_gate
    }
    ${instructionRuntimeConsumer}
  '';
  # Only completeness/types: identity comes from closed selection or raw owners.
  instructionModuleConsumer = ''
    module=${bootstrapRoot + "/instruction-module.cue"}
    module_gate() {
      local helper
      for helper in InstructionModuleText InstructionModuleFirst InstructionModuleStep InstructionModule; do
        cue export ${bootstrapRoot + "/instruction-module-schema.cue"} "$module" "$@" \
          -e "#$helper" > /dev/null || return
      done
    }
  '';
  instructionRuntimeConsumer = ''
    ${instructionModuleConsumer}
    runtime=${bootstrapRoot + "/instruction-binary-runtime.cue"}
    runtime_gate() { cue export "$schema" "$bridge" "$right" "$operand" "$group" "$1" "$runtime" -e '#InstructionBinaryRuntime' > /dev/null; }
  '';
  # Consumer-only validation: no policy schema/context may complete core DATA.
  instructionCoreConsumer = ''
    core=${bootstrapRoot + "/instruction-core-cases.cue"}
    coreShape=${bootstrapRoot + "/instruction-core-cases-schema.cue"}
    core_gate() { cue export "$coreShape" "$core" > /dev/null; }
  '';
}
