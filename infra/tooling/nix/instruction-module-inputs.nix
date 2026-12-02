# Native text and control inputs with independent source sets and closures.
{
  pkgs,
  bootstrapRoot,
  specExporter,
}:
{
  text =
    let
      sources = pkgs.lib.fileset.toSource {
        root = bootstrapRoot;
        fileset = pkgs.lib.fileset.unions [
          (bootstrapRoot + "/instruction-module-text.cue")
          (bootstrapRoot + "/instruction-module-text-export.cue")
        ];
      };
      artifact = pkgs.runCommand "cuestacean-native-instruction-module-text" { } ''
        set -euo pipefail
        mkdir -p "$PWD/home"
        exporter=${specExporter}/bin/cuestacean-spec-export
        test -f "$exporter" && test -r "$exporter" && test -x "$exporter"
        case "$exporter" in /*) ;; *) exit 1 ;; esac
        helper=${sources}/instruction-module-text.cue
        selector=${sources}/instruction-module-text-export.cue
        env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$helper" "$selector" > first.json
        env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$selector" "$helper" > second.json
        for run in first second; do test "$(wc -c < "$run.json")" -le 65536; done
        cmp first.json second.json
        mkdir -p "$out"
        cp first.json "$out/instruction-module-text.json"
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
    };
  controls =
    let
      sources = pkgs.lib.fileset.toSource {
        root = bootstrapRoot;
        fileset = pkgs.lib.fileset.unions [
          (bootstrapRoot + "/instruction-module-first.cue")
          (bootstrapRoot + "/instruction-module-first-export.cue")
          (bootstrapRoot + "/instruction-module-step.cue")
          (bootstrapRoot + "/instruction-module-step-export.cue")
        ];
      };
      artifact = pkgs.runCommand "cuestacean-native-instruction-module-controls" { } ''
        set -euo pipefail
        mkdir -p "$PWD/home" "$out"
        exporter=${specExporter}/bin/cuestacean-spec-export
        test -f "$exporter" && test -r "$exporter" && test -x "$exporter"
        case "$exporter" in /*) ;; *) exit 1 ;; esac
        # Two independent two-file invocations, never a combined preference group.
        for kind in first step; do
          owner=${sources}/instruction-module-"$kind.cue"
          selector=${sources}/instruction-module-"$kind-export.cue"
          env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$owner" "$selector" > "$kind.json"
          env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$selector" "$owner" > repeated.json
          test "$(wc -c < "$kind.json")" -le 65536
          test "$(wc -c < repeated.json)" -le 65536
          cmp "$kind.json" repeated.json
          cp "$kind.json" "$out/$kind.json"
        done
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
    };
}
