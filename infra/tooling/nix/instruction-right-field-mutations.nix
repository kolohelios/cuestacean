# Right-field source mutations and both-order raw refinement comparisons.
''
  # Keep EVERY variant's source, context, native DATA, raw/native full
  # policies and complete independently predicted/actual Rust separately.
  for variant in canonical priority literal; do
    mkdir "$variant"
    cp "$rightSelector" "$variant/selector.cue"
    case "$variant" in
      canonical) cp "$owner" "$variant/owner.cue"; preferred=right; alternate=left ;;
      priority)
        substitute "$owner" "$variant/owner.cue" --replace-fail '*"right" | "left"' '"right" | *"left"'
        preferred=left; alternate=right ;;
      literal)
        substitute "$owner" "$variant/owner.cue" --replace-fail '*"right" | "left"' '*"left" | "left"'
        preferred=left; alternate=left ;;
    esac
    native "$variant/owner.cue" "$variant/selector.cue" > "$variant/native.json"
    native "$variant/selector.cue" "$variant/owner.cue" > "$variant/native-reversed.json"
    printf '{"field":"%s"}\n' "$preferred" | json > "$variant/expected.json"
    cmp "$variant/native.json" "$variant/expected.json"
    cmp "$variant/native.json" "$variant/native-reversed.json"
    cue export "$variant/owner.cue" "$variant/selector.cue" | json > "$variant/oracle.json"
    cmp "$variant/native.json" "$variant/oracle.json"
    place "$variant/native.json" "$variant/placed.cue"
    policy "$variant/placed.cue" "$selector" forward | json > "$variant/native-full.json"
    policy "$variant/owner.cue" "$selector" reverse | json > "$variant/raw-full.json"
    cmp "$variant/native-full.json" "$variant/raw-full.json"
    fields=$(query -cn --arg p "$preferred" '[range(9)|$p]')
    expected_rust "$fields" > "$variant/expected.rs"
    generate tiny.json "$variant/native-full.json" > "$variant/actual.rs"
    cmp "$variant/expected.rs" "$variant/actual.rs"
    # Literal-only mutation has no alternative context to force.
    if test "$variant" = literal; then continue; fi
    for mask in none 0 1 2 3 4 5 6 7 8 all even odd; do
      name="$variant/$mask"
      mkdir "$name"
      printf '%s\n' 'package bootstrap' '#InstructionLowering & {' > "$name/context.cue"
      fields=(); index=0
      while IFS='|' read -r site constraint; do
        chosen=$preferred
        case "$mask:$index" in
          all:*|even:0|even:2|even:4|even:6|even:8|odd:1|odd:3|odd:5|odd:7) chosen=$alternate ;;
          *) if test "$mask" = "$index"; then chosen=$alternate; fi ;;
        esac
        fields+=("$chosen")
        if test "$chosen" != "$preferred"; then printf "$constraint\n" "$chosen" >> "$name/context.cue"; fi
        index=$((index + 1))
      done < sites.tsv
      printf '%s\n' '}' >> "$name/context.cue"
      printf '%s\n' "''${fields[@]}" | query -Rn '[inputs]' > "$name/expected-fields.json"
      for order in forward reverse; do
        policy "$variant/owner.cue" "$name/context.cue" "$order" | json > "$name/raw-$order.json"
        query --slurpfile paths paths.json '[getpath($paths[0][])]' "$name/raw-$order.json" > "$name/actual-fields-$order.json"
        cmp "$name/expected-fields.json" "$name/actual-fields-$order.json"
        query --slurpfile paths paths.json 'delpaths($paths[0])' "$name/raw-$order.json" | json > "$name/untouched-$order.json"
        query --slurpfile paths paths.json 'delpaths($paths[0])' canonical.json | json > untouched.json
        cmp untouched.json "$name/untouched-$order.json"
        expected_rust "$(< "$name/expected-fields.json")" > "$name/expected-$order.rs"
        generate tiny.json "$name/raw-$order.json" > "$name/actual-$order.rs"
        cmp "$name/expected-$order.rs" "$name/actual-$order.rs"
      done
      cmp "$name/raw-forward.json" "$name/raw-reverse.json"
    done
  done
''
