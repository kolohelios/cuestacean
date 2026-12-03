# Check source evaluation and rejection against the pinned Go CUE oracle.
{
  pkgs,
  executor,
  sourceRoot,
}:
pkgs.runCommand "cuestacean-bootstrap-source"
  {
    nativeBuildInputs = [
      executor
      pkgs.cue
      pkgs.jq
    ];
  }
  ''
    set -euo pipefail
    printf 'package probe\nimport "encoding/json"\nout: json.Marshal(value)\n' > compact.cue
    for source in ${sourceRoot}/valid/*.cue; do
      cue export "$source" --out json > expected
      # CUE can spell integer zero as -0; i64 output is canonical 0.
      # Normalize only that spelling, without rounding any integers.
      IFS= read -r scalar < expected
      if [ "$scalar" = "-0" ]; then printf '0\n' > expected; fi
      bootstrap-source "$source" > actual
      case "$scalar" in
        '['*|'{'*)
          # Reimport/marshal collections with CUE: exact integers,
          # normalized whitespace/string escapes, never jq numbers.
          # Record fixtures spell byte-ordered labels at every level;
          # independent Rust tests pin ordering of arbitrary input.
          for side in expected actual; do
            cue import -p probe -l '"value"' --outfile - json: "$side" > value.cue
            cue export value.cue compact.cue -e out --out text > normalized-"$side"
          done
          diff -u normalized-expected normalized-actual
          ;;
        \"*)
          # String encoders may differ in JSON escape spelling.
          jq -e 'type == "string"' expected > /dev/null
          jq -e 'type == "string"' actual > /dev/null
          jq -c . expected > normalized-expected
          jq -c . actual > normalized-actual
          diff -u normalized-expected normalized-actual
          ;;
        *) diff -u expected actual ;;
      esac
    done
    for source in ${sourceRoot}/conflicts/*.cue ${sourceRoot}/incomplete/*.cue; do
      if cue export "$source" --out json > expected 2> cue-error; then
        echo "Expected upstream export failure: $source" >&2
        exit 1
      fi
      if bootstrap-source "$source" > actual 2> error; then
        echo "Expected bootstrap export failure: $source" >&2
        exit 1
      fi
      test ! -s expected
      test -s cue-error
      test ! -s actual
      test -s error
    done
    # These selected domain/syntax rejections must also fail upstream.
    for source in ${sourceRoot}/rejected/ordering-{boolean,mixed}.cue ${sourceRoot}/rejected/logic-{left,selected,eager,or-eager}.cue ${sourceRoot}/rejected/call-{domain,arity,empty,name-newline}.cue ${sourceRoot}/rejected/list-index-{range,negative,type,close}.cue ${sourceRoot}/rejected/slice-{range,domain,stride}.cue ${sourceRoot}/rejected/conjunction-{domain,close}.cue ${sourceRoot}/rejected/bounds-exclusive-domain.cue ${sourceRoot}/rejected/not-integer.cue ${sourceRoot}/rejected/null-conflict.cue ${sourceRoot}/rejected/radix-uppercase-{binary,octal}.cue; do
      if cue export "$source" --out json > expected 2> cue-error; then exit 1; fi
      test ! -s expected
      test -s cue-error
    done
    for source in ${sourceRoot}/rejected/*.cue; do
      if bootstrap-source "$source" > actual 2> error; then
        echo "Expected rejection: $source" >&2
        exit 1
      fi
      test ! -s actual
      test -s error
    done
    touch "$out"
  ''
