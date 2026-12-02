# Independent native binary and unary table producers; no verifier inputs.
{
  pkgs,
  bootstrapRoot,
  specExporter,
}:
let
  tableSources =
    tables:
    pkgs.lib.fileset.toSource {
      root = bootstrapRoot;
      fileset = pkgs.lib.fileset.unions [
        (bootstrapRoot + "/native-policy-package.cue")
        (bootstrapRoot + "/${tables}.cue")
      ];
    };
  buildClosure =
    artifact:
    pkgs.closureInfo {
      rootPaths = [
        specExporter.drvPath
        artifact.drvPath
      ];
    };
in
{
  binary =
    let
      sources = tableSources "instruction-binary-tables";
      artifact = pkgs.runCommand "cuestacean-native-instruction-binary-tables" { } ''
        set -euo pipefail
        mkdir -p "$PWD/home"
        exporter=${specExporter}/bin/cuestacean-spec-export
        test -f "$exporter" && test -r "$exporter" && test -x "$exporter"
        case "$exporter" in /*) ;; *) exit 1 ;; esac
        package=${sources}/native-policy-package.cue
        tables=${sources}/instruction-binary-tables.cue
        for run in first second reversed; do
          inputs=("$package" "$tables")
          if test "$run" = reversed; then inputs=("$tables" "$package"); fi
          env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "''${inputs[@]}" > "$run.json"
          test "$(wc -c < "$run.json")" -le 65536
          cmp first.json "$run.json"
        done
        mkdir -p "$out"
        cp first.json "$out/instruction-binary-tables.json"
      '';
    in
    {
      inherit sources artifact;
      buildClosure = buildClosure artifact;
    };
  unary =
    let
      sources = tableSources "instruction-unary-tables";
      artifact = pkgs.runCommand "cuestacean-native-instruction-unary-tables" { } ''
        set -euo pipefail
        mkdir -p "$PWD/home"
        exporter=${specExporter}/bin/cuestacean-spec-export
        test -r "$exporter" && test -x "$exporter"
        case "$exporter" in /*) ;; *) exit 1 ;; esac
        for run in first second; do
          env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" \
            ${sources}/native-policy-package.cue \
            ${sources}/instruction-unary-tables.cue > "$run.json"
          test "$(wc -c < "$run.json")" -le 65536
        done
        cmp first.json second.json
        mkdir -p "$out"
        cp first.json "$out/instruction-unary-tables.json"
      '';
    in
    {
      inherit sources artifact;
      buildClosure = buildClosure artifact;
    };
}
