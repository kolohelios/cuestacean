# Each instantiation has its own two-file source cut and recursive closure.
{
  pkgs,
  bootstrapRoot,
  specExporter,
  kind,
}:
let
  sources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions [
      (bootstrapRoot + "/${kind}-minimum-input.cue")
      (bootstrapRoot + "/${kind}-minimum-input-root.cue")
    ];
  };
  artifact = pkgs.runCommand "cuestacean-native-${kind}-minimum" { } ''
    set -euo pipefail
    mkdir -p "$PWD/home" "$out"
    exporter=${specExporter}/bin/cuestacean-spec-export
    test -f "$exporter" && test -r "$exporter" && test -x "$exporter"
    case "$exporter" in /*) ;; *) exit 1 ;; esac
    owner=${sources}/${kind}-minimum-input.cue
    root=${sources}/${kind}-minimum-input-root.cue
    env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$owner" "$root" > first.json
    env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$root" "$owner" > second.json
    test "$(wc -c < first.json)" -le 65536
    test "$(wc -c < second.json)" -le 65536
    cmp first.json second.json
    cp first.json "$out/${kind}-minimum.json"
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
