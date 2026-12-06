# Verifier-only rebuild of native and raw Go policy routes from staged sources.
{
  candidate ? false,
}:
let
  fullInstruction = if candidate then "full_instruction" else "cue";
in
''
  rebuild() {
    native_pair raw/instruction-unary-tables.cue raw/native-policy-package.cue unary
    native_pair raw/instruction-core-cases.cue raw/native-policy-package.cue core
    native_pair raw/instruction-binary-tables.cue raw/native-policy-package.cue binary
    native_pair raw/instruction-right-field.cue raw/instruction-right-field-export.cue right
    cp raw/instruction-right-operand-export.cue r-adapter.cue; chmod u+w r-adapter.cue
    printf '\n#InstructionRightField: ' >> r-adapter.cue; cat right-forward-first.json >> r-adapter.cue
    native_pair raw/instruction-right-operand.cue r-adapter.cue r
    cp raw/instruction-operand-cases-export.cue g-adapter.cue; chmod u+w g-adapter.cue
    printf '\n#InstructionRightOperand: ' >> g-adapter.cue; cat r-forward-first.json >> g-adapter.cue
    native_pair raw/instruction-operand-cases.cue g-adapter.cue operand-cases
    cp raw/instruction-binary-runtime-export.cue runtime-adapter.cue; chmod u+w runtime-adapter.cue
    printf '\n#InstructionBinaryTables: ' >> runtime-adapter.cue; cat binary-forward-first.json >> runtime-adapter.cue
    printf '\n#InstructionOperandCases: ' >> runtime-adapter.cue; cat operand-cases-forward-first.json >> runtime-adapter.cue
    printf '\n#InstructionRightOperand: ' >> runtime-adapter.cue; cat r-forward-first.json >> runtime-adapter.cue
    native_pair raw/instruction-binary-runtime.cue runtime-adapter.cue runtime
    for provider in text first step; do
      native_pair "raw/instruction-module-$provider.cue" "raw/instruction-module-$provider-export.cue" "$provider"
    done
    cp raw/instruction-module-export.cue module-adapter.cue; chmod u+w module-adapter.cue
    printf '\n#InstructionModuleText: ' >> module-adapter.cue; cat text-forward-first.json >> module-adapter.cue
    printf '\n#InstructionModuleFirst: ' >> module-adapter.cue; cat first-forward-first.json >> module-adapter.cue
    printf '\n#InstructionModuleStep: ' >> module-adapter.cue; cat step-forward-first.json >> module-adapter.cue
    native_pair raw/instruction-module.cue module-adapter.cue module
    package=raw/native-policy-package.cue
    groupOwner=raw/instruction-policy-group.cue; shellOwner=raw/instruction-policy-shell.cue
    groupData=operand-cases-forward-first.json; binaryData=binary-forward-first.json; runtimeData=runtime-forward-first.json
    coreData=core-forward-first.json; unaryData=unary-forward-first.json; moduleData=module-forward-first.json
    placements
    assemble_policy native-policy.json
  }
  raw_policy() {
    cue export raw/native-policy-package.cue raw/instruction-binary-tables.cue > raw-binary.json || return
    cue import -f -p bootstrap -l '#InstructionBinaryTables:' -o instruction-binary-tables.cue raw-binary.json || return
    core=raw/instruction-core-cases.cue
    rightProvider=raw/instruction-right-field.cue; operand=raw/instruction-right-operand.cue
    group=raw/instruction-operand-cases.cue; runtime=raw/instruction-binary-runtime.cue
    module=raw/instruction-module.cue
    moduleProviders=(raw/instruction-module-text.cue raw/instruction-module-first.cue raw/instruction-module-step.cue)
    policy_gates || return
    ${fullInstruction} export "$sources/schema.cue" "$sources/lowering-fragments.cue" "$core" \
      "$rightProvider" "$operand" "$group" "$runtime" instruction-binary-tables.cue \
      raw/instruction-unary-tables.cue "$module" "''${moduleProviders[@]}" "$sources/lowering.cue"
  }
''
