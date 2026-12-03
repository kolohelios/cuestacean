# Independent runtime expectations and bounded whole-provider verification.
{ bootstrapRoot }:
{
  expectations = ''
    # Every answer below is independently specified; none seeds native input.
    expected_runtime() {
      query -n --arg left "$runtimeLeft" --arg right "$rightField" --arg opening "$opening" \
        --arg difference "$differenceMethod" --arg index "$indexMethod" '
        def wrap($f): {op:"try",value:{op:"group",value:{op:"lower",field:$f}}};
        def text($s): {op:"text",value:$s};
        {op:"concat",parts:[{op:"select",field:"op",cases:{
          index:text("runtime::"+$index),difference:text("runtime::"+$difference),
          product:text("runtime::product"),divide:text("runtime::divide"),
          modulo:text("runtime::modulo"),quotient:text("runtime::quotient"),
          recordIndex:text("runtime::record_index"),listIndex:text("runtime::list_index"),
          logicalAnd:text("runtime::logical_and"),logicalOr:text("runtime::logical_or"),
          equal:text("runtime::equal")}},text($opening),wrap($left),text(", "),wrap($right),text(")")]}' | json
    }
  '';
  materialize = ''
    materialize() {
      pair "$right" "$rightRoot" "$variant/right"
      adapterPath="$variant/operand-adapter.cue"
      adapter "$operandRoot" "$adapterPath" "RightField=$variant/right-forward-first.json"
      pair "$operand" "$adapterPath" "$variant/operand"
      adapterPath="$variant/group-adapter.cue"
      adapter "$groupRoot" "$adapterPath" "RightOperand=$variant/operand-forward-first.json"
      pair "$group" "$adapterPath" "$variant/group"
      pair ${bootstrapRoot + "/native-policy-package.cue"} "$variant/binary-owner.cue" "$variant/binary"
      place '#InstructionBinaryTables' "$variant/binary-forward-first.json" "$variant/binary.cue"
      binary="$variant/binary.cue"
      adapterPath="$variant/runtime-adapter.cue"
      adapter "$root" "$adapterPath" "BinaryTables=$variant/binary-forward-first.json" \
        "OperandCases=$variant/group-forward-first.json" "RightOperand=$variant/operand-forward-first.json"
      pair "$runtime" "$adapterPath" "$variant/runtime"
      expected_runtime > "$variant/expected-runtime.json"
      json < "$variant/runtime-forward-first.json" > "$variant/sorted-runtime.json"
      cmp "$variant/expected-runtime.json" "$variant/sorted-runtime.json"
      for order in forward reverse; do
        inputs=("$runtime" "$adapterPath")
        if test "$order" = reverse; then inputs=("$adapterPath" "$runtime"); fi
        cue export "''${inputs[@]}" > "$variant/go-$order.json"
        json < "$variant/go-$order.json" > "$variant/go-sorted.json"
        cmp "$variant/expected-runtime.json" "$variant/go-sorted.json"
      done
    }
  '';
}
