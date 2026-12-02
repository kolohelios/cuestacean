# Independent native core-cases DATA; verification is separate.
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
      (bootstrapRoot + "/instruction-core-cases.cue")
    ];
  };
  artifact = pkgs.runCommand "cuestacean-native-instruction-core-cases" { } ''
    set -euo pipefail
    mkdir -p "$PWD/home" "$out"
    exporter=${specExporter}/bin/cuestacean-spec-export
    test -f "$exporter" && test -r "$exporter" && test -x "$exporter"
    case "$exporter" in /*) ;; *) exit 1 ;; esac
    package=${sources}/native-policy-package.cue
    body=${sources}/instruction-core-cases.cue
    env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$package" "$body" > first.json
    env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$package" "$body" > repeated.json
    env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$body" "$package" > reversed.json
    for result in first repeated reversed; do
      test "$(wc -c < "$result.json")" -le 65536
      cmp first.json "$result.json"
    done
    cp first.json "$out/instruction-core-cases.json"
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
