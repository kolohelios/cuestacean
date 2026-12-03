# Source reconstruction for legacy comparisons, never a constructor input.
{ bootstrapRoot }:
rec {
  instructionModuleInverse = ''
    restore_module() {
      awk -v owner=${bootstrapRoot + "/instruction-module.cue"} '
        BEGIN {
          while ((getline line < owner) > 0) {
            if (line ~ /^\tmodule:/) copying = 1
            if (copying) body = body line "\n"
            if (copying && line == "\t}]") break
          }
        }
        /^#InstructionModule: close\(\{module: _\}\)$/ { skip = 1; next }
        skip && /^$/ { skip = 0; next }
        /^\tmodule: #InstructionModule.module$/ { printf "%s", body; next }
        { print }
      ' "$1" > "$2"
    }
  '';
  # Verification-only source inverse; never a constructor or answer provider.
  instructionGroupInverse = ''
    ${instructionModuleInverse}
    restore_runtime() {
      awk -v owner=${bootstrapRoot + "/instruction-binary-runtime.cue"} '
        BEGIN {
          while ((getline line < owner) > 0) {
            if (line ~ /^\tlet L = /) forward = 1
            if (line ~ /^\top: /) {
              forward = 0; body = "\t\tbinaryRuntime: {" substr(line, 2) "\n"; continue
            }
            if (forward) declarations = declarations line "\n"
            if (line == "\t]") { body = body "\t\t]}\n"; break }
            if (body != "") body = body "\t" line "\n"
          }
        }
        /^#InstructionBinaryRuntimeShape:/ { shape = 1; next }
        shape && /^\/\/ Executable recursion/ { shape = 0 }
        shape { next }
        /^#InstructionLowering: / { print; printf "%s", declarations; next }
        /^\tcases: \{/ { cases = 1 }
        cases && /^\t\tbinaryRuntime:/ { printf "%s", body; next }
        cases && /^\t\t[^:]+:[[:space:]]*_$/ { sub(/:[[:space:]]*_$/, ": _") }
        { print }
      ' "$1" > "$2"
    }
    restore_group() {
      awk -v owner=${bootstrapRoot + "/instruction-operand-cases.cue"} '
        BEGIN {
          while ((getline line < owner) > 0) {
            if (line ~ /^\tlet L = /) left = line
            if (line == "\tcases: {") { cases = 1; continue }
            if (line == "\t}") cases = 0
            if (cases) {
              if (line ~ /^\t\t[a-zA-Z]+:/) { key = line; sub(/:.*/, "", key); sub(/^\t\t/, "", key) }
              body[key] = body[key] line "\n"
            }
          }
        }
        /^#InstructionOperandCases: close\(\{/ { shape = 1; next }
        shape && /^\/\/ Executable recursion/ { shape = 0 }
        shape { next }
        /^\tlet L = #InstructionOperandCases.leftOperand$/ { print left; next }
        /^\t\t#InstructionOperandCases.cases$/ { next }
        /^\t\t(sum|less|lessEqual|greater|greaterEqual|notEqual|remainder|unify):[[:space:]]*_$/ {
          key = $0; sub(/:.*/, "", key); sub(/^\t\t/, "", key); printf "%s", body[key]; next
        }
        { print }
      ' "$1" > "$2"
    }
  '';
}
