#!/usr/bin/env bash
# Exercise the existing rendered staging helper, with a recording oracle double.
set -euo pipefail

fragment=$1
source_bridge=$2
receipt=$3
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir home
# shellcheck source=/dev/null
source "$fragment"
bridge="$PWD/original.cue"
staged="$PWD/instruction-verifier-meet.cue"
current=74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27
install -m 600 "$source_bridge" "$bridge"
printf 'trial\tstatus\toracle-entered\n' > "$receipt"

oracle_status=0
cue() {
  printf '%s\0' "$@" >> reached
  if ((oracle_status == 0)); then
    printf '{"from":"oracle"}\n'
  else
    # A plausible evaluation message is insufficient if the status is wrong.
    printf '%s\n' 'cases.text: incomplete value' >&2
  fi
  return "$oracle_status"
}

run() {
  local label=$1 wanted=$2 observed=0 called=no
  shift 2
  rm -f reached
  ("$@") > stdout 2> stderr || observed=$?
  if [[ -f reached ]]; then called=yes; fi
  if [[ "$observed" != "$wanted" ]]; then
    printf '%s: expected exit %s, got %s\n' "$label" "$wanted" "$observed" >&2
    return 1
  fi
  printf '%s\t%s\t%s\n' "$label" "$observed" "$called" >> "$receipt"
}

no_call() {
  test ! -e reached && test ! -s stdout
}

argv() {
  printf '%s\0' "$@" > expected-argv
  cmp expected-argv reached
}

stage_bytes() {
  printf '%s  %s\n' "$current" "$staged" | sha256sum --check --status
}

stage() {
  stage_instruction_bridge
  test "$staged_bridge" = "$staged"
}

run stage 0 stage
no_call
stage_bytes
# run isolates exits in a subshell; the actual helper sets this in its caller.
staged_bridge=$staged
run occupied-stage 125 stage_instruction_bridge
no_call
stage_bytes

a='schema with space.cue'
b='retained provider.cue'
run forward 0 full_instruction export "$a" "$bridge" "$b"
argv export "$a" "$staged" "$b"
printf '{"from":"oracle"}\n' | cmp - stdout
test ! -s stderr
run reverse 0 full_instruction export "$b" "$bridge" "$a"
argv export "$b" "$staged" "$a"
run eval 0 full_instruction eval --expression '#InstructionLowering' "$a" "$bridge" "$b"
argv eval --expression '#InstructionLowering' "$a" "$staged" "$b"

run unsupported-action 125 full_instruction vet "$bridge"
no_call
run missing-bridge 125 full_instruction export "$a" "$b"
no_call
run duplicate-bridge 125 full_instruction export "$bridge" "$a" "$bridge"
no_call
cp "$bridge" same-content.cue
run different-bridge-name 125 full_instruction export "$a" same-content.cue "$b"
no_call

oracle_status=1
run oracle-status-one 1 full_instruction export "$bridge" "$b"
argv export "$staged" "$b"
test ! -s stdout
grep -Fxq 'cases.text: incomplete value' stderr
for code in 2 124 125 127; do
  oracle_status=$code
  run "oracle-status-$code" 125 full_instruction export "$bridge" "$b"
  argv export "$staged" "$b"
  test ! -s stdout
  grep -Fxq "instruction verifier unexpected oracle status: $code" stderr
done

rm "$staged"
run missing-stage 125 full_instruction export "$bridge"
no_call
touch "$staged"
run empty-stage 125 full_instruction export "$bridge"
no_call
rm "$staged"
printf '\n// byte drift\n' >> "$bridge"
run changed-source 125 stage_instruction_bridge
no_call
test ! -e "$staged"
truncate -s 65537 "$bridge"
run oversized-source 125 stage_instruction_bridge
no_call
test ! -e "$staged"
rm "$bridge"
run missing-source 125 stage_instruction_bridge
no_call
test ! -e "$staged"

# Record the helper's actual boundary: it does not validate the complete tuple
# or establish that a status-1 subprocess result is the intended diagnostic.
install -m 600 "$source_bridge" "$bridge"
run recovery 0 stage
no_call
stage_bytes
oracle_status=1
run extra-operand-reaches-oracle 1 full_instruction export "$a" "$bridge" "$b" extra.cue
argv export "$a" "$staged" "$b" extra.cue
test ! -s stdout
