# Verifier-only order, association, failure propagation and recovery checks.
''
  # Enumeration is independent of the composer/producer. ALL14 Catalan trees.
  query -nr '
    def orders: if length==0 then [] else .[] as $x | [.[]|select(.!=$x)] | orders | [$x]+. end;
    ["core","unary","group","shell","module"] | orders | join(" ")' > orders
  query -nr '
    def trees($n;$offset):
      if $n==1 then [($offset|tostring)] else
        [range(1;$n) as $k | trees($k;$offset)[] as $a |
         trees($n-$k;$offset+$k)[] | $a+" "+.+" +"] end;
    trees(5;0)[]' > trees
  test "$(wc -l < orders)" -eq 120 && test "$(sort -u orders | wc -l)" -eq 120
  test "$(wc -l < trees)" -eq 14 && test "$(sort -u trees | wc -l)" -eq 14
  cp canonical/core-forward-first.json part-core.json
  cp canonical/unary-forward-first.json part-unary.json
  cp canonical/group-forward-first.json part-group.json
  cp canonical/shell-forward-first.json part-shell.json
  cp canonical/module-forward-first.json part-module.json
  calls=0; results=0
  : > composition-coverage
  for repeat in first second; do
    while read -r a b c d e; do
      parts=("part-$a.json" "part-$b.json" "part-$c.json" "part-$d.json" "part-$e.json")
      while read -r tree; do
        stack=(); index=0
        for token in $tree; do
          if test "$token" = +; then
            size=''${#stack[@]}; test "$size" -ge 2
            leftFile=''${stack[size-2]}; rightFile=''${stack[size-1]}
            stack=("''${stack[@]:0:size-2}")
            result="tree-$index.json"; index=$((index+1))
            compose "$leftFile" "$rightFile" "$result"
            calls=$((calls+1)); stack+=("$result")
          else stack+=("''${parts[token]}"); fi
        done
        test "$index" -eq 4 && test "''${#stack[@]}" -eq 1
        cmp "''${stack[0]}" canonical/expected-policy.json
        printf '%s|%s %s %s %s %s|%s\n' "$repeat" "$a" "$b" "$c" "$d" "$e" "$tree" >> composition-coverage
        results=$((results+1))
      done < trees
    done < orders
  done
  test "$calls" -eq 13440 && test "$results" -eq 3360
  test "$(sort -u composition-coverage | wc -l)" -eq 3360
  printf 'calls=%s results=%s\n' "$calls" "$results" > composition-complete
  # Strict binary wrapper failure propagation, including conditional callers.
  printf '{}\n' > empty.json; printf '[]\n' > array.json
  printf '{"x":1}\n' > overlap.json; printf '{"x":[]}\n' > atomic.json
  query -S . overlap.json > overlap-sorted.json
  for pair in 'array.json empty.json' 'overlap.json overlap.json' 'atomic.json atomic.json'; do
    read -r a b <<< "$pair"
    for mode in normal if or; do
      rm -f rejected.json
      status=0
      case "$mode" in
        normal) set +e; compose "$a" "$b" rejected.json > failure.out 2> failure.err; status=$?; set -e ;;
        if) if compose "$a" "$b" rejected.json > failure.out 2> failure.err; then exit 1; else status=$?; fi ;;
        or) compose "$a" "$b" rejected.json > failure.out 2> failure.err || status=$? ;;
      esac
      test "$status" -ne 0 && test ! -e rejected.json
      compose empty.json overlap.json recovery.json
      cmp recovery.json overlap-sorted.json
    done
  done
  query -n '{a:("x"*40000)}' > large-a.json
  query -n '{b:("x"*40000)}' > large-b.json
  if compose large-a.json large-b.json oversized.json > large.out 2> large.err; then exit 1; fi
  test ! -e oversized.json
  if compose overlap.json empty.json overlap.json; then exit 1; fi
  ln overlap.json linked.json
  if compose linked.json empty.json overlap.json; then exit 1; fi
''
