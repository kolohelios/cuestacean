# Select a live Go verification oracle without allowing either pin in construction.
{ pkgs, candidateCue }:
{
  goCue = if candidateCue == null then pkgs.cue else candidateCue;
  # Append to the required verifier's original denylist without changing it.
  extraForbidden =
    if candidateCue == null then
      ""
    else
      " ${pkgs.cue.src.drvPath} ${candidateCue} ${candidateCue.drvPath} ${candidateCue.src} ${candidateCue.src.drvPath} ${candidateCue.vendor} ${candidateCue.vendor.drvPath}";
}
