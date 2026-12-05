# Compare interpreted and generated bootstrap values against the explicit Go CUE oracle.
{
  pkgs,
  goCue,
  executor,
  jsonExports,
  upstreamRoot,
  name ? "cuestacean-bootstrap-values",
}:
pkgs.runCommand name
  {
    nativeBuildInputs = [
      executor
      goCue
      pkgs.jq
    ];
  }
  ''
    set -euo pipefail
    for fixture in lists list-expressions conjunction list-slicing optional-slices nested-lists records records-unify record-expressions nested-records nested-records-unify mixed-collections mixed-unify collection-index-record tests/valid/lists-unify; do
      probe="''${fixture##*/}"
      # Marshal in pinned CUE, not jq: keep every i64 exact.
      printf '%s\n' "$(cue export ${upstreamRoot}/"$probe.cue" --out text)" > expected
      for binary in bootstrap-executor bootstrap-generated; do
        if [ "$binary" = bootstrap-executor ]; then
          "$binary" ${jsonExports}/"$fixture.json" ${jsonExports}/evaluation.json > actual
        else
          "$binary" ${jsonExports}/"$fixture.json" > actual
        fi
        diff -u expected actual
      done
    done
    if cue export ${
      upstreamRoot + "/conjunction-conflict.cue"
    } --out json > expected 2> cue-error; then exit 1; fi
    test ! -s expected
    test -s cue-error
    for binary in bootstrap-executor bootstrap-generated; do
      if [ "$binary" = bootstrap-executor ]; then
        if "$binary" ${jsonExports}/conjunction-conflict.json ${jsonExports}/evaluation.json > actual 2> error; then exit 1; fi
      else
        if "$binary" ${jsonExports}/conjunction-conflict.json > actual 2> error; then exit 1; fi
      fi
      test ! -s actual
      grep -Fx 'conflicting integer values 1 and 2' error
    done
    for pair in list-slicing:range list-slicing:domain optional-slices:range optional-slices:domain; do
      mode="''${pair#*:}"
      fixture="''${pair%:*}-$mode"
      if cue export ${upstreamRoot}/"$fixture.cue" --out json > expected 2> cue-error; then exit 1; fi
      test ! -s expected
      test -s cue-error
      if [ "$mode" = range ]; then message='list slice out of range'; else message='list slicing requires a concrete closed list and integer endpoints'; fi
      for binary in bootstrap-executor bootstrap-generated; do
        if [ "$binary" = bootstrap-executor ]; then
          if "$binary" ${jsonExports}/"$fixture.json" ${jsonExports}/evaluation.json > actual 2> error; then exit 1; fi
        else
          if "$binary" ${jsonExports}/"$fixture.json" > actual 2> error; then exit 1; fi
        fi
        test ! -s actual
        grep -Fx "$message" error
      done
    done
    for fixture in records-conflict records-fields-conflict nested-records-conflict nested-records-scalar-conflict mixed-conflict; do
      if cue export ${upstreamRoot}/"$fixture.cue" --out json > expected 2> cue-error; then exit 1; fi
      test ! -s expected
      test -s cue-error
      grep -E 'conflicting values|field not allowed' cue-error
      for binary in bootstrap-executor bootstrap-generated; do
        if [ "$binary" = bootstrap-executor ]; then
          if "$binary" ${jsonExports}/"$fixture.json" ${jsonExports}/evaluation.json > actual 2> error; then exit 1; fi
        else
          if "$binary" ${jsonExports}/"$fixture.json" > actual 2> error; then exit 1; fi
        fi
        test ! -s actual
        grep -Fx 'conflicting closed record values' error
      done
    done
    for fixture in list-length lists-equal list-indexing collection-index selectors exclusive-bounds records-index records-length records-equal records-logical; do
      cue export ${upstreamRoot}/"$fixture.cue" --out json > expected
      if [ "$fixture" = lists-equal ]; then input=tests/valid/$fixture; else input=$fixture; fi
      bootstrap-executor ${jsonExports}/"$input.json" ${jsonExports}/evaluation.json > actual
      diff -u expected actual
      bootstrap-generated ${jsonExports}/"$input.json" > actual
      diff -u expected actual
    done
    cue export ${upstreamRoot + "/string-length.cue"} --out json > expected
    for binary in bootstrap-executor bootstrap-generated; do
      if [ "$binary" = bootstrap-executor ]; then
        "$binary" ${jsonExports}/string-length.json ${jsonExports}/evaluation.json > actual
      else
        "$binary" ${jsonExports}/string-length.json > actual
      fi
      diff -u expected actual
    done
    for pair in concrete:strings empty:tests/valid/strings-empty equal:tests/valid/strings-equal concatenated:concatenation; do
      property="''${pair%%:*}"
      fixture="''${pair#*:}"
      cue export ${upstreamRoot + "/strings.cue"} -e "$property" --out json | jq -c . > expected
      for binary in bootstrap-executor bootstrap-generated; do
        if [ "$binary" = bootstrap-executor ]; then
          "$binary" ${jsonExports}/"$fixture.json" ${jsonExports}/evaluation.json > actual
        else
          "$binary" ${jsonExports}/"$fixture.json" > actual
        fi
        # Normalize string spelling only; never round numeric scalars.
        jq -e 'type == "string"' actual > /dev/null
        jq -c . actual > normalized
        diff -u expected normalized
      done
    done
    for pair in equal:equality notEqual:inequality mixed:tests/valid/equality-mixed; do
      property="''${pair%%:*}"
      fixture="''${pair#*:}"
      cue export ${upstreamRoot + "/equality.cue"} -e "$property" --out json > expected
      for binary in bootstrap-executor bootstrap-generated; do
        if [ "$binary" = bootstrap-executor ]; then
          "$binary" ${jsonExports}/"$fixture.json" ${jsonExports}/evaluation.json > actual
        else
          "$binary" ${jsonExports}/"$fixture.json" > actual
        fi
        jq -e 'type == "boolean"' actual > /dev/null
        diff -u expected actual
      done
    done
    for pair in integer:ordering text:ordering-text; do
      property="''${pair%%:*}"
      fixture="''${pair#*:}"
      cue export ${upstreamRoot + "/ordering.cue"} -e "$property" --out json > expected
      for binary in bootstrap-executor bootstrap-generated; do
        if [ "$binary" = bootstrap-executor ]; then
          "$binary" ${jsonExports}/"$fixture.json" ${jsonExports}/evaluation.json > actual
        else
          "$binary" ${jsonExports}/"$fixture.json" > actual
        fi
        jq -e 'type == "boolean"' actual > /dev/null
        diff -u expected actual
      done
    done
    for pair in and:logic-and or:logic-or not:not; do
      property="''${pair%%:*}"
      fixture="''${pair#*:}"
      cue export ${upstreamRoot + "/logic.cue"} -e "$property" --out json > expected
      for binary in bootstrap-executor bootstrap-generated; do
        if [ "$binary" = bootstrap-executor ]; then
          "$binary" ${jsonExports}/"$fixture.json" ${jsonExports}/evaluation.json > actual
        else
          "$binary" ${jsonExports}/"$fixture.json" > actual
        fi
        jq -e 'type == "boolean"' actual > /dev/null
        diff -u expected actual
      done
    done
    for pair in nullValue:null combined:top-null; do
      property="''${pair%%:*}"
      fixture="''${pair#*:}"
      cue export ${upstreamRoot + "/lattice.cue"} -e "$property" --out json > expected
      for binary in bootstrap-executor bootstrap-generated; do
        if [ "$binary" = bootstrap-executor ]; then
          "$binary" ${jsonExports}/"$fixture.json" ${jsonExports}/evaluation.json > actual
        else
          "$binary" ${jsonExports}/"$fixture.json" > actual
        fi
        jq -e 'type == "null"' actual > /dev/null
        diff -u expected actual
      done
    done
    if cue export ${upstreamRoot + "/lattice.cue"} -e top --out json > expected 2> cue-error; then exit 1; fi
    test ! -s expected
    test -s cue-error
    for binary in bootstrap-executor bootstrap-generated; do
      if [ "$binary" = bootstrap-executor ]; then
        if "$binary" ${jsonExports}/top.json ${jsonExports}/evaluation.json > actual 2> error; then exit 1; fi
      else
        if "$binary" ${jsonExports}/top.json > actual 2> error; then exit 1; fi
      fi
      test ! -s actual
      test -s error
    done
    for fixture in strings-incomplete strings-conflict strings-mixed; do
      case "$fixture" in
        strings-incomplete) probe=${upstreamRoot + "/strings.cue"}; field=abstract ;;
        strings-conflict) probe=${upstreamRoot + "/string-conflict.cue"}; field=value ;;
        strings-mixed) probe=${upstreamRoot + "/string-mixed.cue"}; field=value ;;
      esac
      if cue export "$probe" -e "$field" --out json > expected 2> cue-error; then exit 1; fi
      test ! -s expected
      test -s cue-error
      for binary in bootstrap-executor bootstrap-generated; do
        if [ "$binary" = bootstrap-executor ]; then
          if "$binary" ${jsonExports}/tests/valid/"$fixture.json" ${jsonExports}/evaluation.json > actual 2> error; then exit 1; fi
        else
          if "$binary" ${jsonExports}/tests/valid/"$fixture.json" > actual 2> error; then exit 1; fi
        fi
        test ! -s actual
        test -s error
      done
    done
    touch "$out"
  ''
