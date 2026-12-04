#!/usr/bin/env bash
# #324: source-only consumer proof; no executor compilation or runtime claim.
set -euo pipefail
[[ $# = 9 ]] || {
  echo 'expected CUE JQ SPEC PRATT BASE SOURCE FILE_PROGRAM VET_PROGRAM OUT' >&2
  exit 1
}
CUE=$1 JQ=$2 SPEC=$3 PRATT=$4 BASE=$5 SOURCE=$6 FILE_PROGRAM=$7 VET_PROGRAM=$8 OUT=$9
for tool in "$CUE" "$JQ" "$SPEC" "$PRATT"; do
  [[ $tool = /* && -f $tool && -r $tool && -x $tool ]]
done
for path in "$BASE" "$SOURCE" "$FILE_PROGRAM" "$VET_PROGRAM" "$OUT"; do
  [[ $path = /* ]]
done
for path in "$BASE" "$FILE_PROGRAM" "$VET_PROGRAM" \
  "$SOURCE/native-policy-package.cue" "$SOURCE/compose-policy.jq" \
  "$SOURCE/schema.cue" "$SOURCE/pratt-profile-oracle.cue" \
  "$SOURCE/file-pratt-lowering.cue" "$SOURCE/vet-pratt-lowering.cue"; do
  [[ -f $path && -r $path ]]
done
# Refuse reuse: stale receipts must never stand in for this invocation.
mkdir -p "$OUT"
[[ -z $(find "$OUT" -mindepth 1 -maxdepth 1 -print -quit) ]]
mkdir -p "$OUT/home" "$OUT/receipts"
cd "$OUT"
HOME_DIR=$PWD/home
run() { env -i HOME="$HOME_DIR" PATH=/nonexistent "$@"; }
jq() { run "$JQ" "$@"; }
native() { run "$SPEC" "$SOURCE/native-policy-package.cue" "$1"; }
compose() { jq --indent 4 -s -S -f "$SOURCE/compose-policy.jq" "$1" "$2"; }
generate() { run "$PRATT" "$1" "$2"; }
# No shell wrappers or expected JSON/Rust can replace the supplied native tools.
printf '%s\n' "$CUE" "$JQ" "$SPEC" "$PRATT" "$BASE" "$SOURCE" \
  "$FILE_PROGRAM" "$VET_PROGRAM" > receipts/inputs
run "$CUE" version > receipts/cue-version
grep -Ex 'CUE language version v0\.16\.1' receipts/cue-version
cp "$BASE" base-before.json
profiles=(file vet)
programs=("$FILE_PROGRAM" "$VET_PROGRAM")
keys=(fileBoundary hasListEllipsis)
old_calls=('_frame.file_boundary()?' '_frame.has_list_ellipsis()?')
new_calls=('_frame.file_boundary_mutated()?' '_frame.has_list_ellipsis_mutated()?')
# Independent expected module DATA, not captured from either exporter.
printf '%s\n' '{"cases":{"fileBoundary":{"op":"text","value":"_frame.file_boundary()?"},"hasFileField":{"op":"text","value":"_frame.has_file_field()?"}}}' > file-expected.json
printf '%s\n' '{"cases":{"hasListEllipsis":{"op":"text","value":"_frame.has_list_ellipsis()?"}}}' > vet-expected.json
for i in 0 1; do
  profile=${profiles[i]}
  owner=$SOURCE/$profile-pratt-lowering.cue
  jq --indent 4 -S . "$profile-expected.json" > "$profile-expected-sorted.json"
  for pass in first second; do
    native "$owner" > "$profile-$pass-module.json"
    jq --indent 4 -S . "$profile-$pass-module.json" > "$profile-$pass-module-sorted.json"
    cmp "$profile-expected-sorted.json" "$profile-$pass-module-sorted.json"
    compose "$BASE" "$profile-$pass-module.json" > "$profile-$pass.json"
    generate "${programs[i]}" "$profile-$pass.json" > "$profile-$pass.rs"
  done
  cmp "$profile-first-module.json" "$profile-second-module.json"
  cmp "$profile-first.json" "$profile-second.json"
  cmp "$profile-first.rs" "$profile-second.rs"
  # Also pin independence from assembly order, and preserve all canonical leaves.
  compose "$profile-first-module.json" "$BASE" > "$profile-reverse.json"
  cmp "$profile-first.json" "$profile-reverse.json"
  jq -e --slurpfile base "$BASE" --slurpfile fragment "$profile-first-module.json" '
    . == ($base[0] * $fragment[0]) and
    (.cases | keys) == (($base[0].cases + $fragment[0].cases) | keys)
  ' "$profile-first.json" > /dev/null
  # A baseline must actually reach the selected owner case in the real PROGRAM.
  grep -F -- "${old_calls[i]}" "$profile-first.rs" > /dev/null
  if grep -F -- "${new_calls[i]}" "$profile-first.rs"; then exit 1; fi
done
# Profiles may coexist only because their added leaves are disjoint.
compose file-first.json vet-first-module.json > union-forward.json
compose vet-first.json file-first-module.json > union-reverse.json
cmp union-forward.json union-reverse.json

oracle() {
  local owner=$1 expected=$2 label=$3
  run "$CUE" export "$SOURCE/schema.cue" "$SOURCE/pratt-profile-oracle.cue" \
    "$owner" "$BASE" > "$label-go.json"
  run "$CUE" export "$BASE" "$owner" "$SOURCE/pratt-profile-oracle.cue" \
    "$SOURCE/schema.cue" > "$label-go-reverse.json"
  jq --indent 4 -S . "$label-go.json" > "$label-go-sorted.json"
  jq --indent 4 -S . "$label-go-reverse.json" > "$label-go-reverse-sorted.json"
  cmp "$expected" "$label-go-sorted.json"
  cmp "$expected" "$label-go-reverse-sorted.json"
}
# Semantic negatives need the actual jq collision category, no partial output,
# and its exact exit code; setup/usage failures must not count as witnesses.
collision() {
  local label=$1 left=$2 right=$3 status=0
  compose "$left" "$right" > "$label.out" 2> "$label.err" || status=$?
  [[ $status = 5 && ! -s $label.out && -s $label.err ]]
  grep -F 'overlapping module leaf' "$label.err" > /dev/null
  printf '%s\t%s\toverlapping module leaf\n' "$label" "$status" >> receipts/collisions
}
for i in 0 1; do
  profile=${profiles[i]}
  sibling=${profiles[1 - i]}
  owner=$SOURCE/$profile-pratt-lowering.cue
  oracle "$owner" "$profile-first.json" "$profile-baseline"
  # Mutate exactly one literal in a fresh copy of the actual raw owner. Neither
  # canonical DATA nor the sibling owner is rewritten or used as an answer seed.
  text=$(< "$owner")
  old=${old_calls[i]} new=${new_calls[i]}
  [[ $text = *"$old"* && ${text#*"$old"} != *"$old"* ]]
  printf '%s\n' "${text/"$old"/"$new"}" > "$profile-mutated.cue"
  jq --indent 4 -S --arg key "${keys[i]}" --arg value "$new" \
    '.cases[$key].value = $value' "$profile-expected.json" > "$profile-mutated-expected.json"
  for pass in first second; do
    native "$PWD/$profile-mutated.cue" > "$profile-mutated-$pass-module.json"
    jq --indent 4 -S . "$profile-mutated-$pass-module.json" > "$profile-mutated-$pass-module-sorted.json"
    cmp "$profile-mutated-expected.json" "$profile-mutated-$pass-module-sorted.json"
    compose "$BASE" "$profile-mutated-$pass-module.json" > "$profile-mutated-$pass.json"
    generate "${programs[i]}" "$profile-mutated-$pass.json" > "$profile-mutated-$pass.rs"
  done
  cmp "$profile-mutated-first-module.json" "$profile-mutated-second-module.json"
  cmp "$profile-mutated-first.json" "$profile-mutated-second.json"
  cmp "$profile-mutated-first.rs" "$profile-mutated-second.rs"
  if cmp -s "$profile-first.json" "$profile-mutated-first.json" ||
    cmp -s "$profile-first.rs" "$profile-mutated-first.rs"; then
    echo "$profile mutation did not reach policy and emitted Rust" >&2
    exit 1
  fi
  # Predict the ENTIRE changed source by a literal call-span substitution.
  # Preserve trailing newlines; checking only a marker would miss other changes.
  text=
  IFS= read -r -d '' text < "$profile-first.rs" || [[ -n $text ]]
  printf '%s' "${text//"$old"/"$new"}" > "$profile-predicted.rs"
  cmp "$profile-predicted.rs" "$profile-mutated-first.rs"
  grep -F -- "$new" "$profile-mutated-first.rs" > /dev/null
  if grep -F -- "$old" "$profile-mutated-first.rs"; then exit 1; fi
  oracle "$PWD/$profile-mutated.cue" "$profile-mutated-first.json" "$profile-mutation"
  # Reconstruct the untouched sibling AFTER each mutation; re-read the base too.
  native "$SOURCE/$sibling-pratt-lowering.cue" > "$profile-sibling-module.json"
  cmp "$sibling-first-module.json" "$profile-sibling-module.json"
  compose "$BASE" "$profile-sibling-module.json" > "$profile-sibling.json"
  cmp "$sibling-first.json" "$profile-sibling.json"
  generate "${programs[1 - i]}" "$profile-sibling.json" > "$profile-sibling.rs"
  cmp "$sibling-first.rs" "$profile-sibling.rs"
  cmp base-before.json "$BASE"
  # Equal leaves are collisions too, in both orders; differing values must not
  # turn this into an overwrite/last-writer-wins composition interface either.
  collision "$profile-equal" "$profile-first-module.json" "$profile-first-module.json"
  collision "$profile-conflict" "$profile-first-module.json" "$profile-mutated-first-module.json"
  collision "$profile-conflict-reverse" "$profile-mutated-first-module.json" "$profile-first-module.json"
  collision "$profile-assembled-equal" "$profile-first.json" "$profile-first-module.json"
  printf '%s\tpolicy bytes changed; exact Rust call-span substitution; schema both orders; sibling unchanged\n' \
    "$profile" >> receipts/mutations
done
# A collision with a canonical case must fail too (not just overlay duplicates).
printf '%s\n' 'package bootstrap' '{cases: {add: {op: "text", value: "canonical collision"}}}' > canonical-collision.cue
native "$PWD/canonical-collision.cue" > canonical-collision.json
collision canonical-forward "$BASE" canonical-collision.json
collision canonical-reverse canonical-collision.json "$BASE"
printf '%s\n' 'PASS: native per-owner mutations, exact emitted Rust, schema/order, independence, collision negatives' > receipts/result
