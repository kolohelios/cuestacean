# Canonical AST policy DATA; raw and verifier paths remain separate.
{
  pkgs,
  bootstrapRoot,
  specExporter,
  integerPolicy,
}:
let
  sources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions [
      (bootstrapRoot + "/native-policy-package.cue")
      (bootstrapRoot + "/ast-lowering-body.cue")
    ];
  };
  composer = bootstrapRoot + "/compose-policy.jq";
  artifact = pkgs.runCommand "cuestacean-native-ast-lowering-policy" { } ''
    set -euo pipefail
    mkdir -p "$PWD/home"
    exporter=${specExporter}/bin/cuestacean-spec-export
    jq=${pkgs.jq}/bin/jq
    for binary in "$exporter" "$jq"; do
      test -r "$binary" && test -x "$binary"
      case "$binary" in /*) ;; *) exit 1 ;; esac
    done
    integer=${integerPolicy}/ast-integer-policy.json
    test "$(wc -c < "$integer")" -le 65536
    for run in first second; do
      # Each whole export retains its own unchanged native invocation ledger.
      env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" \
        ${sources}/native-policy-package.cue \
        ${sources}/ast-lowering-body.cue > "$run-body.json"
      test "$(wc -c < "$run-body.json")" -le 65536
      env -i HOME="$PWD/home" PATH=/nonexistent "$jq" -s -S \
        -f ${composer} "$run-body.json" "$integer" > "$run.json"
      env -i HOME="$PWD/home" PATH=/nonexistent "$jq" -s -S \
        -f ${composer} "$integer" "$run-body.json" > "$run-reversed.json"
      test "$(wc -c < "$run.json")" -le 65536
      test "$(wc -c < "$run-reversed.json")" -le 65536
      cmp "$run.json" "$run-reversed.json"
    done
    cmp first-body.json second-body.json
    cmp first.json second.json
    mkdir -p "$out"
    cp first.json "$out/ast-lowering.json"
  '';
in
{
  inherit sources artifact;
  buildClosure = pkgs.closureInfo {
    rootPaths = [
      specExporter.drvPath
      integerPolicy.drvPath
      artifact.drvPath
    ];
  };
}
