# Test-only round trip: native raw pairs -> scanner compiler -> cursor observations.
{
  pkgs,
  bootstrapRoot,
  probe,
  programs,
  exporter,
  scanner,
  harness,
  candidateCue ? null,
}:
let
  goCue = if candidateCue == null then pkgs.cue else candidateCue;
  cuePaths = cue: [
    cue
    cue.drvPath
    cue.src
  ];
  # Selecting a different oracle must not permit either pin in construction.
  forbiddenGo = pkgs.lib.concatMapStringsSep " " (path: "${path}") (
    cuePaths pkgs.cue
    ++ pkgs.lib.optionals (candidateCue != null) (
      cuePaths candidateCue
      ++ [
        pkgs.cue.src.drvPath
        candidateCue.src.drvPath
        candidateCue.vendor
        candidateCue.vendor.drvPath
      ]
    )
  );
  probeClosure = pkgs.closureInfo { rootPaths = [ probe.drvPath ]; };
  programRoots = map (program: program.drvPath) (builtins.attrValues programs);
  programClosure = pkgs.closureInfo { rootPaths = programRoots; };
  names = [
    "group-open"
    "list-open"
    "list-close"
    "record-open"
    "record-close"
  ];
  comparisons = pkgs.lib.concatMapStringsSep "\n" (name: ''
    cp ${bootstrapRoot + "/${name}.cue"} oracle/${name}.cue
    cmp ${programs.${name}}/${name}.json ${probe}/${name}.json
    verify ${name} ${programs.${name}}/${name}.json
    cmp ../delimiter-rust/${name}.rs ${bootstrapRoot + "/generated/${name}.rs"}
  '') names;
in
scanner.overrideAttrs (_: {
  pname =
    if candidateCue == null then
      "cuestacean-delimiter-scanner-round-trip"
    else
      "cue-v018-candidate-delimiter-scanner-round-trip";
  doCheck = true;
  postPatch = ''
    (
      set -euo pipefail
      mkdir oracle ../delimiter-rust ../delimiter-input tests "$TMPDIR/delimiter-home"
      cp ${harness} tests/delimiter_programs.rs
      for forbidden in ${forbiddenGo} ${scanner.drvPath}; do
        if grep -Fx "$forbidden" ${probeClosure}/store-paths; then
          echo "forbidden verifier dependency in raw PROGRAM probe: $forbidden" >&2; exit 1
        fi
      done
      for forbidden in ${forbiddenGo} ${scanner.drvPath} ${probe.drvPath}; do
        if grep -Fx "$forbidden" ${programClosure}/store-paths; then
          echo "forbidden dependency in delimiter PROGRAM construction: $forbidden" >&2; exit 1
        fi
      done
      cp ${bootstrapRoot + "/scanner-schema.cue"} oracle/schema.cue
      export_delimiter() {
        env -i PATH=/nonexistent HOME="$TMPDIR/delimiter-home" \
          ${exporter}/bin/cuestacean-spec-export --scanner-delimiter "$@"
      }
      generate() {
        env -i PATH=/nonexistent HOME="$TMPDIR/delimiter-home" \
          ${scanner}/bin/bootstrap-scan-codegen "$1" |
          env -i PATH=/nonexistent HOME="$TMPDIR/delimiter-home" \
            ${pkgs.rustfmt}/bin/rustfmt --edition 2024
      }
      verify() {
        local name="$1" native="$2"
        export_delimiter oracle/schema.cue "oracle/$name.cue" > repeated.json
        cmp "$native" repeated.json
        cp "$native" "../delimiter-input/$name.json"
        env -i PATH=/nonexistent HOME="$TMPDIR/delimiter-home" CUE_REGISTRY=none \
          ${goCue}/bin/cue export oracle/schema.cue "oracle/$name.cue" --out json > upstream.json
        ${pkgs.jq}/bin/jq -S . upstream.json > expected.json
        ${pkgs.jq}/bin/jq -S . "$native" > actual.json
        cmp expected.json actual.json
        generate "$native" > "../delimiter-rust/$name.rs"
        generate "$native" > repeated.rs
        cmp "../delimiter-rust/$name.rs" repeated.rs
        generate upstream.json > upstream.rs
        cmp "../delimiter-rust/$name.rs" upstream.rs
      }
      ${comparisons}
      test "$(grep -Fc '[40]' oracle/group-open.cue)" = 1
      substitute oracle/group-open.cue oracle/altered-group-open.cue --replace-fail '[40]' '[41]'
      export_delimiter oracle/schema.cue oracle/altered-group-open.cue > altered-group-open.json
      cmp altered-group-open.json ${probe}/altered-group-open.json
      verify altered-group-open altered-group-open.json
      status=0
      export_delimiter oracle/group-open.cue oracle/schema.cue > rejected.json 2> rejected.err || status=$?
      test "$status" -eq 2
      test ! -s rejected.json
      grep -q '^unsupported:' rejected.err
      if cmp -s ../delimiter-rust/group-open.rs ../delimiter-rust/altered-group-open.rs; then
        echo "altered delimiter did not change generated Rust" >&2; exit 1
      fi
    )
  '';
  checkPhase = ''
    runHook preCheck
    export CUESTACEAN_DELIMITER_PROGRAMS="$PWD/../delimiter-input"
    export CUESTACEAN_DELIMITER_RUST="$PWD/../delimiter-rust"
    cargo test --offline --locked --no-default-features --test delimiter_programs
    cargo test --offline --locked --release --no-default-features --test delimiter_programs
    runHook postCheck
  '';
  installPhase = ''
    runHook preInstall
    mkdir "$out"
    cp ../delimiter-rust/*.rs "$out/"
    cp ${probeClosure}/store-paths "$out/probe-build-paths"
    cp ${programClosure}/store-paths "$out/production-build-paths"
    printf '%s\n' ${builtins.concatStringsSep " " programRoots} > "$out/production-build-roots"
    printf '%s\n' ${probe.drvPath} ${scanner.drvPath} > "$out/build-roots"
    runHook postInstall
  '';
})
