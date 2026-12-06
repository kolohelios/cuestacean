# Verifier-only refinement, completeness, and compiler protocol checks.
{
  artifact,
  candidate ? false,
}:
let
  fullInstruction = if candidate then "full_instruction" else "cue";
in
''
  # Original raw refinement remains live and unequal selected DATA conflicts.
  ${fullInstruction} export "$sources/schema.cue" "$sources/lowering-fragments.cue" \
    canonical/raw/instruction-{unary-tables,core-cases,right-field,right-operand,operand-cases,binary-runtime,module-text,module-first,module-step,module}.cue \
    canonical/instruction-binary-tables.cue "$sources/tests/valid/lowering-left-twice.cue" | query -S . > twice.json
  query '.cases.sum.args[1].value.value.field="left"' canonical/expected-policy.json > twice-expected.json
  cmp twice.json twice-expected.json
  printf '%s\n' 'package bootstrap' 'cases:{sum:{args:[_,{value:{value:{field:"left"}}}]}}' > late-context.cue
  if cue export ${artifact}/lowering.json late-context.cue > late.json 2> late.err; then exit 1; fi
  test ! -s late.json && test -s late.err
  complete() {
    query -e --slurpfile expected canonical/expected-policy.json '
      keys==($expected[0]|keys) and .formatVersion==1 and
      (.cases|keys)==($expected[0].cases|keys) and
      (.aliases|keys)==($expected[0].aliases|keys) and has("module")' "$1" > /dev/null
  }
  complete canonical/native-policy.json
  test "$(query '[..]|length' canonical/native-policy.json)" -eq 512
  # Required slots come ONLY from the independently authored inventory.
  query -nr --slurpfile p canonical/expected-policy.json '
    ($p[0].cases|keys[]|"cases "+.),($p[0].aliases|keys[]|"aliases "+.)' > required-slots
  test "$(wc -l < required-slots)" -eq 47
  while read -r namespace key; do
    query --arg n "$namespace" --arg k "$key" 'del(.[$n][$k])' canonical/native-policy.json > missing-slot.json
    if complete missing-slot.json; then exit 1; fi
  done < required-slots
  for root in module formatVersion; do
    query --arg k "$root" 'del(.[$k])' canonical/native-policy.json > "missing-$root.json"
    if complete "missing-$root.json"; then exit 1; fi
  done
  schema_policy() {
    cue import -f -p bootstrap -o candidate.cue "$1" || return
    printf '%s\n' 'package bootstrap' '#LoweringPolicy' > candidate-root.cue
    cue export "$sources/schema.cue" candidate.cue candidate-root.cue
  }
  typed_failure() {
    local status=0
    env -i HOME="$PWD/home" PATH=/nonexistent "$compiler" tiny.json "$1" > typed.out 2> typed.err || status=$?
    test "$status" -eq 2 && test ! -s typed.out && grep -F "$2" typed.err
    env -i HOME="$PWD/home" PATH=/nonexistent "$compiler" tiny.json canonical/native-policy.json > typed-recovery.rs
    cmp typed-recovery.rs canonical/expected.rs
  }
  # Go singleton backfill is explicitly NOT a complete native DATA version.
  schema_policy missing-formatVersion.json | query -S . > version-backfilled.json
  cmp version-backfilled.json canonical/expected-policy.json
  typed_failure missing-formatVersion.json 'missing field `formatVersion`'
  # VERIFIER ONLY: do not feed an oversize text control into publication.
  query '.module[0].value=("x"*65537)' canonical/expected-policy.json > oversize-module.json
  schema_policy oversize-module.json > oversize-schema.json
  status=0
  env -i HOME="$PWD/home" PATH=/nonexistent "$driver" oversize-module.json > oversized.rs 2> oversized.err || status=$?
  test "$status" -eq 2 && test ! -s oversized.rs
  grep -F 'module text exceeds 64 KiB' oversized.err
  # Go/typed-valid cursor actions fail ONLY during real module assembly.
  query '.module[1].op="nextRule"' canonical/expected-policy.json > cursor-protocol.json
  schema_policy cursor-protocol.json > cursor-schema.json
  env -i HOME="$PWD/home" PATH=/nonexistent "$driver" cursor-protocol.json > cursor-driver.rs
  test -s cursor-driver.rs
  status=0
  env -i HOME="$PWD/home" PATH=/nonexistent "$compiler" tiny.json cursor-protocol.json > cursor.rs 2> cursor.err || status=$?
  test "$status" -eq 2 && test ! -s cursor.rs
  grep -F 'no current rule' cursor.err
  env -i HOME="$PWD/home" PATH=/nonexistent "$driver" canonical/expected-policy.json > valid-driver.rs
  env -i HOME="$PWD/home" PATH=/nonexistent "$compiler" tiny.json canonical/expected-policy.json > module-recovery.rs
  cmp module-recovery.rs canonical/expected.rs
  cp oversize-module.json oversize-schema.json oversized.err cursor-protocol.json cursor-schema.json cursor-driver.rs cursor.err valid-driver.rs module-recovery.rs "$out/"
''
