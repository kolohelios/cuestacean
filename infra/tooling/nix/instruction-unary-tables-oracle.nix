# Verifier-only native and Go route comparisons and provider probes.
{
  pkgs,
  candidate,
  bootstrapRoot,
  tables,
  jsonExports,
  instructionOperandConsumer,
  instructionCoreConsumer,
  rightFieldConsumerProbe,
  instructionOperandConsumerProbe,
  instructionCoreConsumerProbe,
  instructionRuntimeConsumerProbe,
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
  ${stage}selector=${bootstrapRoot + "/lowering.cue"}
  cp ${tables.sources}/*.cue .
  # Raw text remains an oracle input, not a unary-constructor dependency.
  moduleText=${bootstrapRoot + "/instruction-module-text.cue"}
  firstOwner=${bootstrapRoot + "/instruction-module-first.cue"}
  stepOwner=${bootstrapRoot + "/instruction-module-step.cue"}
  # Independent Go-only table provider, never an input to native construction.
  cue export ${bootstrapRoot + "/native-policy-package.cue"} ${
    bootstrapRoot + "/instruction-binary-tables.cue"
  } > binary.json
  cue import -p bootstrap -l '#InstructionBinaryTables:' -o binary-placed.cue binary.json
  binary_gate() { cue export "$schema" "$bridge" binary-placed.cue -e '#InstructionBinaryTables' > /dev/null; }
  right=${bootstrapRoot + "/instruction-right-field.cue"}
  ${instructionOperandConsumer}
  ${instructionCoreConsumer}
  binary_export() { core_gate || return; right_gate || return; binary_gate || return; runtime_gate binary-placed.cue || return; module_gate "$moduleText" "$firstOwner" "$stepOwner" || return; touch full-export-started; ${fullInstruction} export "$module" "$core" "$right" "$operand" "$group" "$runtime" "$@" binary-placed.cue; }
  raw() { binary_export "$schema" "$bridge" "$moduleText" "$firstOwner" "$stepOwner" instruction-unary-tables.cue "$@"; }
  complete() { binary_export "$schema" "$bridge" "$moduleText" "$firstOwner" "$stepOwner" "$@"; }
  native instruction-unary-tables.cue > tables.json
  cmp tables.json ${tables.artifact}/instruction-unary-tables.json
  test "$(wc -c < tables.json)" -eq 2107
  cue export native-policy-package.cue instruction-unary-tables.cue | json > oracle-tables.json
  cmp tables.json oracle-tables.json
  raw "$selector" | json > raw.json
  consume_right() { complete tables.json right-backfill.cue; }
  ${rightFieldConsumerProbe}
  consume_operand() { consume_right; }
  ${instructionOperandConsumerProbe}
  consume_core() { complete tables.json "$selector"; }
  ${instructionCoreConsumerProbe}
  ${instructionRuntimeConsumerProbe}
  complete tables.json "$selector" | json > complete.json
  cmp raw.json complete.json
  cmp complete.json ${jsonExports}/lowering.json
  binary_export "$selector" tables.json "$stepOwner" "$firstOwner" "$moduleText" "$bridge" "$schema" | json > reversed.json
  cmp complete.json reversed.json
''
