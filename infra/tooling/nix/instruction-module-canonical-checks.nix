# Exact canonical consumer arguments and isolated provider probe.
{
  bootstrapRoot,
  candidate,
  canonicalSources,
  coreCases,
  unaryTables,
  instructionModuleConsumerProbe,
}:
let
  finalBridge = if candidate then "$staged_bridge" else "$sources/lowering-fragments.cue";
  refuseExtra = if candidate then " || exit 1" else "";
in
''
  # The genuine zero-argument canonical boundary ignores inherited providers.
  module=absent.cue; text=absent.cue; first=absent.cue; step=absent.cue
  moduleProviders=(absent.cue); rightProvider=absent.cue; context=absent.cue; coreShape=absent.cue
  : > actual-arguments; rm -f full-export-started
  status=0
  export_instruction unexpected > extra.json 2> extra.err || status=$?
  test "$status" -eq 2 && test ! -s extra.json && test ! -s actual-arguments && test ! -e full-export-started${refuseExtra}
  export_instruction > closed-policy.json
  json < closed-policy.json > closed-sorted.json
  cmp closed-sorted.json published-policy.json
  # Assert EVERY actual argument of all gates and the full invocation.
  expected_call() { printf '%s\n' -- invocation "$@" >> expected-arguments; }
  : > expected-arguments
  for helper in InstructionModuleText InstructionModuleFirst InstructionModuleStep InstructionModule; do
    expected_call export "$shape" "$PWD/instruction-module.cue" "$PWD/instruction-module-text.cue" "$PWD/instruction-module-first.cue" "$PWD/instruction-module-step.cue" -e "#$helper"
  done
  expected_call export ${
    bootstrapRoot + "/instruction-core-cases-schema.cue"
  } ${coreCases}/instruction-core-cases.json
  sources=${canonicalSources}
  expected_call export "$sources/schema.cue" "$sources/lowering-fragments.cue" "$PWD/instruction-right-field.cue" -e '#InstructionRightField'
  expected_call export "$sources/schema.cue" "$sources/lowering-fragments.cue" "$PWD/instruction-right-field.cue" "$PWD/instruction-right-operand.cue" -e '#InstructionRightOperand'
  expected_call export "$sources/schema.cue" "$sources/lowering-fragments.cue" "$PWD/instruction-right-field.cue" "$PWD/instruction-right-operand.cue" "$PWD/instruction-operand-cases.cue" -e '#InstructionOperandCases'
  expected_call export "$sources/schema.cue" "$sources/lowering-fragments.cue" "$PWD/instruction-binary-tables.cue" -e '#InstructionBinaryTables'
  expected_call export "$sources/schema.cue" "$sources/lowering-fragments.cue" "$PWD/instruction-right-field.cue" "$PWD/instruction-right-operand.cue" "$PWD/instruction-operand-cases.cue" "$PWD/instruction-binary-tables.cue" "$PWD/instruction-binary-runtime.cue" -e '#InstructionBinaryRuntime'
  expected_call export "$sources/schema.cue" "${finalBridge}" ${coreCases}/instruction-core-cases.json "$PWD/instruction-right-field.cue" "$PWD/instruction-right-operand.cue" "$PWD/instruction-operand-cases.cue" "$PWD/instruction-binary-runtime.cue" "$PWD/instruction-binary-tables.cue" ${unaryTables}/instruction-unary-tables.json "$PWD/instruction-module.cue" "$PWD/instruction-module-text.cue" "$PWD/instruction-module-first.cue" "$PWD/instruction-module-step.cue" "$sources/lowering.cue"
  cmp expected-arguments actual-arguments
  coreShape=${bootstrapRoot + "/instruction-core-cases-schema.cue"}
  module=canonical/placed-module.cue; text=canonical/placed-text.cue; first=canonical/placed-first.cue; step=canonical/placed-step.cue
  context=${bootstrapRoot + "/lowering.cue"}
  consume_module() { policy forward; }
  ${instructionModuleConsumerProbe}
''
