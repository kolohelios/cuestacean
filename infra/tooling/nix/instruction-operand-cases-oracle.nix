# Verification-only operand-case inputs and fail-stop Go export gates.
{
  pkgs,
  candidate,
  bootstrapRoot,
  groupSources,
  operandSources,
  binaryTables,
  instructionCoreConsumer,
  instructionRuntimeConsumer,
}:
let
  stage = pkgs.lib.optionalString candidate (
    pkgs.lib.removeSuffix "\n" (import ./instruction-verifier-oracle.nix { inherit pkgs; })
    + "\nstage_instruction_bridge\n"
  );
  fullInstruction = if candidate then "full_instruction" else "cue";
in
{
  setup = ''
    schema=${bootstrapRoot + "/schema.cue"}
    bridge=${bootstrapRoot + "/lowering-fragments.cue"}
    ${stage}groupRoot=${groupSources}/instruction-operand-cases-export.cue
    operandRoot=${operandSources}/instruction-right-operand-export.cue
    rightRoot=${bootstrapRoot + "/instruction-right-field-export.cue"}
    ${instructionCoreConsumer}
    place '#InstructionBinaryTables' ${binaryTables}/instruction-binary-tables.json binary.cue
  '';
  policy = ''
    ${instructionRuntimeConsumer}
    policy() {
      core_gate || return
      cue export "$schema" "$bridge" binary.cue -e '#InstructionBinaryTables' > /dev/null || return
      cue export "$schema" "$bridge" "$right" -e '#InstructionRightField' > /dev/null || return
      cue export "$schema" "$bridge" "$right" "$operand" -e '#InstructionRightOperand' > /dev/null || return
      cue export "$schema" "$bridge" "$right" "$operand" "$group" -e '#InstructionOperandCases' > /dev/null || return
      runtime_gate binary.cue || return
      module_gate ${bootstrapRoot + "/instruction-module-text.cue"} ${
        bootstrapRoot + "/instruction-module-first.cue"
      } ${bootstrapRoot + "/instruction-module-step.cue"} || return
      touch full-export-started
      inputs=("$module" "$schema" "$bridge" "$core" "$right" "$operand" "$group" "$runtime" binary.cue
        ${bootstrapRoot + "/instruction-unary-tables.cue"} ${
          bootstrapRoot + "/instruction-module-text.cue"
        }
        ${bootstrapRoot + "/instruction-module-first.cue"} ${
          bootstrapRoot + "/instruction-module-step.cue"
        } "$context")
      if test "$1" = reverse; then
        reversed=(); for input in "''${inputs[@]}"; do reversed=("$input" "''${reversed[@]}"); done
        inputs=("''${reversed[@]}")
      fi
      ${fullInstruction} export "''${inputs[@]}"
    }
  '';
}
