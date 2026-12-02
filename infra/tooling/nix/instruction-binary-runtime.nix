# Independent native binary-runtime DATA; verification is separate.
{
  pkgs,
  bootstrapRoot,
  specExporter,
  nativeInstructionBinaryTables,
  nativeInstructionOperandCases,
  nativeInstructionRightOperand,
}:
let
  sources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions [
      (bootstrapRoot + "/instruction-binary-runtime.cue")
      (bootstrapRoot + "/instruction-binary-runtime-export.cue")
    ];
  };
  artifact = pkgs.runCommand "cuestacean-native-instruction-binary-runtime" { } ''
    set -euo pipefail
    mkdir -p "$PWD/home" "$out"
    exporter=${specExporter}/bin/cuestacean-spec-export
    test -f "$exporter" && test -r "$exporter" && test -x "$exporter"
    case "$exporter" in /*) ;; *) exit 1 ;; esac
    owner=${sources}/instruction-binary-runtime.cue
    root=${sources}/instruction-binary-runtime-export.cue
    binary=${nativeInstructionBinaryTables}/instruction-binary-tables.json
    group=${nativeInstructionOperandCases}/operand-cases.json
    operand=${nativeInstructionRightOperand}/right-operand.json
    for input in "$owner" "$root" "$binary" "$group" "$operand"; do
      test "$(wc -c < "$input")" -le 65536
    done
    cp "$root" adapter.cue
    chmod u+w adapter.cue
    for provider in BinaryTables OperandCases RightOperand; do
      case "$provider" in
        BinaryTables) input=$binary ;;
        OperandCases) input=$group ;;
        RightOperand) input=$operand ;;
      esac
      printf '\n#Instruction%s: ' "$provider" >> adapter.cue
      cat "$input" >> adapter.cue
    done
    test "$(wc -c < adapter.cue)" -le 65536
    test "$(($(wc -c < "$owner") + $(wc -c < adapter.cue)))" -le 65536
    for order in forward reverse; do
      for repeat in first second; do
        inputs=("$owner" adapter.cue)
        if test "$order" = reverse; then inputs=(adapter.cue "$owner"); fi
        env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "''${inputs[@]}" > "$order-$repeat.json"
        test "$(wc -c < "$order-$repeat.json")" -le 65536
        cmp forward-first.json "$order-$repeat.json"
      done
    done
    cp forward-first.json "$out/binary-runtime.json"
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
