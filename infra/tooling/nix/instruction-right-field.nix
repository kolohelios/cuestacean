# Native instruction-right-field DATA; verification stays separate.
{
  pkgs,
  bootstrapRoot,
  specExporter,
}:
let
  sources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions [
      (bootstrapRoot + "/instruction-right-field.cue")
      (bootstrapRoot + "/instruction-right-field-export.cue")
    ];
  };
  artifact = pkgs.runCommand "cuestacean-native-instruction-right-field" { } ''
    set -euo pipefail
    mkdir -p "$PWD/home" "$out"
    exporter=${specExporter}/bin/cuestacean-spec-export
    test -f "$exporter" && test -r "$exporter" && test -x "$exporter"
    case "$exporter" in /*) ;; *) exit 1 ;; esac
    owner=${sources}/instruction-right-field.cue
    selector=${sources}/instruction-right-field-export.cue
    env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$owner" "$selector" > first.json
    env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$owner" "$selector" > repeated.json
    env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$selector" "$owner" > reversed.json
    for result in first repeated reversed; do
      test "$(wc -c < "$result.json")" -le 65536
      cmp first.json "$result.json"
    done
    cp first.json "$out/right-field.json"
  '';
  buildClosure = pkgs.closureInfo {
    rootPaths = [
      specExporter.drvPath
      artifact.drvPath
    ];
  };
in
{
  inherit sources artifact buildClosure;
}
