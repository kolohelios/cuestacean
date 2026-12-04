#!/usr/bin/env bats

setup() {
  bats_require_minimum_version 1.5.0
  work="$BATS_TEST_TMPDIR/work with spaces"
  export HOME="$work/home" TMPDIR="$work/provider scratch"
  mkdir -p -- "$HOME" "$TMPDIR"
  cd -- "$work" || return
  selected="$work/selected data.json"
  raw="$work/raw owner.cue"
  fail_cue_eval=no
  printf '%s\n' '{"v":0}' > "$selected"
  printf '%s\n' 'package bootstrap' '#SliceLowerInput: {v: *0 | 1}' > "$raw"
  # shellcheck source=slice-lower-provider.sh
  source "${SLICE_LOWER_PROVIDER:?}"
}

cue() {
  if [[ $1 == eval && $fail_cue_eval == yes ]]; then
    printf '%s\n' 0
    printf '%s\n' 'stub eval failure' >&2
    return 42
  fi
  env -i HOME="$HOME" TMPDIR="$TMPDIR" PATH=/nonexistent CUE_REGISTRY=none "${CUE_BIN:?}" "$@"
}
jq() { env -i PATH=/nonexistent "${JQ_BIN:?}" "$@"; }

# Bats run uses a subshell. Record the caller-visible publication slot even
# on failure, and seed it first so a stale path cannot pass as "unpublished".
invoke_provider() {
  local result=0
  slice_provider="$work/previous provider.cue"
  slice_lower_provider "$@" || result=$?
  printf '%s' "$slice_provider" > "$work/publication"
  return "$result"
}

assert_unpublished() {
  [[ -f $work/publication && ! -s $work/publication ]]
}

@test "selected DATA is imported and published at the scratch path" {
  run --separate-stderr -0 invoke_provider slice-control "$selected" "$work/missing raw.cue"
  [[ -z $output && -z $stderr ]]
  local provider="$TMPDIR/slice-lower.1/provider.cue"
  [[ $(< "$work/publication") == "$provider" ]]
  [[ -s $provider ]]
  run --separate-stderr -0 cue eval "$provider" -e '#SliceLowerInput' --concrete
  [[ $output == 'v: 0' && -z $stderr ]]
}

@test "raw route publishes the original owner, not its evaluated candidate" {
  run --separate-stderr -0 invoke_provider tests/valid/slice-control-lower-one "$work/missing data.json" "$raw"
  [[ -z $output && -z $stderr ]]
  [[ $(< "$work/publication") == "$raw" ]]
  [[ $(jq -c . "$TMPDIR/slice-lower.1/candidate.json") == '{"v":0}' ]]
  [[ ! -e $TMPDIR/slice-lower.1/provider.cue ]]
}

@test "unrelated fixture is a silent no-op and clears a previous publication" {
  run --separate-stderr -0 invoke_provider unrelated "$work/missing data.json" "$work/missing raw.cue"
  [[ -z $output && -z $stderr ]]
  assert_unpublished
  [[ ! -e $TMPDIR/slice-lower.1 ]]
}

@test "missing argument is rejected before creating scratch output" {
  run --separate-stderr -1 invoke_provider slice-control "$selected"
  [[ -z $output && $stderr == 'slice lower provider: expected fixture, native JSON, raw owner' ]]
  assert_unpublished
  [[ ! -e $TMPDIR/slice-lower.1 ]]
}

@test "missing selected DATA cannot publish a provider" {
  run --separate-stderr -1 invoke_provider slice-control "$work/missing data.json" "$raw"
  [[ -z $output && $stderr == *'slice lower provider: expected exactly {v: integer 0 or 1}' ]]
  assert_unpublished
  [[ ! -e $TMPDIR/slice-lower.1/provider.cue ]]
}

@test "invalid selected DATA with an extra field cannot publish a provider" {
  printf '%s\n' '{"v":0,"extra":1}' > "$selected"
  run --separate-stderr -1 invoke_provider slice-control "$selected" "$raw"
  [[ -z $output && $stderr == 'slice lower provider: expected exactly {v: integer 0 or 1}' ]]
  assert_unpublished
  [[ ! -e $TMPDIR/slice-lower.1/provider.cue ]]
}

@test "failed raw export leaves at most an empty candidate and never publishes" {
  run --separate-stderr -1 invoke_provider tests/valid/slice-control-tail "$selected" "$work/missing raw.cue"
  [[ -z $output && $stderr == *'slice lower provider: raw isolation export failed' ]]
  assert_unpublished
  [[ ! -s $TMPDIR/slice-lower.1/candidate.json ]]
  [[ ! -e $TMPDIR/slice-lower.1/provider.cue ]]
}

@test "successful raw export of a float is not a publishable CUE int" {
  printf '%s\n' 'package bootstrap' '#SliceLowerInput: {v: 1e0}' > "$raw"
  run --separate-stderr -1 invoke_provider tests/valid/slice-control-tail "$selected" "$raw"
  [[ -z $output && $stderr == 'slice lower provider: expected a concrete CUE int' ]]
  assert_unpublished
  [[ $(jq -c . "$TMPDIR/slice-lower.1/candidate.json") == '{"v":1}' ]]
  [[ ! -e $TMPDIR/slice-lower.1/provider.cue ]]
}

@test "failed CUE eval cannot publish even with plausible stdout and an imported file" {
  fail_cue_eval=yes
  run --separate-stderr -1 invoke_provider slice-control "$selected" "$raw"
  [[ -z $output && $stderr == $'stub eval failure\nslice lower provider: expected a concrete CUE int' ]]
  assert_unpublished
  [[ -s $TMPDIR/slice-lower.1/provider.cue ]]
}
