# Canonical Pratt DATA and its two-file profile overlays.
{
  pkgs,
  bootstrapRoot,
  specExporter,
  prattTableSources,
  nativePrattTables,
}:
let
  sources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions [
      (bootstrapRoot + "/native-policy-package.cue")
      (bootstrapRoot + "/pratt-lowering-body.cue")
      (bootstrapRoot + "/pratt-add-policy.cue")
    ];
  };
  composer = bootstrapRoot + "/compose-policy.jq";
  composition = ''
    compose() {
      env -i HOME="$PWD/home" PATH=/nonexistent "$jq" -s -S \
        -f ${composer} "$1" "$2" > "$3"
      test "$(wc -c < "$3")" -le 65536
    }
    assemble() {
      compose "$1" "$2" assembly.json
      compose assembly.json "$3" "$4"
    }
  '';
  artifact = pkgs.runCommand "cuestacean-native-pratt-lowering-policy" { } ''
    set -euo pipefail
    mkdir -p "$PWD/home"
    exporter=${specExporter}/bin/cuestacean-spec-export
    jq=${pkgs.jq}/bin/jq
    for binary in "$exporter" "$jq"; do
      test -r "$binary" && test -x "$binary"
      case "$binary" in /*) ;; *) exit 1 ;; esac
    done
    ${composition}
    sources=${sources}
    for source in "$sources"/*.cue ${prattTableSources}/*.cue; do
      test "$(wc -c < "$source")" -le 65536
    done
    cp ${nativePrattTables}/pratt-lowering-tables.json tables.json
    test "$(wc -c < tables.json)" -le 65536
    for run in first second; do
      for module in body add; do
        source=pratt-lowering-body
        if test "$module" = add; then source=pratt-add-policy; fi
        env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" \
          "$sources/native-policy-package.cue" "$sources/$source.cue" > "$run-$module.json"
        test "$(wc -c < "$run-$module.json")" -le 65536
      done
      cp tables.json "$run-tables.json"
      assemble "$run-body.json" "$run-add.json" "$run-tables.json" "$run.json"
      for order in 'body add tables' 'body tables add' 'add body tables' \
        'add tables body' 'tables body add' 'tables add body'; do
        read -r a b c <<< "$order"
        assemble "$run-$a.json" "$run-$b.json" "$run-$c.json" left.json
        compose "$run-$b.json" "$run-$c.json" right-1.json
        compose "$run-$a.json" right-1.json right.json
        cmp "$run.json" left.json; cmp "$run.json" right.json
      done
    done
    for module in body add; do cmp "first-$module.json" "second-$module.json"; done
    cmp first.json second.json
    mkdir -p "$out"
    cp first.json "$out/pratt-lowering.json"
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
  profile =
    profile:
    let
      owner = bootstrapRoot + "/${profile}-pratt-lowering.cue";
      profileSources = pkgs.lib.fileset.toSource {
        root = bootstrapRoot;
        fileset = pkgs.lib.fileset.unions [
          (bootstrapRoot + "/native-policy-package.cue")
          owner
        ];
      };
    in
    pkgs.runCommand "cuestacean-native-${profile}-pratt-lowering" { } ''
      set -euo pipefail
      mkdir -p "$PWD/home" "$out"
      for run in first second; do
        env -i HOME="$PWD/home" PATH=/nonexistent ${specExporter}/bin/cuestacean-spec-export \
          ${profileSources}/native-policy-package.cue ${profileSources}/${profile}-pratt-lowering.cue > "$run-module.json"
        env -i HOME="$PWD/home" PATH=/nonexistent ${pkgs.jq}/bin/jq -e '
          keys == ["cases"] and (.cases | type == "object" and length > 0 and
            all(.[]; type == "object" and keys == ["op", "value"] and
              .op == "text" and (.value | type == "string")))
        ' "$run-module.json" >/dev/null
        env -i HOME="$PWD/home" PATH=/nonexistent ${pkgs.jq}/bin/jq --indent 4 -s -S \
          -f ${composer} \
          ${artifact}/pratt-lowering.json "$run-module.json" > "$run.json"
        test "$(wc -c < "$run.json")" -le 65536
      done
      cmp first-module.json second-module.json
      cmp first.json second.json
      cp first.json "$out/${profile}-pratt-lowering.json"
    '';
}
