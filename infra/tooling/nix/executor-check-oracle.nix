# Opt-in replay of the normal executor check with a different live Go oracle.
{
  pkgs,
  executor,
  goCue,
}:
executor.overrideAttrs (
  old:
  let
    isReviewedCue = input: toString input == toString pkgs.cue;
  in
  assert pkgs.lib.assertMsg (
    builtins.length (builtins.filter isReviewedCue old.nativeCheckInputs) == 1
  ) "expected one reviewed Go CUE input in the executor check";
  {
    nativeCheckInputs = map (input: if isReviewedCue input then goCue else input) old.nativeCheckInputs;
  }
)
