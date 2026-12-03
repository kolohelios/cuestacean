# Verifier-only module-control export routes and isolated provider gates.
{
  bootstrapRoot,
  controlSources,
  instructionOperandConsumer,
  instructionCoreConsumer,
}:
''
  cp ${controlSources}/*.cue .
  schema=${bootstrapRoot + "/schema.cue"}
  bridge=${bootstrapRoot + "/lowering-fragments.cue"}
  text=${bootstrapRoot + "/instruction-module-text.cue"}
  unary=${bootstrapRoot + "/instruction-unary-tables.cue"}
  selector=${bootstrapRoot + "/lowering.cue"}
  first=instruction-module-first.cue
  step=instruction-module-step.cue
  cue export ${bootstrapRoot + "/native-policy-package.cue"} ${
    bootstrapRoot + "/instruction-binary-tables.cue"
  } > binary.json
  cue import -p bootstrap -l '#InstructionBinaryTables:' -o binary-placed.cue binary.json
  binary_gate() { cue export "$schema" "$bridge" binary-placed.cue -e '#InstructionBinaryTables' > /dev/null; }
  right=${bootstrapRoot + "/instruction-right-field.cue"}
  ${instructionOperandConsumer}
  ${instructionCoreConsumer}
  binary_export() { core_gate || return; right_gate || return; binary_gate || return; runtime_gate binary-placed.cue || return; module_gate "$text" "''${controlProviders[@]}" || return; touch full-export-started; cue export "$module" "$core" "$right" "$operand" "$group" "$runtime" "$@" binary-placed.cue; }
  base() { binary_export "$schema" "$bridge" "$text" "$unary" "$@"; }
  raw() { local controlProviders=("$first" "$step"); base "$first" "$step" "$@"; }
  selected() { local controlProviders=(first-placed.cue step-placed.cue); base first-placed.cue step-placed.cue "$@"; }
''
