# Validate the named AST builder routes before deriving their ordered inventories.
{
  bootstrapRoot,
  regenerate,
  alternatePolicy,
}:
let
  exports = regenerate ++ alternatePolicy;
  unique =
    names:
    builtins.length names == builtins.length (builtins.attrNames (builtins.groupBy (name: name) names));
  missing = builtins.filter (
    fixture: !builtins.pathExists (bootstrapRoot + "/${fixture}.cue")
  ) exports;
in
assert regenerate != [ ] || throw "AST builder regeneration inventory is empty";
assert alternatePolicy != [ ] || throw "AST builder alternate-policy inventory is empty";
assert unique exports || throw "duplicate AST builder fixture path";
assert unique (map baseNameOf exports) || throw "duplicate AST builder fixture basename";
assert
  missing == [ ] || throw "missing AST builder fixtures: ${builtins.concatStringsSep ", " missing}";
{
  builderFixtures = regenerate;
  builderNames = builtins.concatStringsSep " " regenerate;
  builderExportFixtures = exports;
  builderExportNames = builtins.concatStringsSep " " exports;
}
