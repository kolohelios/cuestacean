# Verifier-only comparison of the original and materialized Pratt table routes.
{
  bootstrapRoot,
  tables,
  jsonExports,
  prattNames,
}:
''
  schema=${bootstrapRoot + "/schema.cue"}
  bridge=${bootstrapRoot + "/pratt-lowering-fragments.cue"}
  selector=${bootstrapRoot + "/pratt-lowering.cue"}
  cp ${tables.sources}/*.cue .
  body=${bootstrapRoot + "/pratt-lowering-body.cue"}
  add=${bootstrapRoot + "/pratt-add-policy.cue"}
  raw() { cue export "$schema" "$bridge" "$selector" "$body" "$add" pratt-lowering-tables.cue "$@"; }
  complete() { cue export "$schema" "$bridge" "$selector" "$body" "$add" "$@"; }
  native pratt-lowering-tables.cue > tables.json
  cmp tables.json ${tables.artifact}/pratt-lowering-tables.json
  cue export native-policy-package.cue pratt-lowering-tables.cue | json > oracle-tables.json
  cmp tables.json oracle-tables.json
  raw | json > raw.json
  complete tables.json | json > complete.json
  cmp raw.json complete.json
  cmp complete.json ${jsonExports}/pratt-lowering.json
  for control in ${prattNames}; do
    generate ${jsonExports}/"$control.json" complete.json > control.rs
    cmp control.rs ${bootstrapRoot + "/generated"}/"$(basename "$control").rs"
  done
  override=${bootstrapRoot + "/tests/valid/pratt-lowering-no-increment.cue"}
  raw "$override" | json > raw-override.json
  complete tables.json "$override" | json > override.json
  cmp raw-override.json override.json
  cmp override.json ${jsonExports}/tests/valid/pratt-lowering-no-increment.json
  generate ${jsonExports}/pratt.json override.json > override.rs
  cmp override.rs ${bootstrapRoot + "/generated/pratt-no-increment.rs"}
''
