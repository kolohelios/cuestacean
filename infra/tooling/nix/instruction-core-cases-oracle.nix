# Verifier-only Go route and provider gates for the instruction core cases.
{
  bootstrapRoot,
  coreSources,
  instructionCoreConsumer,
  instructionOperandConsumer,
}:
''
  cp ${coreSources}/*.cue .
  schema=${bootstrapRoot + "/schema.cue"}
  bridge=${bootstrapRoot + "/lowering-fragments.cue"}
  selector=${bootstrapRoot + "/lowering.cue"}
  right=${bootstrapRoot + "/instruction-right-field.cue"}
  unary=${bootstrapRoot + "/instruction-unary-tables.cue"}
  text=${bootstrapRoot + "/instruction-module-text.cue"}
  first=${bootstrapRoot + "/instruction-module-first.cue"}
  step=${bootstrapRoot + "/instruction-module-step.cue"}
  cue export ${bootstrapRoot + "/native-policy-package.cue"} ${
    bootstrapRoot + "/instruction-binary-tables.cue"
  } > binary.json
  cue import -p bootstrap -l '#InstructionBinaryTables:' -o binary-placed.cue binary.json
  ${instructionCoreConsumer}
  core=instruction-core-cases.cue
  ${instructionOperandConsumer}
  binary_gate() { cue export "$schema" "$bridge" binary-placed.cue -e '#InstructionBinaryTables' > /dev/null; }
  policy() {
    core_gate || return
    right_gate || return
    binary_gate || return
    runtime_gate binary-placed.cue || return
    module_gate "$text" "$first" "$step" || return
    touch full-export-started
    if test "$2" = reverse; then
      cue export "$module" "$1" "$step" "$first" "$text" "$unary" binary-placed.cue "$runtime" "$group" "$operand" "$right" "$core" "$bridge" "$schema"
    else
      cue export "$module" "$schema" "$bridge" "$core" "$right" "$operand" "$group" "$runtime" binary-placed.cue "$unary" "$text" "$first" "$step" "$1"
    fi
  }
''
