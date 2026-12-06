# Verification-only module-text export routes and isolated provider gates.
{
  pkgs,
  candidate,
  bootstrapRoot,
  textSources,
  instructionOperandConsumer,
  instructionCoreConsumer,
}:
let
  stage = pkgs.lib.optionalString candidate (
    pkgs.lib.removeSuffix "\n" (import ./instruction-verifier-oracle.nix { inherit pkgs; })
    + "\nstage_instruction_bridge\n"
  );
  fullInstruction = if candidate then "full_instruction" else "cue";
in
''
  cp ${textSources}/*.cue .
  helper=instruction-module-text.cue
  textSelector=instruction-module-text-export.cue
  schema=${bootstrapRoot + "/schema.cue"}
  bridge=${bootstrapRoot + "/lowering-fragments.cue"}
  ${stage}unary=${bootstrapRoot + "/instruction-unary-tables.cue"}
  firstOwner=${bootstrapRoot + "/instruction-module-first.cue"}
  stepOwner=${bootstrapRoot + "/instruction-module-step.cue"}
  selector=${bootstrapRoot + "/lowering.cue"}
  native() { env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$1" "$textSelector"; }
  place() { cue import -f -p bootstrap -l '#InstructionModuleText:' -o placed.cue "$1"; }
  cue export ${bootstrapRoot + "/native-policy-package.cue"} ${
    bootstrapRoot + "/instruction-binary-tables.cue"
  } > binary.json
  cue import -p bootstrap -l '#InstructionBinaryTables:' -o binary-placed.cue binary.json
  binary_gate() { cue export "$schema" "$bridge" binary-placed.cue -e '#InstructionBinaryTables' > /dev/null; }
  right=${bootstrapRoot + "/instruction-right-field.cue"}
  ${instructionOperandConsumer}
  ${instructionCoreConsumer}
  binary_export() { core_gate || return; right_gate || return; binary_gate || return; runtime_gate binary-placed.cue || return; module_gate "''${textProviders[@]}" "$firstOwner" "$stepOwner" || return; touch full-export-started; ${fullInstruction} export "$module" "$core" "$right" "$operand" "$group" "$runtime" "$@" binary-placed.cue; }
  raw() { local textProviders=("$helper"); binary_export "$schema" "$bridge" "$unary" "$firstOwner" "$stepOwner" "$helper" "$@"; }
  complete() { local textProviders=(placed.cue); binary_export "$schema" "$bridge" "$unary" "$firstOwner" "$stepOwner" placed.cue "$@"; }
''
