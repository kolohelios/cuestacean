# Native Pratt table DATA, with the original independent source cut.
{
  pkgs,
  bootstrapRoot,
  specExporter,
}:
let
  sources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions [
      (bootstrapRoot + "/native-policy-package.cue")
      (bootstrapRoot + "/pratt-lowering-tables.cue")
    ];
  };
  artifact = pkgs.runCommand "cuestacean-native-pratt-tables" { } ''
    set -euo pipefail
    mkdir -p "$PWD/home"
    exporter=${specExporter}/bin/cuestacean-spec-export
    test -r "$exporter" && test -x "$exporter"
    case "$exporter" in /*) ;; *) exit 1 ;; esac
    for run in first second; do
      env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" \
        ${sources}/native-policy-package.cue \
        ${sources}/pratt-lowering-tables.cue > "$run.json"
      test "$(wc -c < "$run.json")" -le 65536
    done
    cmp first.json second.json
    mkdir -p "$out"
    cp first.json "$out/pratt-lowering-tables.json"
  '';
in
{
  inherit sources artifact;
  buildClosure = pkgs.closureInfo {
    rootPaths = [
      specExporter.drvPath
      artifact.drvPath
    ];
  };
}
