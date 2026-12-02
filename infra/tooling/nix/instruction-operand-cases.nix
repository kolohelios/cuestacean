# Independent native operand-cases DATA; verification is separate.
{
  pkgs,
  bootstrapRoot,
  specExporter,
  nativeInstructionRightOperand,
}:
let
  sources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions [
      (bootstrapRoot + "/instruction-operand-cases.cue")
      (bootstrapRoot + "/instruction-operand-cases-export.cue")
    ];
  };
  artifact = pkgs.runCommand "cuestacean-native-instruction-operand-cases" { } ''
    set -euo pipefail
    mkdir -p "$PWD/home" "$out"
    exporter=${specExporter}/bin/cuestacean-spec-export
    test -f "$exporter" && test -r "$exporter" && test -x "$exporter"
    case "$exporter" in /*) ;; *) exit 1 ;; esac
    owner=${sources}/instruction-operand-cases.cue
    root=${sources}/instruction-operand-cases-export.cue
    operand=${nativeInstructionRightOperand}/right-operand.json
    for input in "$owner" "$root" "$operand"; do test "$(wc -c < "$input")" -le 65536; done
    cp "$root" adapter.cue
    chmod u+w adapter.cue
    printf '\n#InstructionRightOperand: ' >> adapter.cue
    cat "$operand" >> adapter.cue
    test "$(wc -c < adapter.cue)" -le 65536
    for order in forward reverse; do
      for repeat in first second; do
        inputs=("$owner" adapter.cue)
        if test "$order" = reverse; then inputs=(adapter.cue "$owner"); fi
        env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "''${inputs[@]}" > "$order-$repeat.json"
        test "$(wc -c < "$order-$repeat.json")" -le 65536
        cmp forward-first.json "$order-$repeat.json"
      done
    done
    cp forward-first.json "$out/operand-cases.json"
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
