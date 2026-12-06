# Original two-file native export and its independent verification.
{
  pkgs,
  bootstrapRoot,
  specExporter,
}:
let
  atomSources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions [
      (bootstrapRoot + "/ast-schema.cue")
      (bootstrapRoot + "/ast-atom.cue")
    ];
  };
  nativeAtom = pkgs.runCommand "cuestacean-native-ast-atom" { } ''
    mkdir -p "$out"
    env -i PATH=/nonexistent ${specExporter}/bin/cuestacean-spec-export \
      ${atomSources}/ast-schema.cue ${atomSources}/ast-atom.cue > "$out/ast-atom.json"
  '';
  nativeBuildClosure = pkgs.closureInfo {
    # .drv roots include build dependencies, not just output references.
    rootPaths = [
      specExporter.drvPath
      nativeAtom.drvPath
    ];
  };
in
{
  inherit nativeAtom;
  verify =
    {
      jsonExports,
      executor,
      defaultObserver,
      defaultTrace,
      astIntegerPolicySources,
      candidateCue ? null,
    }:
    let
      inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
      name =
        if candidateCue == null then
          "cuestacean-native-export-verification"
        else
          "cue-v018-candidate-spec-closure";
      # The Nixpkgs pin exposes its vendor tree as goModules.
      reviewedCuePaths =
        if candidateCue == null then
          ""
        else
          " ${pkgs.cue} ${pkgs.cue.goModules} ${pkgs.cue.goModules.drvPath}";
    in
    pkgs.runCommand name
      {
        nativeBuildInputs = [
          goCue
          pkgs.jq
          pkgs.rustfmt
        ];
      }
      ''
        set -euo pipefail
        for forbidden in ${pkgs.cue.drvPath} ${pkgs.cue.src}${extraForbidden}${reviewedCuePaths} ${jsonExports.drvPath} ${executor.drvPath} ${defaultObserver.drvPath} ${defaultTrace.drvPath}; do
          if grep -Fx "$forbidden" ${nativeBuildClosure}/store-paths; then
            echo "forbidden bootstrap dependency: $forbidden" >&2; exit 1
          fi
        done
        cue export ${atomSources}/ast-schema.cue ${atomSources}/ast-atom.cue --out json | jq -S . > expected
        cmp expected ${nativeAtom}/ast-atom.json
        env -i PATH=/nonexistent ${specExporter}/bin/cuestacean-spec-export \
          ${atomSources}/ast-schema.cue ${atomSources}/ast-atom.cue > repeated
        cmp repeated ${nativeAtom}/ast-atom.json
        ${executor}/bin/bootstrap-ast-codegen ${nativeAtom}/ast-atom.json \
          | rustfmt --edition 2024 > actual.rs
        cmp actual.rs ${bootstrapRoot + "/generated/ast-atom.rs"}
        # Test-only raw fragment/answers: none feed specExporter/nativeAtom.
        # Produce with the minimal production binary BEFORE oracle comparison.
        tagged="$PWD/tagged"
        mkdir -p "$tagged/home"
        cp ${astIntegerPolicySources}/ast-integer-policy.cue "$tagged/program.cue"
        test -r ${specExporter}/bin/cuestacean-spec-export
        test -x ${specExporter}/bin/cuestacean-spec-export
        for name in default text incomplete; do
          case "$name" in
            default) context='{}' ;;
            text) context='{cases:{integer:{op:"text",value:"x"}}}' ;;
            incomplete) context='{cases:{integer:{op:"text"}}}' ;;
          esac
          printf 'package bootstrap\n%s\n' "$context" > "$tagged/schema.cue"
          if [ "$name" = incomplete ]; then
            if env -i HOME="$tagged/home" PATH=/nonexistent ${specExporter}/bin/cuestacean-spec-export \
              "$tagged/schema.cue" "$tagged/program.cue" > "$tagged/$name.json" 2> "$tagged/$name.err"; then
              echo "incomplete tagged branch unexpectedly exported" >&2; exit 1
            fi
            test ! -s "$tagged/$name.json"
            grep -F 'incomplete export demand' "$tagged/$name.err"
            if env -i HOME="$tagged/home" PATH=/nonexistent ${goCue}/bin/cue export \
              "$tagged/schema.cue" "$tagged/program.cue" > "$tagged/oracle.json" 2> "$tagged/oracle.err"; then
              echo "incomplete oracle unexpectedly exported" >&2; exit 1
            fi
            test ! -s "$tagged/oracle.json"
            env -i HOME="$tagged/home" PATH=/nonexistent ${goCue}/bin/cue eval \
              "$tagged/schema.cue" "$tagged/program.cue" > /dev/null
          else
            env -i HOME="$tagged/home" PATH=/nonexistent ${specExporter}/bin/cuestacean-spec-export \
              "$tagged/schema.cue" "$tagged/program.cue" > "$tagged/$name.json"
            env -i HOME="$tagged/home" PATH=/nonexistent ${specExporter}/bin/cuestacean-spec-export \
              "$tagged/program.cue" "$tagged/schema.cue" > "$tagged/repeated.json"
            cmp "$tagged/repeated.json" "$tagged/$name.json"
            case "$name" in
              default) answer='{"cases":{"integer":{"op":"concat","parts":[{"op":"text","value":"Value::from("},{"op":"signed","field":"value"},{"op":"text","value":"i64)"}]}}}' ;;
              text) answer='{"cases":{"integer":{"op":"text","value":"x"}}}' ;;
            esac
            printf '%s\n' "$answer" | jq -S . > "$tagged/expected.json"
            cmp "$tagged/expected.json" "$tagged/$name.json"
            env -i HOME="$tagged/home" PATH=/nonexistent ${goCue}/bin/cue export \
              "$tagged/schema.cue" "$tagged/program.cue" | jq -S . > "$tagged/oracle.json"
            cmp "$tagged/oracle.json" "$tagged/$name.json"
          fi
        done
        mkdir -p "$out"
        cp "$tagged/default.json" "$tagged/text.json" "$tagged/incomplete.err" "$out/"
        cp ${nativeBuildClosure}/store-paths "$out/native-build-paths"
        cp ${nativeBuildClosure}/registration "$out/native-build-registration"
        printf '%s\n' ${specExporter.drvPath} ${nativeAtom.drvPath} > "$out/native-build-roots"
        cp actual.rs "$out/ast-atom.rs"
      '';
}
