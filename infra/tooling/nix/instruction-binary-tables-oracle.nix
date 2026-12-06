# Verifier-only routes: gate each placed table before the full policy export.
{
  pkgs,
  candidate,
  bootstrapRoot,
  tableSources,
  instructionCoreConsumer,
  instructionOperandConsumer,
}:
let
  stage = pkgs.lib.optionalString candidate (
    pkgs.lib.removeSuffix "\n" (import ./instruction-verifier-oracle.nix { inherit pkgs; })
    + "\nstage_instruction_bridge\n"
  );
  fullInstruction = if candidate then "full_instruction" else "cue";
in
''
  cp ${tableSources}/*.cue .
  schema=${bootstrapRoot + "/schema.cue"}
  bridge=${bootstrapRoot + "/lowering-fragments.cue"}
  ${stage}unary=${bootstrapRoot + "/instruction-unary-tables.cue"}
  text=${bootstrapRoot + "/instruction-module-text.cue"}
  first=${bootstrapRoot + "/instruction-module-first.cue"}
  step=${bootstrapRoot + "/instruction-module-step.cue"}
  selector=${bootstrapRoot + "/lowering.cue"}
  place() { cue import -f -p bootstrap -l '#InstructionBinaryTables:' -o "$2" "$1"; }
  gate() { cue export "$schema" "$bridge" "$1" -e '#InstructionBinaryTables' > /dev/null; }
  ${instructionCoreConsumer}
  right=${bootstrapRoot + "/instruction-right-field.cue"}
  ${instructionOperandConsumer}
  policy() {
    provider=$1; shift
    core_gate || return
    right_gate || return
    gate "$provider" || return
    runtime_gate "$provider" || return
    module_gate "$text" "$first" "$step" || return
    touch full-export-started
    ${fullInstruction} export "$module" "$schema" "$bridge" "$core" "$right" "$operand" "$group" "$runtime" "$unary" "$text" "$first" "$step" "$provider" "$@"
  }
  # Every raw oracle exports the SAME original default-free table source
  # independently, then imports and gates it; no old inline owner assists.
  raw() {
    cue export native-policy-package.cue "$1" > raw-tables.json || return
    shift
    place raw-tables.json raw-placed.cue || return
    policy raw-placed.cue "$@"
  }
''
