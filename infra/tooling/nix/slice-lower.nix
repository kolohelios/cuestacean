# Native DATA for the canonical slice lower default; PROGRAM checks are separate.
{
  pkgs,
  bootstrapRoot,
  specExporter,
}:
let
  sources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions [
      (bootstrapRoot + "/slice-lower-default.cue")
      (bootstrapRoot + "/slice-lower-default-root.cue")
    ];
  };
  artifact = pkgs.runCommand "cuestacean-native-slice-lower" { } ''
    set -euo pipefail
    mkdir -p "$PWD/home" "$out"
    exporter=${specExporter}/bin/cuestacean-spec-export
    test -f "$exporter" && test -r "$exporter" && test -x "$exporter"
    case "$exporter" in /*) ;; *) exit 1 ;; esac
    owner=${sources}/slice-lower-default.cue
    root=${sources}/slice-lower-default-root.cue
    env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$owner" "$root" > first.json
    env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$root" "$owner" > second.json
    test "$(wc -c < first.json)" -le 65536
    test "$(wc -c < second.json)" -le 65536
    cmp first.json second.json
    cp first.json "$out/slice-lower.json"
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
