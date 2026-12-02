# Canonical scanner policy DATA; PROGRAM verification is separate.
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
      (bootstrapRoot + "/scan-lowering-helpers.cue")
      (bootstrapRoot + "/scan-lowering-flow.cue")
      (bootstrapRoot + "/scan-lowering-predicates.cue")
      (bootstrapRoot + "/scan-advance-policy.cue")
    ];
  };
  composition = ''
    compose() {
      test "$(wc -c < "$1")" -le 65536
      test "$(wc -c < "$2")" -le 65536
      env -i HOME="$PWD/home" PATH=/nonexistent "$jq" -s -S \
        -f ${bootstrapRoot + "/compose-policy.jq"} "$1" "$2" > "$3"
      test "$(wc -c < "$3")" -le 65536
    }
    assemble() { compose "$1" "$2" part.json; compose part.json "$3" "$4"; }
  '';
  artifact = pkgs.runCommand "cuestacean-native-scan-lowering-policy" { } ''
    set -euo pipefail
    mkdir -p "$PWD/home"
    exporter=${specExporter}/bin/cuestacean-spec-export
    jq=${pkgs.jq}/bin/jq
    for binary in "$exporter" "$jq"; do
      test -r "$binary" && test -x "$binary"
      case "$binary" in /*) ;; *) exit 1 ;; esac
    done
    ${composition}
    for run in first second; do
      for module in flow predicates advance; do
        companion=scan-lowering-helpers
        source=scan-lowering-$module
        if test "$module" = advance; then companion=native-policy-package; source=scan-advance-policy; fi
        env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" \
          ${sources}/"$companion.cue" \
          ${sources}/"$source.cue" > "$run-$module.json"
        test "$(wc -c < "$run-$module.json")" -le 65536
      done
      assemble "$run-flow.json" "$run-predicates.json" "$run-advance.json" "$run.json"
      for order in 'flow predicates advance' 'flow advance predicates' 'predicates flow advance' \
        'predicates advance flow' 'advance flow predicates' 'advance predicates flow'; do
        read -r a b c <<< "$order"
        assemble "$run-$a.json" "$run-$b.json" "$run-$c.json" left.json
        compose "$run-$b.json" "$run-$c.json" right-part.json
        compose "$run-$a.json" right-part.json right.json
        cmp "$run.json" left.json; cmp "$run.json" right.json
      done
    done
    for module in flow predicates advance; do cmp "first-$module.json" "second-$module.json"; done
    cmp first.json second.json
    mkdir -p "$out"
    cp first.json "$out/scan-lowering.json"
  '';
in
{
  inherit sources composition artifact;
  buildClosure = pkgs.closureInfo {
    rootPaths = [
      specExporter.drvPath
      artifact.drvPath
    ];
  };
}
