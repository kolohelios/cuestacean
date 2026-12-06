# Verification-only: run the former publication probes once.
{
  bootstrapRoot,
  sources,
  canonicalConsumer,
  instructionCoreConsumer,
  instructionModuleConsumer,
  rightFieldConsumerProbe,
  instructionOperandConsumerProbe,
  instructionCoreConsumerProbe,
  instructionRuntimeConsumerProbe,
  jsonExports,
  binaryRuntime,
  binaryTables,
  coreCases,
  module,
  moduleControls,
  moduleText,
  operandCases,
  rightField,
  rightOperand,
  unaryTables,
  candidate ? false,
}:
let
  fullInstruction = if candidate then "full_instruction" else "cue";
  fullBridge = if candidate then ''"$staged_bridge"'' else "${sources}/lowering-fragments.cue";
in
''
  (
    mkdir -p canonical-go "$out/canonical-go"
    cd canonical-go
    out="$out/canonical-go"
    mkdir home
    argumentLog=setup-actual-arguments
    cue() {
      printf '%s\n' -- invocation "$@" >> "$argumentLog"
      env -i HOME="$PWD/home" PATH=/nonexistent "$oracle" "$@"
    }
    jq() { env -i HOME="$PWD/home" PATH=/nonexistent "$queryTool" "$@"; }
    cue import -p bootstrap -l '#InstructionBinaryTables:' \
      -o "$PWD/instruction-binary-tables.cue" \
      ${binaryTables}/instruction-binary-tables.json
    cue import -p bootstrap -l '#InstructionRightField:' \
      -o "$PWD/instruction-right-field.cue" \
      ${rightField}/right-field.json
    cue import -p bootstrap -l '#InstructionRightOperand:' \
      -o "$PWD/instruction-right-operand.cue" \
      ${rightOperand}/right-operand.json
    operand="$PWD/instruction-right-operand.cue"
    cue import -p bootstrap -l '#InstructionOperandCases:' \
      -o "$PWD/instruction-operand-cases.cue" \
      ${operandCases}/operand-cases.json
    group="$PWD/instruction-operand-cases.cue"
    cue import -p bootstrap -l '#InstructionBinaryRuntime:' \
      -o "$PWD/instruction-binary-runtime.cue" \
      ${binaryRuntime}/binary-runtime.json
    runtime="$PWD/instruction-binary-runtime.cue"
    ${instructionCoreConsumer}
    core=${coreCases}/instruction-core-cases.json
    ${instructionModuleConsumer}
    ${canonicalConsumer}
    export_policy() {
      case "$fixture" in
        lowering|tests/valid/lowering-left-twice|tests/valid/lowering-reverse) policy_gates || return ;;
      esac
      touch full-export-started
      ${fullInstruction} export "$@"
    }
    cue import -p bootstrap -l '#InstructionModule:' \
      -o "$PWD/instruction-module.cue" ${module}/module.json
    cue import -p bootstrap -l '#InstructionModuleText:' \
      -o "$PWD/instruction-module-text.cue" \
      ${moduleText}/instruction-module-text.json
    cue import -p bootstrap -l '#InstructionModuleFirst:' \
      -o "$PWD/instruction-module-first.cue" ${moduleControls}/first.json
    cue import -p bootstrap -l '#InstructionModuleStep:' \
      -o "$PWD/instruction-module-step.cue" ${moduleControls}/step.json
    # Imported cohort members are owned, fixed snapshots of exact constructor inputs.
    chmod a-w instruction-module{,-text,-first,-step}.cue
    moduleProviders=("$PWD/instruction-module-text.cue" ${sources}/instruction-module-first.cue ${sources}/instruction-module-step.cue)
    # Check the actual raw wrapper, including conditional calls.
    right="$PWD/instruction-right-field.cue"
    fixture=lowering
    consume_right() {
      rightProvider=$right
      export_policy ${sources}/schema.cue ${sources}/lowering-fragments.cue \
        "$core" "$right" "$operand" "$group" "$runtime" "$PWD/instruction-binary-tables.cue" \
        ${unaryTables}/instruction-unary-tables.json \
        "$module" "''${moduleProviders[@]}" right-backfill.cue
    }
    selectedGroup=$group; selectedRuntime=$runtime
    selectedModule="$PWD/instruction-module.cue"
    selectedModuleProviders=("$PWD/instruction-module-text.cue" "$PWD/instruction-module-first.cue" "$PWD/instruction-module-step.cue")
    runtime=${bootstrapRoot + "/instruction-binary-runtime.cue"}
    operand=${bootstrapRoot + "/instruction-right-operand.cue"}
    group=${bootstrapRoot + "/instruction-operand-cases.cue"}
    ${rightFieldConsumerProbe}
    consume_operand() { consume_right; }
    ${instructionOperandConsumerProbe}
    operand="$PWD/instruction-right-operand.cue"
    group=$selectedGroup; runtime=$selectedRuntime
    consume_core() {
      rightProvider=$right
      export_policy ${sources}/schema.cue ${sources}/lowering-fragments.cue \
        "$core" "$right" "$operand" "$group" "$runtime" "$PWD/instruction-binary-tables.cue" \
        ${unaryTables}/instruction-unary-tables.json \
        "$module" "''${moduleProviders[@]}" ${sources}/lowering.cue
    }
    ${instructionCoreConsumerProbe}
    ${instructionRuntimeConsumerProbe}
    module=$selectedModule; moduleProviders=("''${selectedModuleProviders[@]}")
    rm -f full-export-started
    if export_instruction unexpected > rejected-arguments.json 2> rejected-arguments.err; then exit 1; fi
    test ! -s rejected-arguments.json && test ! -e full-export-started
    # Poison inherited selection: the zero-argument boundary must ignore it.
    module=missing.cue; moduleProviders=(missing.cue); rightProvider=missing.cue
    export_instruction | jq -S . > canonical-recovery.json
    module=$selectedModule; moduleProviders=("''${selectedModuleProviders[@]}")
    argumentLog=canonical-actual-arguments
    : > "$argumentLog"
    export_instruction | jq -S . > first.json
    export_instruction | jq -S . > second.json
    cmp first.json second.json
    cmp first.json canonical-recovery.json
    mkdir -p "$out"
    cp first.json "$out/lowering.json"
    cmp first.json ${jsonExports}/lowering.json
    expected_call() { printf '%s\n' -- invocation "$@" >> expected-arguments; }
    : > expected-arguments
    for repeat in first second; do
      for helper in InstructionModuleText InstructionModuleFirst InstructionModuleStep InstructionModule; do
        expected_call export ${
          bootstrapRoot + "/instruction-module-schema.cue"
        } "$PWD/instruction-module.cue" "$PWD/instruction-module-text.cue" "$PWD/instruction-module-first.cue" "$PWD/instruction-module-step.cue" -e "#$helper"
      done
      expected_call export ${
        bootstrapRoot + "/instruction-core-cases-schema.cue"
      } ${coreCases}/instruction-core-cases.json
      expected_call export ${sources}/schema.cue ${sources}/lowering-fragments.cue "$PWD/instruction-right-field.cue" -e '#InstructionRightField'
      expected_call export ${sources}/schema.cue ${sources}/lowering-fragments.cue "$PWD/instruction-right-field.cue" "$PWD/instruction-right-operand.cue" -e '#InstructionRightOperand'
      expected_call export ${sources}/schema.cue ${sources}/lowering-fragments.cue "$PWD/instruction-right-field.cue" "$PWD/instruction-right-operand.cue" "$PWD/instruction-operand-cases.cue" -e '#InstructionOperandCases'
      expected_call export ${sources}/schema.cue ${sources}/lowering-fragments.cue "$PWD/instruction-binary-tables.cue" -e '#InstructionBinaryTables'
      expected_call export ${sources}/schema.cue ${sources}/lowering-fragments.cue "$PWD/instruction-right-field.cue" "$PWD/instruction-right-operand.cue" "$PWD/instruction-operand-cases.cue" "$PWD/instruction-binary-tables.cue" "$PWD/instruction-binary-runtime.cue" -e '#InstructionBinaryRuntime'
      expected_call export ${sources}/schema.cue ${fullBridge} ${coreCases}/instruction-core-cases.json "$PWD/instruction-right-field.cue" "$PWD/instruction-right-operand.cue" "$PWD/instruction-operand-cases.cue" "$PWD/instruction-binary-runtime.cue" "$PWD/instruction-binary-tables.cue" ${unaryTables}/instruction-unary-tables.json "$PWD/instruction-module.cue" "$PWD/instruction-module-text.cue" "$PWD/instruction-module-first.cue" "$PWD/instruction-module-step.cue" ${sources}/lowering.cue
    done
    cmp expected-arguments canonical-actual-arguments
    cp expected-arguments canonical-actual-arguments canonical-recovery.json "$out/"
  )
''
