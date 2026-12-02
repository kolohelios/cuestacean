# Independent native module DATA; verification is separate.
{
  pkgs,
  bootstrapRoot,
  specExporter,
  nativeInstructionModuleText,
  nativeInstructionModuleControls,
}:
let
  sources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions [
      (bootstrapRoot + "/instruction-module.cue")
      (bootstrapRoot + "/instruction-module-export.cue")
    ];
  };
  artifact = pkgs.runCommand "cuestacean-native-instruction-module" { } ''
    set -euo pipefail
    mkdir -p "$PWD/home" "$out"
    exporter=${specExporter}/bin/cuestacean-spec-export
    test -f "$exporter" && test -r "$exporter" && test -x "$exporter"
    case "$exporter" in /*) ;; *) exit 1 ;; esac
    owner=${sources}/instruction-module.cue
    root=${sources}/instruction-module-export.cue
    text=${nativeInstructionModuleText}/instruction-module-text.json
    first=${nativeInstructionModuleControls}/first.json
    step=${nativeInstructionModuleControls}/step.json
    for input in "$owner" "$root" "$text" "$first" "$step"; do
      test -f "$input" && test -r "$input"
      test "$(wc -c < "$input")" -le 65536
    done
    cp "$root" adapter.cue
    chmod u+w adapter.cue
    for provider in Text First Step; do
      case "$provider" in Text) input=$text ;; First) input=$first ;; Step) input=$step ;; esac
      printf '\n#InstructionModule%s: ' "$provider" >> adapter.cue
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
    cp forward-first.json "$out/module.json"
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
