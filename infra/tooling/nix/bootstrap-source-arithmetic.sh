# Sourced by bootstrap-source-check.nix in a scratch directory under set -euo pipefail.
arithmetic_source_root=$1
declare -A arithmetic_checked=()

arithmetic_fixture_checked() {
  [[ ${arithmetic_checked[$1]+paired} ]]
}

arithmetic_run() {
  local expected_status=$1 status=0
  shift
  "$@" > arithmetic.out 2> arithmetic.err || status=$?
  if [[ "$status" != "$expected_status" ]]; then
    printf '%s: expected status %s, got %s\n' "$*" "$expected_status" "$status" >&2
    cat arithmetic.err >&2
    return 1
  fi
}

check_arithmetic_pair() {
  local fixture="$arithmetic_source_root/$1.cue" expr=$2
  local native_status=$3 native_expected=$4 go_status=$5 go_expected=$6
  printf 'Checking arithmetic pair: %s\n' "$1"
  printf '%s\n' "$expr" > arithmetic.cue

  arithmetic_run "$native_status" bootstrap-source "$fixture"
  if [[ "$native_status" = 0 ]]; then
    test ! -s arithmetic.err
    diff -u <(printf '%s\n' "$native_expected") arithmetic.out
  else
    test ! -s arithmetic.out
    diff -u <(printf '%s\n' "$native_expected") arithmetic.err
  fi

  arithmetic_run "$go_status" cue export arithmetic.cue --out json
  if [[ "$go_status" = 0 ]]; then
    test ! -s arithmetic.err
    # Permit only the exact alternate spelling of integer zero, on the Go side.
    if [[ "$go_expected" = 0 ]] && cmp -s <(printf '%s\n' -0) arithmetic.out; then
      printf '0\n' > arithmetic.out
    fi
    diff -u <(printf '%s\n' "$go_expected") arithmetic.out
  else
    test ! -s arithmetic.out
    # Match the semantic diagnostic, not source positions or just any rejection.
    diff -u <(printf '%s\n' "$go_expected") <(head -n 1 arithmetic.err)
  fi
  arithmetic_checked["$fixture"]=1
}

arithmetic_value() {
  check_arithmetic_pair "$1" "$2" 0 "$3" 0 "$3"
}

# Ledger: original native fixture, complete Go expression, independent result.
# The expressions are handwritten counterparts, not rewrites of the native input.
arithmetic_value valid/bounds-computed '>=(1 + 2) & <=(div(0x20, 2)) & (2 * 3)' 6
arithmetic_value valid/comments-word-operator '1 + quo(8, 2)' 5
arithmetic_value valid/div-euclidean 'div(-7, 3)' -3
arithmetic_value valid/div-minimum 'div(-9223372036854775808, -9223372036854775808)' 1
arithmetic_value valid/div-sign 'div(-7, -3)' 3
arithmetic_value valid/division-negation '-(quo(7, 3)) * -2' 4
arithmetic_value valid/division-nested 'div(div(20, 3), mod(7, 5))' 3
arithmetic_value valid/division-precedence '1 + div(20, 3) * 2 - 1' 12
arithmetic_value valid/division-unify 'mod(int & -7, int & 3) & 2' 2
arithmetic_value valid/mod-minimum 'mod(-1, -9223372036854775808)' 9223372036854775807
arithmetic_value valid/mod-overflow-pair 'mod(-9223372036854775808, -1)' 0
arithmetic_value valid/mod-sign 'mod(-7, -3)' 2
arithmetic_value valid/quo-glued 'quo(8, 2)' 4
arithmetic_value valid/quo-sign 'quo(-7, -3)' 2
arithmetic_value valid/quo-signed-glued 'quo(7, -3)' -2
arithmetic_value valid/quo-zero-result 'quo(-1, 2)' 0
arithmetic_value valid/rem-overflow-pair 'rem(-9223372036854775808, -1)' 0
arithmetic_value valid/rem-sign 'rem(-7, -3)' -1

# Native status and exact message; Go status and first diagnostic line.
check_arithmetic_pair conflicts/division-zero 'div(7, 0)' \
  2 'integer division by zero' 1 'division by zero:'
check_arithmetic_pair conflicts/mod-zero 'mod(7, 0)' \
  2 'integer division by zero' 1 'division by zero:'
check_arithmetic_pair conflicts/quo-zero 'quo(7, 0)' \
  2 'integer division by zero' 1 'division by zero:'
check_arithmetic_pair conflicts/rem-zero 'rem(7, 0)' \
  2 'integer division by zero' 1 'division by zero:'
check_arithmetic_pair conflicts/division-refine 'div(7, 3) & 3' \
  2 'conflicting integer values 2 and 3' 1 'conflicting values 2 and 3:'
check_arithmetic_pair incomplete/division-int 'div(int, 2)' \
  2 'arithmetic requires compatible concrete operands' \
  1 'incomplete number in argument to div builtin: int:'
check_arithmetic_pair incomplete/mod-bound 'mod(>=0, 2)' \
  2 'arithmetic requires compatible concrete operands' \
  1 'incomplete number in argument to mod builtin: >=0:'
check_arithmetic_pair rejected/logic-eager 'false && (div(1, 0) == 0)' \
  2 'integer division by zero' 1 'division by zero:'
check_arithmetic_pair rejected/logic-or-eager 'true || (div(1, 0) == 0)' \
  2 'integer division by zero' 1 'division by zero:'

# Intentionally different domains: the exact Go quotient is outside signed i64.
check_arithmetic_pair rejected/div-overflow 'div(-9223372036854775808, -1)' \
  2 'signed 64-bit integer division overflow' 0 9223372036854775808
check_arithmetic_pair rejected/quo-overflow 'quo(-9223372036854775808, -1)' \
  2 'signed 64-bit integer division overflow' 0 9223372036854775808
