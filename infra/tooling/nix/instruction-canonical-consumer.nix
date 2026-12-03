# Shared production export boundary, also exercised by independent verification.
{
  bootstrapRoot,
  sources,
  coreCases,
  unaryTables,
}:
''
  policy_gates() {
    module_gate "''${moduleProviders[@]}" || return
    core_gate || return
    cue export ${sources}/schema.cue ${sources}/lowering-fragments.cue "$rightProvider" -e '#InstructionRightField' > /dev/null || return
    cue export ${sources}/schema.cue ${sources}/lowering-fragments.cue "$rightProvider" "$operand" -e '#InstructionRightOperand' > /dev/null || return
    cue export ${sources}/schema.cue ${sources}/lowering-fragments.cue "$rightProvider" "$operand" "$group" -e '#InstructionOperandCases' > /dev/null || return
    cue export ${sources}/schema.cue ${sources}/lowering-fragments.cue "$PWD/instruction-binary-tables.cue" -e '#InstructionBinaryTables' > /dev/null || return
    cue export ${sources}/schema.cue ${sources}/lowering-fragments.cue "$rightProvider" "$operand" "$group" "$PWD/instruction-binary-tables.cue" "$runtime" -e '#InstructionBinaryRuntime' > /dev/null || return
  }
  export_instruction() {
    test "$#" -eq 0 || return 2
    local module="$PWD/instruction-module.cue"
    local core=${coreCases}/instruction-core-cases.json
    local coreShape=${bootstrapRoot + "/instruction-core-cases-schema.cue"}
    local rightProvider="$PWD/instruction-right-field.cue"
    local operand="$PWD/instruction-right-operand.cue"
    local group="$PWD/instruction-operand-cases.cue"
    local runtime="$PWD/instruction-binary-runtime.cue"
    local moduleProviders=("$PWD/instruction-module-text.cue" "$PWD/instruction-module-first.cue" "$PWD/instruction-module-step.cue")
    local inputs=(${sources}/schema.cue ${sources}/lowering-fragments.cue
      "$core" "$rightProvider" "$operand" "$group" "$runtime"
      "$PWD/instruction-binary-tables.cue" ${unaryTables}/instruction-unary-tables.json
      "$module" "''${moduleProviders[@]}" ${sources}/lowering.cue)
    policy_gates || return
    touch full-export-started
    cue export "''${inputs[@]}"
  }
''
