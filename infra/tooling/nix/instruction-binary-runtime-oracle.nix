# Verification-only binary-runtime inputs and isolated Go export gates.
{
  pkgs,
  candidate,
  bootstrapRoot,
  runtimeSources,
  groupSources,
  operandSources,
  instructionCoreConsumer,
  instructionModuleConsumer,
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
    ${stage}root=${runtimeSources}/instruction-binary-runtime-export.cue
    groupRoot=${groupSources}/instruction-operand-cases-export.cue
    operandRoot=${operandSources}/instruction-right-operand-export.cue
    rightRoot=${bootstrapRoot + "/instruction-right-field-export.cue"}
    ${instructionCoreConsumer}
    ${instructionModuleConsumer}
  '';
  policy = ''
    policy() {
      core_gate || return
      cue export "$schema" "$bridge" "$right" -e '#InstructionRightField' > /dev/null || return
      cue export "$schema" "$bridge" "$right" "$operand" -e '#InstructionRightOperand' > /dev/null || return
      cue export "$schema" "$bridge" "$right" "$operand" "$group" -e '#InstructionOperandCases' > /dev/null || return
      cue export "$schema" "$bridge" "$binary" -e '#InstructionBinaryTables' > /dev/null || return
      cue export "$schema" "$bridge" "$right" "$operand" "$group" "$binary" "$runtime" \
        -e '#InstructionBinaryRuntime' > /dev/null || return
      module_gate ${bootstrapRoot + "/instruction-module-text.cue"} ${
        bootstrapRoot + "/instruction-module-first.cue"
      } ${bootstrapRoot + "/instruction-module-step.cue"} || return
      touch full-export-started
      inputs=("$module" "$schema" "$bridge" "$core" "$right" "$operand" "$group" "$binary" "$runtime"
        ${bootstrapRoot + "/instruction-unary-tables.cue"} ${
          bootstrapRoot + "/instruction-module-text.cue"
        }
        ${bootstrapRoot + "/instruction-module-first.cue"} ${
          bootstrapRoot + "/instruction-module-step.cue"
        }
        ${bootstrapRoot + "/lowering.cue"})
      if test "$1" = reverse; then
        reversed=(); for input in "''${inputs[@]}"; do reversed=("$input" "''${reversed[@]}"); done
        inputs=("''${reversed[@]}")
      fi
      ${fullInstruction} export "''${inputs[@]}"
    }
  '';
}
