# Verification-only module export routes and provider placement.
{
  pkgs,
  candidate,
  bootstrapRoot,
  moduleSources,
  instructionCoreConsumer,
  instructionModuleConsumer,
  instructionModuleInverse,
  canonicalConsumer,
  unaryTables,
  rightField,
  rightOperand,
  operandCases,
  binaryRuntime,
  binaryTables,
  instructionModule,
  moduleText,
  moduleControls,
}:
let
  stage = pkgs.lib.optionalString candidate (
    pkgs.lib.removeSuffix "\n" (import ./instruction-verifier-oracle.nix { inherit pkgs; })
    + "\nstage_instruction_bridge\n"
  );
  fullInstruction = if candidate then "full_instruction" else "cue";
in
''
  schema=${bootstrapRoot + "/schema.cue"}
  bridge=${bootstrapRoot + "/lowering-fragments.cue"}
  ${stage}shape=${bootstrapRoot + "/instruction-module-schema.cue"}
  root=${moduleSources}/instruction-module-export.cue
  ${instructionCoreConsumer}
  ${instructionModuleConsumer}
  ${instructionModuleInverse}
  restore_module "$bridge" original-bridge.cue
  test "$(sha256sum original-bridge.cue | cut -d ' ' -f 1)" = 4ee28528b98d8a47d9c39566f18457d4b3ef77b22428a180df84764071db6582
  ${canonicalConsumer}
  # The same actual raw consumer constructs arrays only AFTER selection.
  policy() {
    local moduleProviders=("$text" "$first" "$step")
    local rightProvider="$PWD/instruction-right-field.cue"
    local operand="$PWD/instruction-right-operand.cue"
    local group="$PWD/instruction-operand-cases.cue"
    local runtime="$PWD/instruction-binary-runtime.cue"
    policy_gates || return
    local inputs=("$schema" "$bridge" "$core" "$rightProvider" "$operand" "$group" "$runtime"
      "$PWD/instruction-binary-tables.cue" ${unaryTables}/instruction-unary-tables.json
      "$module" "''${moduleProviders[@]}" "$context")
    if test "$1" = reverse; then
      local reversed=(); local input
      for input in "''${inputs[@]}"; do reversed=("$input" "''${reversed[@]}"); done
      inputs=("''${reversed[@]}")
    fi
    touch full-export-started
    ${fullInstruction} export "''${inputs[@]}"
  }
  for provider in RightField RightOperand OperandCases BinaryRuntime BinaryTables; do
    case "$provider" in
      RightField) data=${rightField}/right-field.json; name=right-field ;;
      RightOperand) data=${rightOperand}/right-operand.json; name=right-operand ;;
      OperandCases) data=${operandCases}/operand-cases.json; name=operand-cases ;;
      BinaryRuntime) data=${binaryRuntime}/binary-runtime.json; name=binary-runtime ;;
      BinaryTables) data=${binaryTables}/instruction-binary-tables.json; name=binary-tables ;;
    esac
    place "#Instruction$provider" "$data" "instruction-$name.cue"
  done
  place '#InstructionModule' ${instructionModule}/module.json instruction-module.cue
  place '#InstructionModuleText' ${moduleText}/instruction-module-text.json instruction-module-text.cue
  place '#InstructionModuleFirst' ${moduleControls}/first.json instruction-module-first.cue
  place '#InstructionModuleStep' ${moduleControls}/step.json instruction-module-step.cue
''
