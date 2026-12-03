# Verifier-only provider rejection, typed diagnostics, and recovery checks.
{ sources }:
''
  for variant in unknown-op wrong-type selector group-wiring shell-version; do
    mkdir -p "negative-$variant/home"
    cp -r canonical/raw "negative-$variant/raw"
    cp tiny.json canonical/expected-policy.json "negative-$variant/"
    (
      cd "negative-$variant"
      case "$variant" in
        unknown-op) substituteInPlace raw/instruction-core-cases.cue --replace-fail 'int: {op: "ok"' 'int: {op: "bogus"' ;;
        wrong-type) substituteInPlace raw/instruction-core-cases.cue --replace-fail 'value: "runtime::Value::Int"' 'value: false' ;;
        selector)
          long=$(printf '%0129d' 0)
          substituteInPlace raw/instruction-right-field.cue --replace-fail '"right"' "\"$long\"" ;;
        group-wiring) substituteInPlace raw/instruction-policy-group.cue --replace-fail '.cases' '.leftOperand' ;;
        shell-version) substituteInPlace raw/instruction-policy-shell.cue --replace-fail 'formatVersion: 1' 'formatVersion: 2' ;;
      esac
      rebuild
      # Mutate ONLY the independently authored tree, never observed output.
      case "$variant" in
        unknown-op) query '.cases.int.op="bogus"' expected-policy.json > expected-bad.json ;;
        wrong-type) query '.cases.int.value.value=false' expected-policy.json > expected-bad.json ;;
        selector)
          query --arg field "$long" '
            .cases.binaryRuntime.parts[4].value.value.field=$field |
            .cases.unify.parts[1].args[1].value.value.field=$field |
            reduce ["sum","less","lessEqual","greater","greaterEqual","notEqual","remainder"][] as $name
              (.;.cases[$name].args[1].value.value.field=$field)' expected-policy.json > expected-bad.json ;;
        group-wiring)
          query -S 'del(.cases.sum,.cases.less,.cases.lessEqual,.cases.greater,.cases.greaterEqual,
            .cases.notEqual,.cases.remainder,.cases.unify) |
            .cases.op="try" | .cases.value={op:"group",value:{op:"lower",field:"left"}}' expected-policy.json > expected-bad.json ;;
        shell-version) query '.formatVersion=2' expected-policy.json > expected-bad.json ;;
      esac
      cmp expected-bad.json native-policy.json
      # Native literal DATA construction succeeds; validation is a NEW phase.
      status=0
      if test "$variant" = selector; then
        schema_policy native-policy.json > schema.json
        diagnostic='selector must contain 1..=128 bytes'
      else
        schema_policy native-policy.json > schema.json 2> schema.err || status=$?
        test "$status" -eq 1 && test ! -s schema.json && test -s schema.err
        case "$variant" in
          unknown-op) diagnostic='unknown variant `bogus`' ;;
          wrong-type) diagnostic='invalid type: boolean' ;;
          group-wiring) diagnostic='invalid type: string' ;;
          shell-version) diagnostic='formatVersion 1 required' ;;
        esac
      fi
      status=0
      env -i HOME="$PWD/home" PATH=/nonexistent "$compiler" tiny.json native-policy.json > typed.out 2> typed.err || status=$?
      test "$status" -eq 2 && test ! -s typed.out && grep -F "$diagnostic" typed.err
      printf 'native=0 schema=%s typed=%s\n' "$(if test "$variant" = selector; then echo 0; else echo 1; fi)" "$status" > phase-receipt
    )
    env -i HOME="$PWD/home" PATH=/nonexistent "$compiler" tiny.json canonical/native-policy.json > negative-recovery.rs
    cmp negative-recovery.rs canonical/expected.rs
  done
  # An actual whole-provider omission fails native lookup, not schema backfill.
  cp ${sources}/native-policy-package.cue missing-provider.cue
  status=0
  env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" \
    ${sources}/instruction-policy-group.cue missing-provider.cue > missing-provider.json 2> missing-provider.err || status=$?
  test "$status" -eq 2 && test ! -s missing-provider.json
  grep -F '#InstructionOperandCases' missing-provider.err
  for missing in BinaryTables BinaryRuntime; do
    cp ${sources}/native-policy-package.cue missing-shell.cue
    chmod u+w missing-shell.cue
    if test "$missing" = BinaryTables; then
      printf '\n#InstructionBinaryRuntime: ' >> missing-shell.cue
      cat canonical/runtime-forward-first.json >> missing-shell.cue
    else
      printf '\n#InstructionBinaryTables: ' >> missing-shell.cue
      cat canonical/binary-forward-first.json >> missing-shell.cue
    fi
    status=0
    env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" \
      ${sources}/instruction-policy-shell.cue missing-shell.cue > missing-shell.json 2> missing-shell.err || status=$?
    test "$status" -eq 2 && test ! -s missing-shell.json
    grep -F "#Instruction$missing" missing-shell.err
  done
''
