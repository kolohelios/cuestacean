# Verification-only original-source reconstruction and whole-Right materialization.
{ instructionGroupInverse }:
''
  # Restore ALL original cases/L before the existing R/Right inverse.
  ${instructionGroupInverse}
  restore_module "$bridge" module-original.cue
  restore_runtime module-original.cue runtime-original.cue
  restore_group runtime-original.cue group-original.cue
  body=$(tail -n 1 "$operand"); body="''${body#*: }"
  substitute group-original.cue old-bridge.cue \
    --replace-fail "let R = #InstructionRightOperand" "let R = $body" \
    --replace-fail $'#InstructionRightOperand: close({op: string, value: close({op: string, value: close({op: string, field: string})})})\n' "" \
    --replace-fail $'#InstructionRightField: close({field: string})\n' "" \
    --replace-fail '#InstructionRightField.field' '*"right" | "left"'
  originalBridge=$bridge; originalRight=$right; originalOperand=$operand
  # Both independently native stages; the adapter retains the WHOLE Right.
  materialize() {
    native "$right" "$rightRoot" > "$1/right.json"
    cp "$root" "$1/adapter.cue"
    chmod u+w "$1/adapter.cue"
    printf '\n#InstructionRightField: ' >> "$1/adapter.cue"
    cat "$1/right.json" >> "$1/adapter.cue"
    for input in "$right" "$rightRoot" "$operand" "$root" "$1/right.json" "$1/adapter.cue"; do
      test "$(wc -c < "$input")" -le 65536
    done
    native "$operand" "$1/adapter.cue" > "$1/native.json"
    native "$1/adapter.cue" "$operand" > "$1/reverse.json"
    native "$operand" "$1/adapter.cue" > "$1/repeat.json"
    for result in native reverse repeat; do
      test "$(wc -c < "$1/$result.json")" -le 65536
      cmp "$1/native.json" "$1/$result.json"
    done
  }
''
