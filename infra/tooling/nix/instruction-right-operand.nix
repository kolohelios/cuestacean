# Native instruction-right-operand DATA; verification stays separate.
{
  pkgs,
  bootstrapRoot,
  specExporter,
  nativeInstructionRightField,
}:
let
  sources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions [
      (bootstrapRoot + "/instruction-right-operand.cue")
      (bootstrapRoot + "/instruction-right-operand-export.cue")
    ];
  };
  artifact = pkgs.runCommand "cuestacean-native-instruction-right-operand" { } ''
    set -euo pipefail
    mkdir -p "$PWD/home" "$out"
    exporter=${specExporter}/bin/cuestacean-spec-export
    test -f "$exporter" && test -r "$exporter" && test -x "$exporter"
    case "$exporter" in /*) ;; *) exit 1 ;; esac
    owner=${sources}/instruction-right-operand.cue
    root=${sources}/instruction-right-operand-export.cue
    right=${nativeInstructionRightField}/right-field.json
    for input in "$owner" "$root" "$right"; do test "$(wc -c < "$input")" -le 65536; done
    cp "$root" adapter.cue
    chmod u+w adapter.cue
    printf '\n#InstructionRightField: ' >> adapter.cue
    cat "$right" >> adapter.cue
    test "$(wc -c < adapter.cue)" -le 65536
    env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$owner" adapter.cue > first.json
    env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" adapter.cue "$owner" > reversed.json
    env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$owner" adapter.cue > repeated.json
    for result in first reversed repeated; do
      test "$(wc -c < "$result.json")" -le 65536
      cmp first.json "$result.json"
    done
    cp first.json "$out/right-operand.json"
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
