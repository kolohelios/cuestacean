# Install the diagnostic receipt reconciler; do not run or change Cargo here.
{ pkgs }:
let
  reconciler = pkgs.writeShellScriptBin "reconcile-exporter-census" ''
    exec ${pkgs.python3}/bin/python3 -I -B ${../reconcile-exporter-census.py} "$@"
  '';
in
pkgs.runCommand "cuestacean-exporter-census-reconciler"
  {
    meta.mainProgram = "reconcile-exporter-census";
  }
  ''
    ${pkgs.python3}/bin/python3 -I -B ${../test-reconcile-exporter-census.py} ${../reconcile-exporter-census.py}
    mkdir -p "$out/bin"
    ln -s ${reconciler}/bin/reconcile-exporter-census "$out/bin/"
  ''
