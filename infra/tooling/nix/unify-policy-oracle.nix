# Raw Go CUE comparisons; this module is used only by the verifier.
{
  pkgs,
  bootstrapRoot,
  jsonExports,
  nativePolicy,
  unifyNames,
}:
let
  overrides = pkgs.lib.fileset.toSource {
    root = bootstrapRoot + "/tests/valid";
    fileset = pkgs.lib.fileset.unions [
      (bootstrapRoot + "/tests/valid/unify-lowering-permissive.cue")
      (bootstrapRoot + "/tests/valid/integer-kernel-alternate.cue")
      (bootstrapRoot + "/tests/valid/division-kernel-alternate.cue")
    ];
  };
in
{
  inherit overrides;
  compare = ''
    schema=${bootstrapRoot + "/schema.cue"}
    bridge=${bootstrapRoot + "/unify-lowering-fragments.cue"}
    selector=${bootstrapRoot + "/unify-lowering.cue"}
    cp ${nativePolicy.sources}/*.cue .
    owners=(unify-lowering-helpers.cue unify-lowering-values.cue unify-lowering-control.cue
      unify-difference-policy.cue unify-divide-policy.cue unify-same-policy.cue)
    raw() { cue export "$schema" "$bridge" "$selector" "''${owners[@]}" "$@"; }
    raw | json > raw.json
    cmp raw.json ${nativePolicy.artifact}/unify-lowering.json
    cmp raw.json ${jsonExports}/unify-lowering.json
    cue export "$schema" "$bridge" "$selector" raw.json | json > validated.json
    cmp raw.json validated.json
    for control in ${unifyNames}; do
      generate ${jsonExports}/"$control.json" raw.json > control.rs
      cmp control.rs ${bootstrapRoot + "/generated"}/"$(basename "$control").rs"
    done
    for pair in 'unify-lowering-permissive unify-equality-probe unify-permissive-bool' \
      'integer-kernel-alternate difference-control difference-as-product' \
      'division-kernel-alternate divide-control divide-as-quotient'; do
      read -r policy control golden <<< "$pair"
      raw ${overrides}/"$policy.cue" | json > override.json
      cmp override.json ${jsonExports}/tests/valid/"$policy.json"
      if test "$control" = unify-equality-probe; then control=tests/valid/$control; fi
      generate ${jsonExports}/"$control.json" override.json > override.rs
      cmp override.rs ${bootstrapRoot + "/generated"}/"$golden.rs"
    done
  '';
}
