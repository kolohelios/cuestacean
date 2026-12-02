# Canonical unifier DATA from the five native modules; not PROGRAM verification.
{
  pkgs,
  bootstrapRoot,
  specExporter,
}:
let
  sources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions (
      map (name: bootstrapRoot + "/${name}.cue") [
        "native-policy-package"
        "unify-lowering-helpers"
        "unify-lowering-values"
        "unify-lowering-control"
        "unify-difference-policy"
        "unify-divide-policy"
        "unify-same-policy"
      ]
    );
  };
  composition = ''
    compose() {
      test "$1" != "$3" && test "$2" != "$3"
      test "$(wc -c < "$1")" -le 65536
      test "$(wc -c < "$2")" -le 65536
      env -i HOME="$PWD/home" PATH=/nonexistent "$jq" -s -S \
        -f ${bootstrapRoot + "/compose-policy.jq"} "$1" "$2" > "$3"
      test "$(wc -c < "$3")" -le 65536
    }
    assemble() {
      compose "$1" "$2" assemble-1.json
      compose assemble-1.json "$3" assemble-2.json
      compose assemble-2.json "$4" assemble-3.json
      compose assemble-3.json "$5" "$6"
    }
  '';
  artifact = pkgs.runCommand "cuestacean-native-unify-lowering-policy" { } ''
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
    for source in "$sources"/*.cue; do test "$(wc -c < "$source")" -le 65536; done
    for run in first second; do
      for module in values control difference divide same; do
        companion=native-policy-package; source=unify-$module-policy
        case "$module" in values|control) companion=unify-lowering-helpers; source=unify-lowering-$module ;; esac
        env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" \
          "$sources/$companion.cue" "$sources/$source.cue" > "$run-$module.json"
        test "$(wc -c < "$run-$module.json")" -le 65536
      done
      assemble "$run-values.json" "$run-control.json" "$run-difference.json" "$run-divide.json" "$run-same.json" "$run.json"
      env -i HOME="$PWD/home" PATH=/nonexistent "$jq" -nr '
        def permutations: if length == 0 then [] else .[] as $x | [.[] | select(. != $x)] | permutations | [$x] + . end;
        ["values","control","difference","divide","same"] | permutations | join(" ")' > orders
      test "$(wc -l < orders)" -eq 120
      while read -r a b c d e; do
        assemble "$run-$a.json" "$run-$b.json" "$run-$c.json" "$run-$d.json" "$run-$e.json" left.json
        compose "$run-$d.json" "$run-$e.json" right-1.json
        compose "$run-$c.json" right-1.json right-2.json
        compose "$run-$b.json" right-2.json right-3.json
        compose "$run-$a.json" right-3.json right.json
        cmp "$run.json" left.json; cmp "$run.json" right.json
      done < orders
    done
    for module in values control difference divide same; do cmp "first-$module.json" "second-$module.json"; done
    cmp first.json second.json
    mkdir -p "$out"
    cp first.json "$out/unify-lowering.json"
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
