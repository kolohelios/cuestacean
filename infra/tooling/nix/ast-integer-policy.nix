# Canonical integer DATA from the original two-file tagged-policy input.
{
  pkgs,
  bootstrapRoot,
  specExporter,
}:
let
  sources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions [
      (bootstrapRoot + "/ast-integer-policy.cue")
      (bootstrapRoot + "/native-policy-package.cue")
    ];
  };
  artifact = pkgs.runCommand "cuestacean-native-ast-integer-policy" { } ''
    set -euo pipefail
    mkdir -p "$out" "$PWD/home"
    exporter=${specExporter}/bin/cuestacean-spec-export
    test -r "$exporter" && test -x "$exporter"
    for run in first second; do
      env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" \
        ${sources}/native-policy-package.cue \
        ${sources}/ast-integer-policy.cue > "$run.json"
    done
    cmp first.json second.json
    cp first.json "$out/ast-integer-policy.json"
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
