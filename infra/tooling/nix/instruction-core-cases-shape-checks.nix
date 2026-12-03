# Independent core case tree and verifier-only completeness/shape checks.
''
  # COMPLETE independent expansion: neither producer output nor schema is an answer.
  query -n '
    def path($v): {op:"path",value:$v};
    def read($op;$field): {op:$op,field:$field};
    def call($p;$a): {op:"call",path:$p,args:$a};
    def wrap($op;$v): {op:$op,value:$v};
    def lower($f): wrap("try";wrap("group";read("lower";$f)));
    path("node") as $node | read("string";"field") as $field |
    path("_context") as $ctx | path("evaluate") as $eval |
    {cases:{
      "null":wrap("ok";path("runtime::Value::Null")),
      top:wrap("ok";path("runtime::Value::Top")),
      int:wrap("ok";path("runtime::Value::Int")),
      bool:wrap("ok";path("runtime::Value::Bool")),
      stringType:wrap("ok";path("runtime::Value::String")),
      text:call("runtime::text";[$node,$field]),
      list:call("runtime::list";[$node,$field]),
      record:call("runtime::record";[$node,$field]),
      recordExpression:call("runtime::record_expression";[$node,$field,$ctx,$eval]),
      listExpression:call("runtime::list_expression";[$node,$field,$ctx,$eval]),
      boolean:wrap("ok";call("runtime::Value::Boolean";[read("boolean";"value")])),
      field:call("runtime::integer";[$node,$field]),
      evaluate:call("evaluate";[wrap("try";call("runtime::field";[$node,$field])),$ctx]),
      conjunction:call("runtime::conjunction";[$node,$field,$ctx,$eval]),
      slice:call("runtime::slice_fields";[$node,read("string";"operandField"),
        read("string";"lowerField"),read("string";"upperField"),$ctx,$eval]),
      listSlice:{op:"concat",parts:[{op:"text",value:"(|_context: &mut runtime::EvaluationContext| "},
        call("runtime::list_slice";[lower("value"),lower("lower"),lower("upper")]),
        {op:"text",value:")(_context)"}]}
    }}' | json > expected.json
  cmp expected.json body.json
  query -c 'paths(scalars)' expected.json > slots
  test "$(wc -l < slots)" -eq 118
  no_shape() {
    if cue export "$coreShape" "$@" > failed.json 2> failed.err; then exit 1; fi
    test ! -s failed.json && test -s failed.err
  }
  no_policy() {
    rm -f full-export-started
    if policy "$selector" forward > failed-policy.json 2> failed-policy.err; then exit 1; fi
    test ! -s failed-policy.json && test -s failed-policy.err
    test ! -e full-export-started
  }
  # Absence is incomplete, while wrong types/extras/array lengths conflict.
  cue eval "$coreShape" > /dev/null
  no_shape
  grep -F 'incomplete value' failed.err
  query -r '.cases | keys[]' expected.json > case-names
  test "$(wc -l < case-names)" -eq 16
  while read -r name; do
    query --arg name "$name" 'del(.cases[$name])' expected.json > missing.json
    cue eval "$coreShape" missing.json > /dev/null
    no_shape missing.json
    grep -F 'incomplete value' failed.err
    core=missing.json; no_policy
  done < case-names
  while read -r slot; do
    query --argjson slot "$slot" 'delpaths([$slot])' expected.json > missing.json
    cue eval "$coreShape" missing.json > /dev/null
    no_shape missing.json
    grep -F 'incomplete value' failed.err
    core=missing.json; no_policy
    query --argjson slot "$slot" 'setpath($slot;42)' expected.json > invalid.json
    no_shape invalid.json
    grep -F 'conflicting values' failed.err
    core=invalid.json; no_policy
  done < slots
  query -c 'paths(arrays)' expected.json > arrays
  test "$(wc -l < arrays)" -eq 13
  while read -r array; do
    for operation in shorten extend; do
      case "$operation" in shorten) change='.[0:-1]' ;; extend) change='.+[.[0]]' ;; esac
      query --argjson array "$array" "getpath(\$array) | $change" expected.json > array.json
      query --argjson array "$array" --slurpfile value array.json 'setpath($array;$value[0])' expected.json > invalid.json
      no_shape invalid.json
      grep -E 'incompatible list lengths|not allowed' failed.err
      core=invalid.json; no_policy
    done
  done < arrays
  for extra in '.extra="x"' '.cases.extra={}' '.cases.text.extra="x"' \
    '.cases.text.args[0].extra="x"' '.cases.listSlice.parts[1].args[0].value.value.extra="x"'; do
    query "$extra" expected.json > invalid.json
    no_shape invalid.json
    grep -F 'field not allowed' failed.err
    core=invalid.json; no_policy
  done
  status=0
  env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" native-policy-package.cue "$coreShape" > native-shape.json 2> native-shape.err || status=$?
  test "$status" -eq 2 && test ! -s native-shape.json && test -s native-shape.err
  grep -Fx 'syntax: declaration separator' native-shape.err
  core=instruction-core-cases.cue
''
