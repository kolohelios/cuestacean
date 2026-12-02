# Canonical meta policy DATA, separate from raw and verifier inputs.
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
      (bootstrapRoot + "/meta-lowering-body.cue")
      (bootstrapRoot + "/meta-text-alias.cue")
      (bootstrapRoot + "/meta-next-rule-alias.cue")
    ];
  };
  artifact = pkgs.runCommand "cuestacean-native-meta-lowering-policy" { } ''
    set -euo pipefail
    mkdir -p "$PWD/home"
    exporter=${specExporter}/bin/cuestacean-spec-export
    jq=${pkgs.jq}/bin/jq
    for binary in "$exporter" "$jq"; do
      test -r "$binary" && test -x "$binary"
      case "$binary" in /*) ;; *) exit 1 ;; esac
    done
    compose() {
      test "$(wc -c < "$1")" -le 65536
      test "$(wc -c < "$2")" -le 65536
      env -i HOME="$PWD/home" PATH=/nonexistent "$jq" -s -S \
        -f ${bootstrapRoot + "/compose-policy.jq"} "$1" "$2" > "$3"
      test "$(wc -c < "$3")" -le 65536
    }
    for run in first second; do
      for module in meta-lowering-body meta-text-alias meta-next-rule-alias; do
        # Each complete two-file invocation retains its unchanged ledger.
        env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" \
          ${sources}/native-policy-package.cue \
          ${sources}/"$module.cue" > "$run-$module.json"
        test "$(wc -c < "$run-$module.json")" -le 65536
      done
      compose "$run-meta-lowering-body.json" "$run-meta-text-alias.json" "$run-part.json"
      compose "$run-part.json" "$run-meta-next-rule-alias.json" "$run.json"
      compose "$run-meta-next-rule-alias.json" "$run-meta-text-alias.json" "$run-aliases.json"
      compose "$run-aliases.json" "$run-meta-lowering-body.json" "$run-reversed.json"
      cmp "$run.json" "$run-reversed.json"
    done
    for module in meta-lowering-body meta-text-alias meta-next-rule-alias; do
      cmp "first-$module.json" "second-$module.json"
    done
    cmp first.json second.json
    mkdir -p "$out"
    cp first.json "$out/meta-lowering.json"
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
