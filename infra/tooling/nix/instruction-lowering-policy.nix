# Canonical instruction lowering DATA; compare against Go CUE separately.
{
  pkgs,
  bootstrapRoot,
  specExporter,
  nativeInstructionOperandCases,
  nativeInstructionBinaryTables,
  nativeInstructionBinaryRuntime,
  nativeInstructionCoreCases,
  nativeInstructionUnaryTables,
  nativeInstructionModule,
}:
let
  sources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions [
      (bootstrapRoot + "/native-policy-package.cue")
      (bootstrapRoot + "/instruction-policy-group.cue")
      (bootstrapRoot + "/instruction-policy-shell.cue")
    ];
  };
  tools = ''
    bounded() {
      local file
      for file in "$@"; do
        test -f "$file" && test -r "$file" || return
        test "$(wc -c < "$file")" -le 65536 || return
      done
    }
    native_pair() {
      bounded "$1" "$2" || return
      test "$(($(wc -c < "$1") + $(wc -c < "$2")))" -le 65536 || return
      local order repeat
      local inputs
      for order in forward reverse; do
        inputs=("$1" "$2")
        if test "$order" = reverse; then inputs=("$2" "$1"); fi
        for repeat in first second; do
          env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "''${inputs[@]}" > "$3-$order-$repeat.json" || return
          bounded "$3-$order-$repeat.json" || return
          cmp "$3-forward-first.json" "$3-$order-$repeat.json" || return
        done
      done
    }
    compose() {
      test "$#" -eq 3 || return 2
      bounded "$1" "$2" || return
      test "$1" != "$3" && test "$2" != "$3" || return 2
      if test -e "$3"; then
        test ! "$1" -ef "$3" && test ! "$2" -ef "$3" || return 2
      fi
      local temporary status
      temporary=$(mktemp "$3.partial.XXXXXXXX") || return
      if env -i HOME="$PWD/home" PATH=/nonexistent "$jq" -s -S \
        -f ${bootstrapRoot + "/compose-policy.jq"} "$1" "$2" > "$temporary"; then
        status=0
        bounded "$temporary" || status=$?
        if test "$status" -eq 0; then mv "$temporary" "$3" || return; else
          rm -f "$temporary"
          return "$status"
        fi
      else
        status=$?
        rm -f "$temporary"
        return "$status"
      fi
    }
    placements() {
      bounded "$groupData" "$binaryData" "$runtimeData" || return
      cp "$package" group-adapter.cue || return
      chmod u+w group-adapter.cue || return
      printf '\n#InstructionOperandCases: ' >> group-adapter.cue || return
      cat "$groupData" >> group-adapter.cue || return
      cp "$package" shell-adapter.cue || return
      chmod u+w shell-adapter.cue || return
      printf '\n#InstructionBinaryTables: ' >> shell-adapter.cue || return
      cat "$binaryData" >> shell-adapter.cue || return
      printf '\n#InstructionBinaryRuntime: ' >> shell-adapter.cue || return
      cat "$runtimeData" >> shell-adapter.cue || return
      native_pair "$groupOwner" group-adapter.cue group || return
      native_pair "$shellOwner" shell-adapter.cue shell || return
    }
    assemble_policy() {
      compose "$coreData" "$unaryData" join-1.json || return
      compose join-1.json group-forward-first.json join-2.json || return
      compose join-2.json shell-forward-first.json join-3.json || return
      compose join-3.json "$moduleData" "$1"
    }
  '';
  artifact = pkgs.runCommand "cuestacean-native-instruction-lowering-policy" { } ''
    set -euo pipefail
    mkdir -p home "$out"
    exporter=${specExporter}/bin/cuestacean-spec-export
    jq=${pkgs.jq}/bin/jq
    for tool in "$exporter" "$jq"; do
      test -f "$tool" && test -r "$tool" && test -x "$tool"
      case "$tool" in /*) ;; *) exit 1 ;; esac
    done
    ${tools}
    package=${sources}/native-policy-package.cue
    groupOwner=${sources}/instruction-policy-group.cue
    shellOwner=${sources}/instruction-policy-shell.cue
    groupData=${nativeInstructionOperandCases}/operand-cases.json
    binaryData=${nativeInstructionBinaryTables}/instruction-binary-tables.json
    runtimeData=${nativeInstructionBinaryRuntime}/binary-runtime.json
    coreData=${nativeInstructionCoreCases}/instruction-core-cases.json
    unaryData=${nativeInstructionUnaryTables}/instruction-unary-tables.json
    moduleData=${nativeInstructionModule}/module.json
    bounded "$package" "$groupOwner" "$shellOwner" "$coreData" "$unaryData" "$moduleData"
    placements
    assemble_policy first.json
    assemble_policy second.json
    cmp first.json second.json
    cp first.json "$out/lowering.json"
  '';
  buildClosure = pkgs.closureInfo {
    rootPaths = [
      specExporter.drvPath
      artifact.drvPath
    ];
  };
in
{
  inherit
    sources
    tools
    artifact
    buildClosure
    ;
}
