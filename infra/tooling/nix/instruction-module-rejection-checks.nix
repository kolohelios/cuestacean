# Module provider completeness, phase-specific rejection, and recovery.
{
  bootstrapRoot,
  candidate,
  unaryTables,
}:
let
  fullInstruction = if candidate then "full_instruction" else "cue";
in
''
  # Missing upstream members cannot hide behind an already selected Module.
  for slot in Text:header Text:footer First:op Step:op; do
    case "$slot" in Text:*) data=text ;; First:*) data=first ;; Step:*) data=step ;; esac
    query --arg field "''${slot#*:}" 'del(.[$field])' "canonical/$data-forward-first.json" > missing-member.json
    place "#InstructionModule''${slot%%:*}" missing-member.json missing-member.cue
    savedText=$text; savedFirst=$first; savedStep=$step
    case "$data" in text) text=missing-member.cue ;; first) first=missing-member.cue ;; step) step=missing-member.cue ;; esac
    rm -f full-export-started
    if policy forward > failed.json 2> failed.err; then exit 1; fi
    test ! -s failed.json && test -s failed.err && test ! -e full-export-started
    text=$savedText; first=$savedFirst; step=$savedStep
  done
  # Selected Module CANNOT hide absent or incomplete helpers at the quad gate.
  query -c 'paths(scalars)' canonical/expected-module.json > slots
  test "$(wc -l < slots)" -eq 13
  while read -r slot; do
    for mutation in 'delpaths([$slot])' 'setpath($slot;42)'; do
      query --argjson slot "$slot" "$mutation" canonical/expected-module.json > malformed.json
      place '#InstructionModule' malformed.json malformed.cue
      module=malformed.cue; rm -f full-export-started
      if policy forward > failed.json 2> failed.err; then exit 1; fi
      test ! -s failed.json && test -s failed.err && test ! -e full-export-started
    done
  done < slots
  query -c 'paths(objects)' canonical/expected-module.json > objects
  printf '%s\n' '[]' >> objects
  while read -r path; do
    query --argjson path "$path" 'setpath($path+["extra"];true)' canonical/expected-module.json > malformed.json
    place '#InstructionModule' malformed.json malformed.cue
    module=malformed.cue
    if policy forward > failed.json 2> failed.err; then exit 1; fi
    test ! -s failed.json && test -s failed.err
  done < objects
  query -c 'paths(arrays)' canonical/expected-module.json > arrays
  test "$(wc -l < arrays)" -eq 2
  while read -r path; do
    for mutation in '.[0:-1]' '.+[.[0]]'; do
      query --argjson path "$path" "getpath(\$path)|$mutation" canonical/expected-module.json > array.json
      query --argjson path "$path" --slurpfile value array.json 'setpath($path;$value[0])' canonical/expected-module.json > malformed.json
      place '#InstructionModule' malformed.json malformed.cue
      module=malformed.cue
      if policy forward > failed.json 2> failed.err; then exit 1; fi
      test ! -s failed.json && test -s failed.err
    done
  done < arrays
  # Real full-schema backfill versus isolated failure, raw from the outset.
  query 'del(.module[0].op)' canonical/expected-module.json > missing-op.json
  place '#InstructionModule' missing-op.json missing-op.cue
  module=missing-op.cue
  if module_gate "$text" "$first" "$step" > failed.json 2> failed.err; then exit 1; fi
  ${fullInstruction} export "$schema" "$bridge" "$core" instruction-right-field.cue instruction-right-operand.cue instruction-operand-cases.cue instruction-binary-runtime.cue instruction-binary-tables.cue ${unaryTables}/instruction-unary-tables.json "$module" "$text" "$first" "$step" "$context" > backfilled.json
  query -e '.module[0].op=="text"' backfilled.json
  # A direct-Go hybrid still passes type shape: never call this coherence.
  module=canonical/placed-module.cue
  for provider in text first step; do
    savedText=$text; savedFirst=$first; savedStep=$step
    case "$provider" in text) text=header/placed-text.cue ;; first) first=first-priority/placed-first.cue ;; step) step=step-priority/placed-step.cue ;; esac
    module_gate "$text" "$first" "$step"
    text=$savedText; first=$savedFirst; step=$savedStep
  done
  # Raw open mode observes controls; returning to the closed call restores ALL.
  module=${bootstrapRoot + "/instruction-module.cue"}; text=${
    bootstrapRoot + "/instruction-module-text.cue"
  }
  first=${bootstrapRoot + "/instruction-module-first.cue"}; step=${
    bootstrapRoot + "/instruction-module-step.cue"
  }
  for state in first-next last-previous last-next first-previous; do
    case "$state" in first-next) initial=firstRule; advance=nextRule ;; last-previous) initial=lastRule; advance=previousRule ;; last-next) initial=lastRule; advance=nextRule ;; first-previous) initial=firstRule; advance=previousRule ;; esac
    printf '%s\n' 'package bootstrap' "#InstructionLowering & {module:[_,{op:\"$initial\"},{body:[_,_,_,_,{op:\"$advance\"}]},_]}" > context.cue
    context=context.cue
    policy reverse | json > "$state-policy.json"
    case "$state" in first-next) reference=canonical ;; last-previous) reference=reverse ;; last-next) reference=first-priority ;; first-previous) reference=step-priority ;; esac
    cmp "$state-policy.json" "$reference/native-policy.json"
    env -i HOME="$PWD/home" PATH=/nonexistent "$compiler" tiny.json "$state-policy.json" > "$state.rs"
    cmp "$state.rs" "$reference/expected.rs"
  done
  export_instruction | json > recovered-canonical.json
  cmp recovered-canonical.json published-policy.json
  # Inspection is NEVER a retry: no Module EXPORT gate and no full EXPORT.
  context=${bootstrapRoot + "/lowering.cue"}
  for missing in Text First Step; do
    providers=("$text" "$first" "$step")
    case "$missing" in Text) providers=("$first" "$step") ;; First) providers=("$text" "$step") ;; Step) providers=("$text" "$first") ;; esac
    ${fullInstruction} eval "$schema" "$bridge" "$core" instruction-right-field.cue instruction-right-operand.cue instruction-operand-cases.cue instruction-binary-runtime.cue instruction-binary-tables.cue ${unaryTables}/instruction-unary-tables.json "$module" "''${providers[@]}" "$context" > /dev/null
    if ${fullInstruction} export "$schema" "$bridge" "$core" instruction-right-field.cue instruction-right-operand.cue instruction-operand-cases.cue instruction-binary-runtime.cue instruction-binary-tables.cue ${unaryTables}/instruction-unary-tables.json "$module" "''${providers[@]}" "$context" > failed.json 2> failed.err; then exit 1; fi
    test ! -s failed.json && test -s failed.err
  done
  # Shape accepts strings, full schema rejects unknown opcodes.
  query '.module[1].op="unknownModuleOpcode"' canonical/expected-module.json > malformed.json
  place '#InstructionModule' malformed.json malformed.cue
  module=malformed.cue
  module_gate "$text" "$first" "$step"
  if policy forward > failed.json 2> failed.err; then exit 1; fi
  test ! -s failed.json && test -s failed.err
  # VERIFIER ONLY: oversize text is Go-accepted, not native publication.
  query '.module[0].value=("x"*65537)' canonical/expected-module.json > oversize.json
  place '#InstructionModule' oversize.json oversize.cue
  module=oversize.cue
  policy forward > oversize-policy.json
  status=0
  env -i HOME="$PWD/home" PATH=/nonexistent "$driver" oversize-policy.json > oversized.rs 2> oversized.err || status=$?
  test "$status" -eq 2 && test ! -s oversized.rs && test -s oversized.err
  grep -F 'module text exceeds 64 KiB' oversized.err
  # Go/typed-valid cursor actions still fail in actual assembly.
  query '.module[1].op="nextRule"' canonical/expected-module.json > protocol.json
  place '#InstructionModule' protocol.json protocol.cue
  module=protocol.cue
  policy forward > protocol-policy.json
  status=0
  env -i HOME="$PWD/home" PATH=/nonexistent "$compiler" tiny.json protocol-policy.json > protocol.rs 2> protocol.err || status=$?
  test "$status" -eq 2 && test ! -s protocol.rs
  grep -F 'no current rule' protocol.err
  export_instruction > recovered-policy.json
  env -i HOME="$PWD/home" PATH=/nonexistent "$driver" recovered-policy.json > recovered-driver.rs
  env -i HOME="$PWD/home" PATH=/nonexistent "$compiler" tiny.json recovered-policy.json > recovered.rs
  cmp recovered.rs canonical/expected.rs
''
