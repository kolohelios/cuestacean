# Canonical and raw comparisons for the independent meta policy verifier.
{
  bootstrapRoot,
  nativePolicy,
  jsonExports,
}:
''
  schema=${bootstrapRoot + "/schema.cue"}
  bridge=${bootstrapRoot + "/meta-lowering-fragments.cue"}
  selector=${bootstrapRoot + "/meta-lowering.cue"}
  cp ${nativePolicy.sources}/native-policy-package.cue package.cue
  cp ${nativePolicy.sources}/meta-lowering-body.cue body.cue
  cp ${nativePolicy.sources}/meta-text-alias.cue text.cue
  cp ${nativePolicy.sources}/meta-next-rule-alias.cue next.cue
  for module in body text next; do
    native package.cue "$module.cue" > "$module.json"
    native "$module.cue" package.cue > "$module-reversed.json"
    cmp "$module.json" "$module-reversed.json"
  done
  printf '%s\n' '{"aliases":{"text":"emitValue"}}' | json > expected-text.json
  printf '%s\n' '{"aliases":{"nextRule":"emitModuleAction"}}' | json > expected-next.json
  cmp text.json expected-text.json
  cmp next.json expected-next.json
  assemble body.json text.json next.json policy.json
  compose next.json text.json aliases.json
  compose aliases.json body.json reversed.json
  cmp policy.json reversed.json
  cmp policy.json ${nativePolicy.artifact}/meta-lowering.json
  cmp policy.json ${jsonExports}/meta-lowering.json
  cue export "$schema" "$bridge" body.cue text.cue next.cue "$selector" | json > raw.json
  cmp policy.json raw.json
  cue export "$selector" next.cue text.cue body.cue "$bridge" "$schema" | json > reversed-raw.json
  cmp policy.json reversed-raw.json
  cue export "$schema" "$bridge" "$selector" policy.json | json > validated.json
  cmp policy.json validated.json
  for missing in body text next; do
    providers=()
    for module in body text next; do
      if test "$module" != "$missing"; then providers+=("$module.cue"); fi
    done
    no_export "$schema" "$bridge" "$selector" "''${providers[@]}"
    grep -F 'incomplete value' failed.err
    cue eval "$schema" "$bridge" "$selector" "''${providers[@]}" > /dev/null
    cp failed.err "$missing-missing.err"
  done
  for policy in lowering pratt-lowering unify-lowering ast-lowering scan-lowering meta-lowering; do
    generate ${jsonExports}/"$policy.json" policy.json > "$policy.rs"
    cmp "$policy.rs" ${bootstrapRoot + "/generated"}/"$policy.rs"
  done
''
