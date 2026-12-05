# #401: Bootstrap source and values replay against Go CUE v0.18.0

Host replay at `c6d1709ea61f7314f200cc397f91c984f4a1963e` on
`x86_64-linux`. Both runs used [#526's candidate executor](upstream-v0.18-candidate-executor.md)
and [#523's instruction-meet bundle](upstream-v0.18-candidate-build.md#opt-in-instruction-meet-follow-up),
including the same `evaluation.json` for the interpreter. Only the Go oracle
changed between runs: locked v0.16.1 versus [fixed v0.18.0](upstream-v0.18-candidate-cli.md)
(CUE commit `81b90d2963ed1d60b99306e45507fe6d73f37bb5`). The source recipe
ran verbatim; the values recipe changed only the rendered bundle path. The
bundle matched reviewed `exports` byte for byte. The rendered fixture inputs
and arithmetic ledger matched the checkout.

| Rendered recipe | Locked v0.16.1 | Fixed v0.18.0 |
| --- | --- | --- |
| [`bootstrap-source`](../infra/tooling/nix/bootstrap-source-check.nix) | Exit 0, completed | Exit 1 at the first arithmetic conflict: `conflicts/division-zero` |
| [`bootstrap-values`](../infra/tooling/nix/bootstrap-values-check.nix) | Exit 0, completed | Exit 0, completed; stdout byte-identical to the locked run and stderr empty on both |

Both `cue version` calls exited 0 with empty stderr and Go 1.26.10. The
locked executable reports `(devel)` and language v0.16.1; the candidate
reports v0.18.0 for both. Neither recipe has a version guard. The observed
source failures are oracle diagnostic and syntax-admission changes, not
version assertions, missing inputs, launch failures, timeouts or registry errors.

## Source: exact first failure and unchanged controls

The first 18 ledger rows passed with either oracle. The next row,
`conflicts/division-zero`, runs the native infix fixture and the independently
authored Go `div(7, 0)` expression. Native exited 2 with empty stdout and
exact stderr `integer division by zero`. Both Go exports exited 1 with
empty stdout. The first stderr line was `division by zero:` on locked Go and
`error in call to div: division by zero:` on the candidate. The
[first-line diff](../infra/tooling/nix/bootstrap-source-arithmetic.sh#L46)
printed that mismatch to recipe stdout; recipe stderr was empty. The original
candidate run did not reach any non-ledger fixture. This is a diagnostic
contract failure, not a changed arithmetic value or a parser rejection.

Running the same ledger rows independently in their original order exposed
exactly six first-line mismatches: `conflicts/{division,mod,quo,rem}-zero`
and `rejected/logic-{eager,or-eager}`. In each, the candidate added
`error in call to NAME: ` (the two eager cases both use `div`); the exact
native diagnostics, statuses and empty stdout assertions still held. The
refinement conflict and two incomplete-operand rows kept their exact checked
Go lines. The signed boundary controls still agreed on `9223372036854775807`
for `mod-minimum` and `0` for the MIN/-1 remainders; the two MIN/-1 quotients
still give Go `9223372036854775808` and native exit 2 with
`signed 64-bit integer division overflow`. No arithmetic result was rounded
or rebaselined.

The separate replay of the post-ledger body completed the non-arithmetic
valid, conflict and incomplete loops on both pins. The candidate then stopped
at the selected upstream rejection for [`list-index-close.cue`](../bootstrap/source/rejected/list-index-close.cue),
`[1][0,]`. This is the first failure in that body: the
[`if cue export …; then exit 1; fi` assertion](../infra/tooling/nix/bootstrap-source-check.nix#L70)
fired because the candidate returned **0**, stdout `1\n`, empty stderr.
Locked Go returned **1**, empty stdout, with first stderr line
`expected ']', found ',':`. The unchanged native command returned **2**,
empty stdout, with `source byte 5: expected closing bracket`. A separate
candidate control with `--language-version=v0.16.1` still exported `1` from
the same standalone input; no language override was used in either recipe.

All other selected upstream negatives still exited 1 with empty stdout and
nonempty stderr when run separately in order. `list-index-range` retained its
first line but gained a source position; `bounds-exclusive-domain` changed
from `invalid value true (type bool) for bound >:` to `cannot use bool for bound >:`.
The recipe does not pin their stderr text. The existing `list-index-extrema`
control returned exact `9223372036854775807` in both Go executables and native.
The unchanged final native rejection loop passed in isolation. None of these
controls makes the full candidate source recipe pass.

## Values: no asserted drift

The original fixture order, interpreter/generated invocations and checks all
ran through completion. Exact collection marshaling, scalar bytes, typed
string/boolean/null checks, empty stdout on rejection, and the exact native
conjunction/slice/record diagnostic assertions remained intact. The matched
recipe stdout SHA-256 was
`63b4acd39460f0bc2ad08bd08caa914c3c79c563931eab88337ddde7f0246d41`.
This is not a byte-for-byte claim about diagnostics the recipe only checks for
nonemptiness or category. See the [source profile](../bootstrap/source/README.md#checks-and-regeneration)
and [executor contract](../bootstrap/executor/README.md) for the independent
arithmetic, source and interpreter/generated expectations.

## Replay from realized paths only

From the checkout root, use Bash on the recorded NixOS platform. The example
queries existing derivations and writes only to scratch. The two recipe
fingerprints cover the rendered commands, fixture order and fixture store
paths; missing store inputs or a failed locked control invalidate the pair.
No builds, fetches, upstream scripts, trace, pin or baseline changes, or full
preflight were run. This is host evidence, not a Nix sandbox or pin-promotion
result.

```bash
(
  set -euo pipefail
  src=$(pwd -P)
  s=/nix/store
  source_drv=$s/x9iwmlnpr0pp202x32f44j24m9wya8dx-cuestacean-bootstrap-source.drv
  values_drv=$s/01kmsswsmr8dsf7ymyi1gx8adpvrcv6d-cuestacean-bootstrap-values.drv
  executor_drv=$s/h011fa6scnyi9dnz2vwv980yb89ljk4x-bootstrap-executor-0.1.0.drv
  exe=$s/lf7fgfcgldhyxr98kdpbh6yc2qxixfak-bootstrap-executor-0.1.0
  bundle=$s/0bj7j2c60m1hk4ng9fq20j995m6bdalw-cuestacean-bootstrap-json
  reviewed=$s/h42ijq275fl447i8h7aml2fpz3rhcnw6-cuestacean-bootstrap-json
  old=$s/nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1
  new=$s/23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0
  bash_bin=$s/hc49zakwkkyp9zlyl80b71jhxkpn4hsx-bash-5.3p9/bin/bash
  jq_bin=$s/5gzyrb8fdgqcj9qyg0dhz5c20m0k4b78-jq-1.8.2-bin/bin
  core=$s/kwc34h21my8mf7xbqm9gxs1xfx07xb4i-coreutils-9.11/bin
  diff_bin=$s/j94gqsd625lr89i34h2dhhvi7x8yjjdb-diffutils-3.12/bin
  grep_bin=$s/pbxald1gihb1bl9l30j764q0ibb55421-gnugrep-3.12/bin
  source_root=$s/m8494g7nlldzldjg63h6swvcd88aj2la-source
  ledger=$s/ms3vlg04xpdpxa7cshy3xv32pa4spixy-bootstrap-source-arithmetic.sh
  upstream=$s/cy1jijfqdm28nlszcv9ywsk44xjq8b9m-upstream
  for f in "$old/bin/cue" "$new/bin/cue" "$exe"/bin/bootstrap-{source,executor,generated} \
           "$bash_bin" "$jq_bin/jq" "$core"/{env,timeout,head,touch} \
           "$diff_bin"/{cmp,diff} "$grep_bin/grep"; do
    test -f "$f" && test -x "$f" || { printf 'Missing executable: %s\n' "$f" >&2; exit 2; }
  done
  test "$(nix-store -q --outputs "$executor_drv")" = "$exe"
  test "$(nix-store -q --binding CUESTACEAN_BOOTSTRAP_JSON "$executor_drv")" = "$bundle"
  test "$(nix hash path "$exe")" = 'sha256-TOcsjvUCEVHF7HWsCd4HBzm55ncb+hPz7q4rLQlTIbA='
  test "$(nix hash path "$bundle")" = 'sha256-cxWmj/eAQieiTvGkfVpL2CFYrnzvYlcqgUiCKAzjnRE='
  diff -r "$reviewed" "$bundle"
  diff -r "$src/bootstrap/source" "$source_root"
  diff -r "$src/bootstrap/tests/upstream" "$upstream"
  cmp "$src/infra/tooling/nix/bootstrap-source-arithmetic.sh" "$ledger"

  w=$(mktemp -d /tmp/candidate-source-values401.XXXXXXXX)
  printf 'Receipts: %s\n' "$w"
  nix-store -q --binding buildCommand "$source_drv" > "$w/source.sh"
  nix-store -q --binding buildCommand "$values_drv" > "$w/values.sh"
  sha256sum --check <<EOF
26f6bae0721f3c672ac0a45c60fad31a3c96464e09124cc0619ae974cf33e183  $w/source.sh
9b9f468c7694348f0f86ae525d55d5f0ff2fd25da760dfd6d18aa81ae530a923  $w/values.sh
e67cd476bb3e54cab81b60a3a041fdc969377d659001984368bfe28a77ec294a  $old/bin/cue
9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb  $new/bin/cue
EOF
  grep -Eo '/nix/store/[a-z0-9]{32}-[a-z-]+\.cue' "$w/values.sh" | sort -u |
    while IFS= read -r path; do cmp "$path" "$upstream/${path:44}"; done
  while IFS= read -r line; do
    printf '%s\n' "${line//"$reviewed"/"$bundle"}"
  done < "$w/values.sh" > "$w/values-candidate-bundle.sh"

  run() {
    local name=$1 pin=$2 status=0 d=$w/$1
    shift 2
    mkdir -p "$d/home"
    (cd "$d" && "$core/env" -i LC_ALL=C HOME="$d/home" CUE_REGISTRY=none out="$d/done" \
      PATH="$pin/bin:$exe/bin:$jq_bin:$core:$diff_bin:$grep_bin" \
      "$core/timeout" -k 5s 180s "$@" </dev/null) >"$d/stdout" 2>"$d/stderr" || status=$?
    printf '%s\n' "$status" > "$d/status"
    printf '%s: exit %s\n' "$name" "$status"
  }
  for pair in reviewed candidate; do
    pin=$old version='(devel)' language=v0.16.1
    if [[ $pair == candidate ]]; then pin=$new version=v0.18.0 language=v0.18.0; fi
    run "$pair-version" "$pin" "$pin/bin/cue" version
    d=$w/$pair-version
    test "$(<"$d/status")" = 0 && test ! -s "$d/stderr" || exit 1
    grep -Fx "cue version $version" "$d/stdout"
    grep -Fx "CUE language version $language" "$d/stdout"
    grep -Fx 'Go version go1.26.10' "$d/stdout"
    run "$pair-source" "$pin" "$bash_bin" "$w/source.sh"
    run "$pair-values" "$pin" "$bash_bin" "$w/values-candidate-bundle.sh"
  done
  for name in reviewed-source reviewed-values candidate-values; do
    test "$(<"$w/$name/status")" = 0
    test -f "$w/$name/done"
    test ! -s "$w/$name/stderr"
  done
  cmp "$w/reviewed-values/stdout" "$w/candidate-values/stdout"
  d=$w/candidate-source
  test "$(<"$d/status")" = 1
  test ! -e "$d/done"
  test ! -s "$d/stderr"
  test ! -s "$d/arithmetic.out"
  grep -Fx 'Checking arithmetic pair: conflicts/division-zero' "$d/stdout"
  grep -Fx -- '-division by zero:' "$d/stdout"
  grep -Fx -- '+error in call to div: division by zero:' "$d/stdout"

  # Isolate the second source failure without accepting new arithmetic output.
  # Run the original ledger calls one at a time, keeping their own statuses.
  mkdir "$w/rows"
  awk '/^# Ledger:/ {exit} {print}' "$ledger" > "$w/definitions.sh"
  awk -v dir="$w/rows" '
    /^# Ledger:/ {body=1}
    body && /^(arithmetic_value|check_arithmetic_pair) / {
      if (file) close(file)
      file=sprintf("%s/%02d.sh",dir,++n)
      print $2
    }
    body && file && (/^(arithmetic_value|check_arithmetic_pair) / || /^  /) {print >file}
    END {if (n!=29) exit 1}
  ' "$ledger" > "$w/fixtures"
  for pair in reviewed candidate; do
    pin=$old; [[ $pair != candidate ]] || pin=$new
    for row in "$w"/rows/*.sh; do
      key=${row##*/}; key=${key%.sh}
      run "$pair-ledger-$key" "$pin" "$bash_bin" -euo pipefail \
        -c '. "$1" "$2"; . "$3"' _ "$w/definitions.sh" "$source_root" "$row"
      d=$w/$pair-ledger-$key
      op=
      case "$pair:$key" in
        candidate:19|candidate:26|candidate:27) op=div ;;
        candidate:20) op=mod ;;
        candidate:21) op=quo ;;
        candidate:22) op=rem ;;
      esac
      if [[ -z $op ]]; then
        test "$(<"$d/status")" = 0
      else
        test "$(<"$d/status")" = 1
        test ! -s "$d/arithmetic.out"
        grep -Fx -- "+error in call to $op: division by zero:" "$d/stdout"
      fi
    done
  done
  # This only reconstructs the exclusion set for the unchanged post-ledger
  # loops. It does not mark those independent ledger results as passing.
  {
    printf 'set -euo pipefail\nsource_root=%q\n. %q "$source_root"\n' "$source_root" "$w/definitions.sh"
    printf 'while IFS= read -r fixture; do arithmetic_checked["$source_root/$fixture.cue"]=1; done < %q\n' "$w/fixtures"
    tail -n +4 "$w/source.sh"
  } > "$w/source-tail.sh"
  run reviewed-source-tail "$old" "$bash_bin" "$w/source-tail.sh"
  run candidate-source-tail "$new" "$bash_bin" "$w/source-tail.sh"
  fixture=$source_root/rejected/list-index-close.cue
  run reviewed-index-close "$old" "$old/bin/cue" export "$fixture" --out json
  run candidate-index-close "$new" "$new/bin/cue" export "$fixture" --out json
  run native-index-close "$new" "$exe/bin/bootstrap-source" "$fixture"
  test "$(<"$w/reviewed-source-tail/status")" = 0
  test -f "$w/reviewed-source-tail/done"
  test "$(<"$w/candidate-source-tail/status")" = 1
  test ! -e "$w/candidate-source-tail/done"
  test ! -s "$w/candidate-source-tail/cue-error"
  for spec in reviewed:1 candidate:0 native:2; do
    test "$(<"$w/${spec%:*}-index-close/status")" = "${spec#*:}"
  done
  test ! -s "$w/reviewed-index-close/stdout"
  test ! -s "$w/native-index-close/stdout"
  test ! -s "$w/candidate-index-close/stderr"
  grep -Fx "expected ']', found ',':" "$w/reviewed-index-close/stderr"
  grep -Fx 'source byte 5: expected closing bracket' "$w/native-index-close/stderr"
  cmp <(printf '1\n') "$w/candidate-index-close/stdout"
  cmp "$w/candidate-source-tail/expected" "$w/candidate-index-close/stdout"
)
```
