# Verifier-only context, provider gate and typed rejection checks.
{ fullInstruction }:
''
  # The reused R occurrences remain independently right; only sum refines.
  query -e '.cases.sum.args[1].value.value.field == "left" and
    .cases.binaryRuntime.parts[4].value.value.field == "right" and
    ([.cases.less,.cases.lessEqual,.cases.greater,.cases.greaterEqual,
      .cases.notEqual,.cases.remainder,.cases.unify.parts[1]] |
     all(.args[1].value.value.field == "right"))' lowering-left-twice.json > /dev/null
  for state in last-next first-previous; do
    case "$state" in last-next) initial=lastRule; advance=nextRule ;; first-previous) initial=firstRule; advance=previousRule ;; esac
    printf '%s\n' 'package bootstrap' \
      "#InstructionLowering & {module: [_, {op: \"$initial\"}, {body: [_, _, _, _, {op: \"$advance\"}]}, _]}" > context.cue
    policy placed.cue context.cue | json > "$state.json"
    raw instruction-binary-tables.cue context.cue | json > "$state-raw.json"
    cmp "$state.json" "$state-raw.json"
  done
  # Every scalar slot must be independently complete BEFORE policy schema.
  query -c 'paths(scalars)' tables.json > slots
  test "$(wc -l < slots)" -eq 35
  no_helper() {
    if cue export "$schema" "$bridge" "$1" -e '#InstructionBinaryTables' > failed.json 2> failed.err; then exit 1; fi
    test ! -s failed.json && test -s failed.err
  }
  no_policy() {
    if policy "$1" "$selector" > failed.json 2> failed.err; then exit 1; fi
    test ! -s failed.json && test -s failed.err
  }
  printf '%s\n' 'package bootstrap' '#InstructionBinaryTables: {}' > missing.cue
  no_helper missing.cue
  cue eval "$schema" "$bridge" missing.cue -e '#InstructionBinaryTables' > /dev/null
  while read -r slot; do
    query --argjson slot "$slot" 'delpaths([$slot])' tables.json > missing.json
    place missing.json missing.cue
    cue eval "$schema" "$bridge" missing.cue -e '#InstructionBinaryTables' > /dev/null
    no_helper missing.cue
    grep -F 'incomplete value' failed.err
    no_policy missing.cue
    query --argjson slot "$slot" 'setpath($slot;42)' tables.json > invalid.json
    place invalid.json invalid.cue
    no_helper invalid.cue
    no_policy invalid.cue
  done < slots
  for extra in '.extra=true' '.aliases.extra="x"' '.select.extra="x"' \
    '.select.cases.extra={op:"text",value:"x"}' '.select.cases.index.extra="x"'; do
    query "$extra" tables.json > invalid.json
    place invalid.json invalid.cue
    no_helper invalid.cue
    no_policy invalid.cue
  done
  query 'del(.select.op)' tables.json > missing.json
  place missing.json missing.cue
  no_helper missing.cue
  # Deliberate counterfactual: bypassing Binary isolation supplies the missing op.
  # Right completeness remains independent; do not bypass its gate.
  core_gate
  right_gate
  module_gate "$text" "$first" "$step"
  ${fullInstruction} export "$module" "$schema" "$bridge" "$core" "$right" "$operand" "$group" "$runtime" "$unary" "$text" "$first" "$step" missing.cue "$selector" > bypass.json
  query -e '.cases.binaryRuntime.parts[0].op=="select"' bypass.json > /dev/null
  no_policy missing.cue
  printf '%s\n' '{"formatVersion":1,"rules":{"a":{"result":{"op":"index","left":{"op":"field","field":"left"},"right":{"op":"field","field":"right"}}},"b":{"result":{"op":"difference","left":{"op":"field","field":"left"},"right":{"op":"field","field":"right"}}}}}' > tiny.json
  for invalid in opcode child empty-field alias selector-limit; do
    case "$invalid" in
      opcode) mutation='.select.op="unknownBinaryOp"' ;;
      child) mutation='.select.cases.index.op="get"' ;;
      empty-field) mutation='.select.field=""' ;;
      alias) mutation='.aliases.index="noSuchCase"' ;;
      selector-limit) mutation='.select.field=("x"*129)' ;;
    esac
    query "$mutation" tables.json > invalid.json
    place invalid.json invalid.cue
    gate invalid.cue
    case "$invalid" in
      opcode|child|empty-field) no_policy invalid.cue ;;
      alias|selector-limit)
        policy invalid.cue "$selector" > invalid-policy.json
        status=0
        env -i HOME="$PWD/home" PATH=/nonexistent "$codegen" tiny.json invalid-policy.json > invalid.rs 2> invalid.err || status=$?
        test "$status" -eq 2 && test ! -s invalid.rs && test -s invalid.err
        case "$invalid" in
          alias) grep -F 'alias must not collide and must target a canonical case' invalid.err ;;
          selector-limit) grep -F 'selector must contain 1..=128 bytes' invalid.err ;;
        esac ;;
    esac
  done
''
