# Check source evaluation and rejection against the explicit Go CUE oracle.
{
  pkgs,
  goCue,
  executor,
  sourceRoot,
  candidateV018 ? false,
}:
let
  inherit (pkgs) lib;
  arithmetic = ./bootstrap-source-arithmetic.sh;
  # Keep the required ledger's store input byte-identical. For the candidate,
  # change only these exact Go expectations, never the observed diagnostic.
  candidateArithmetic =
    let
      patch =
        fixture: expr: builtin:
        let
          from = ''
            check_arithmetic_pair ${fixture} '${expr}' \
              2 'integer division by zero' 1 'division by zero:'
          '';
        in
        {
          inherit from;
          to =
            builtins.replaceStrings
              [ "'division by zero:'" ]
              [ "'error in call to ${builtin}: division by zero:'" ]
              from;
        };
      patches = [
        (patch "conflicts/division-zero" "div(7, 0)" "div")
        (patch "conflicts/mod-zero" "mod(7, 0)" "mod")
        (patch "conflicts/quo-zero" "quo(7, 0)" "quo")
        (patch "conflicts/rem-zero" "rem(7, 0)" "rem")
        (patch "rejected/logic-eager" "false && (div(1, 0) == 0)" "div")
        (patch "rejected/logic-or-eager" "true || (div(1, 0) == 0)" "div")
      ];
      ledger = builtins.readFile arithmetic;
    in
    assert lib.assertMsg (builtins.all (
      p: builtins.length (lib.splitString p.from ledger) == 2
    ) patches) "v0.18 arithmetic expectations no longer match the reviewed ledger exactly once per row";
    builtins.toFile "bootstrap-source-arithmetic-v018.sh" (
      builtins.replaceStrings (map (p: p.from) patches) (map (p: p.to) patches) ledger
    );
in
pkgs.runCommand
  (if candidateV018 then "cue-v018-candidate-source" else "cuestacean-bootstrap-source")
  {
    nativeBuildInputs = [
      executor
      goCue
      pkgs.jq
    ];
  }
  ''
    set -euo pipefail
    source_root=${sourceRoot}
    . ${if candidateV018 then candidateArithmetic else arithmetic} "$source_root"

    printf 'package probe\nimport "encoding/json"\nout: json.Marshal(value)\n' > compact.cue
    for source in "$source_root"/valid/*.cue; do
      if arithmetic_fixture_checked "$source"; then continue; fi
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
    for source in "$source_root"/conflicts/*.cue "$source_root"/incomplete/*.cue; do
      if arithmetic_fixture_checked "$source"; then continue; fi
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
    for source in "$source_root"/rejected/ordering-{boolean,mixed}.cue "$source_root"/rejected/logic-{left,selected,eager,or-eager}.cue "$source_root"/rejected/call-{domain,arity,empty,name-newline}.cue "$source_root"/rejected/list-index-{range,negative,type,close}.cue "$source_root"/rejected/slice-{range,domain,stride}.cue "$source_root"/rejected/conjunction-{domain,close}.cue "$source_root"/rejected/bounds-exclusive-domain.cue "$source_root"/rejected/not-integer.cue "$source_root"/rejected/null-conflict.cue "$source_root"/rejected/radix-uppercase-{binary,octal}.cue; do
      ${
        lib.optionalString candidateV018 (
          builtins.replaceStrings [ "\n" ] [ "\n  " ] ''
            if [ "$source" = "$source_root/rejected/list-index-close.cue" ]; then
              # Go-only syntax admission. The final native loop still rejects it.
              printf 'Checking Go-only syntax admission: rejected/list-index-close.cue\n'
              cue export "$source" --out json > expected 2> cue-error
              test ! -s cue-error
              diff -u <(printf '1\n') expected
              continue
            fi
          ''
        )
      }if arithmetic_fixture_checked "$source"; then continue; fi
      if cue export "$source" --out json > expected 2> cue-error; then exit 1; fi
      test ! -s expected
      test -s cue-error
    done
    for source in "$source_root"/rejected/*.cue; do
      if arithmetic_fixture_checked "$source"; then continue; fi
      if bootstrap-source "$source" > actual 2> error; then
        echo "Expected rejection: $source" >&2
        exit 1
      fi
      test ! -s actual
      test -s error
    done
    touch "$out"
  ''
