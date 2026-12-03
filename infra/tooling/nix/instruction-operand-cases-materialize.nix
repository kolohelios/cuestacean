# Independent operand-case expectations and bounded whole-provider verification.
''
  # Independent complete Group expansion, never read back from a producer.
  expected_group() {
    query -n --arg left "$1" --arg right "$2" '
      def wrap($f): {op:"try",value:{op:"group",value:{op:"lower",field:$f}}};
      def call($p): {op:"call",path:$p,args:[wrap($left),wrap($right)]};
      {leftOperand:wrap($left),cases:{
        sum:call("runtime::sum"),less:call("runtime::less"),
        lessEqual:call("runtime::less_equal"),greater:call("runtime::greater"),
        greaterEqual:call("runtime::greater_equal"),notEqual:call("runtime::not_equal"),
        remainder:call("runtime::remainder"),unify:{op:"concat",parts:[
          {op:"text",value:"(|_context: &mut runtime::EvaluationContext| "},
          call("runtime::unify"),{op:"text",value:")(_context)"}]}}}' | json
  }
  materialize() {
    native "$right" "$rightRoot" > "$variant/right.json"
    printf '%s\n' '{"field":"right"}' | json > "$variant/expected-right.json"
    json < "$variant/right.json" > "$variant/sorted-right.json"
    cmp "$variant/expected-right.json" "$variant/sorted-right.json"
    cp "$operandRoot" "$variant/operand-adapter.cue"
    chmod u+w "$variant/operand-adapter.cue"
    printf '\n#InstructionRightField: ' >> "$variant/operand-adapter.cue"
    cat "$variant/right.json" >> "$variant/operand-adapter.cue"
    bounded "$right" "$rightRoot" "$operand" "$operandRoot" "$variant/right.json" "$variant/operand-adapter.cue"
    for order in forward reverse; do
      for repeat in first second; do
        inputs=("$operand" "$variant/operand-adapter.cue")
        if test "$order" = reverse; then inputs=("$variant/operand-adapter.cue" "$operand"); fi
        native "''${inputs[@]}" > "$variant/operand-$order-$repeat.json"
        bounded "$variant/operand-$order-$repeat.json"
        cmp "$variant/operand-forward-first.json" "$variant/operand-$order-$repeat.json"
      done
    done
    cp "$variant/operand-forward-first.json" "$variant/operand.json"
    printf '{"op":"try","value":{"op":"group","value":{"op":"lower","field":"%s"}}}\n' "$rightField" | json > "$variant/expected-operand.json"
    json < "$variant/operand.json" > "$variant/sorted-operand.json"
    cmp "$variant/expected-operand.json" "$variant/sorted-operand.json"
    cp "$groupRoot" "$variant/group-adapter.cue"
    chmod u+w "$variant/group-adapter.cue"
    printf '\n#InstructionRightOperand: ' >> "$variant/group-adapter.cue"
    cat "$variant/operand.json" >> "$variant/group-adapter.cue"
    bounded "$group" "$groupRoot" "$variant/operand.json" "$variant/group-adapter.cue"
    for order in forward reverse; do
      for repeat in first second; do
        inputs=("$group" "$variant/group-adapter.cue")
        if test "$order" = reverse; then inputs=("$variant/group-adapter.cue" "$group"); fi
        native "''${inputs[@]}" > "$variant/$order-$repeat.json"
        bounded "$variant/$order-$repeat.json"
        cmp "$variant/forward-first.json" "$variant/$order-$repeat.json"
      done
    done
    expected_group "$leftField" "$rightField" > "$variant/expected-group.json"
    json < "$variant/forward-first.json" > "$variant/sorted-group.json"
    cmp "$variant/expected-group.json" "$variant/sorted-group.json"
    cue export "$right" "$operand" "$group" "$groupRoot" > "$variant/go-group.json"
    json < "$variant/go-group.json" > "$variant/sorted-go-group.json"
    cmp "$variant/expected-group.json" "$variant/sorted-go-group.json"
  }
''
