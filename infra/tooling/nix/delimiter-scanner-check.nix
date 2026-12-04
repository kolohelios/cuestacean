# Test-only round trip: native raw pairs -> scanner compiler -> cursor observations.
{
  pkgs,
  bootstrapRoot,
  probe,
  scanner,
  harness,
}:
let
  probeClosure = pkgs.closureInfo { rootPaths = [ probe.drvPath ]; };
  names = [
    "group-open"
    "list-open"
    "list-close"
    "record-open"
    "record-close"
  ];
  comparisons = pkgs.lib.concatMapStringsSep "\n" (name: ''
    cp ${bootstrapRoot + "/${name}.cue"} oracle/${name}.cue
    verify ${name}
    cmp ../delimiter-rust/${name}.rs ${bootstrapRoot + "/generated/${name}.rs"}
  '') names;
in
scanner.overrideAttrs (_: {
  pname = "cuestacean-delimiter-scanner-round-trip";
  doCheck = true;
  postPatch = ''
    (
      set -euo pipefail
      mkdir oracle ../delimiter-rust tests "$TMPDIR/delimiter-home"
      cp ${harness} tests/delimiter_programs.rs
      for forbidden in ${pkgs.cue} ${pkgs.cue.drvPath} ${pkgs.cue.src} ${scanner.drvPath}; do
        if grep -Fx "$forbidden" ${probeClosure}/store-paths; then
          echo "forbidden verifier dependency in raw PROGRAM probe: $forbidden" >&2; exit 1
        fi
      done
      cp ${bootstrapRoot + "/scanner-schema.cue"} oracle/schema.cue
      generate() {
        env -i PATH=/nonexistent HOME="$TMPDIR/delimiter-home" \
          ${scanner}/bin/bootstrap-scan-codegen "$1" |
          env -i PATH=/nonexistent HOME="$TMPDIR/delimiter-home" \
            ${pkgs.rustfmt}/bin/rustfmt --edition 2024
      }
      verify() {
        local name="$1" native=${probe}/"$1.json"
        env -i PATH=/nonexistent HOME="$TMPDIR/delimiter-home" CUE_REGISTRY=none \
          ${pkgs.cue}/bin/cue export oracle/schema.cue "oracle/$name.cue" --out json > upstream.json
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
      verify altered-group-open
      if cmp -s ../delimiter-rust/group-open.rs ../delimiter-rust/altered-group-open.rs; then
        echo "altered delimiter did not change generated Rust" >&2; exit 1
      fi
    )
  '';
  checkPhase = ''
    runHook preCheck
    export CUESTACEAN_DELIMITER_PROGRAMS=${probe}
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
    printf '%s\n' ${probe.drvPath} ${scanner.drvPath} > "$out/build-roots"
    runHook postInstall
  '';
})
