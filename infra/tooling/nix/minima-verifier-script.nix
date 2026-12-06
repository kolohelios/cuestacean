# Stage only the language-version assertion for the opt-in v0.18 verifier.
{
  pkgs,
  script,
  candidateCue ? null,
}:
if candidateCue == null then
  script
else
  let
    reviewed = ''grep -Ex 'CUE language version v0\.16\.1' "$OUT/receipts/cue-version"'';
    candidate = ''grep -Ex 'CUE language version v0\.18\.0' "$OUT/receipts/cue-version"'';
    lines = pkgs.lib.splitString "\n" (builtins.readFile script);
    name = pkgs.lib.removeSuffix ".sh" (baseNameOf script);
  in
  assert pkgs.lib.assertMsg (
    builtins.length (builtins.filter (line: line == reviewed) lines) == 1
  ) "expected exactly one reviewed Go CUE language-version assertion in ${name}";
  pkgs.writeText "${name}-v018.sh" (
    builtins.concatStringsSep "\n" (map (line: if line == reviewed then candidate else line) lines)
  )
