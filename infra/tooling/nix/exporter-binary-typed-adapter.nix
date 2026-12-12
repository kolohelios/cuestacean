# Candidate-only Binary Tables typed-boundary controls; no change to required tests.
{
  pkgs,
  priorProfile,
  candidateCue,
}:
let
  oracle = "${candidateCue}/bin/cue";
  python = "${pkgs.python3}/bin/python3";
  adapter = pkgs.writeShellScript "binary-typed-cargo-adapter" ''
    exec ${python} -I -B ${../binary-typed-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} "$@"
  '';
  candidate = priorProfile.candidate.overrideAttrs (previous: {
    pname = "cuestacean-exporter-binary-typed-adapter-candidate";
    CUESTACEAN_BINARY_TYPED_CARGO_ADAPTER = "${adapter}";
    patches = previous.patches ++ [ ../exporter-v018-binary-typed-cargo.patch ];
    prePatch = previous.prePatch + ''
      sha256sum --check --strict <<'HASHES'
      938e247f3ff748f7ae8cfb44e9c45a337f252f6b9be699a65449bd00c2bf163a  tests/instruction_binary_tables.rs
      HASHES
    '';
    postPatch = previous.postPatch + ''
      sha256sum --check --strict <<'HASHES'
      554fc96205600c4d5d1e5d23e4b6f0ed2e2a52d5328dcc89a595cf8b2de55272  tests/instruction_binary_tables.rs
      HASHES
    '';
    checkPhase = ''
      ${python} -I -B ${../test-binary-typed-cargo-adapter.py} .. ${adapter} \
        ${oracle} ${pkgs.cue}/bin/cue ${../replay-instruction-binary-backfill.py} \
        ${../replay-instruction-binary-typed.py} ${../binary-typed-cargo-adapter.py}
    ''
    + previous.checkPhase;
  });
in
pkgs.runCommand "cuestacean-exporter-binary-typed-adapter"
  {
    passthru = { inherit candidate; };
  }
  ''
    ${python} -I -B - ${../reconcile-exporter-census.py} \
      ${priorProfile}/census.json ${candidate}/lane.json "$out" <<'PY'
    import json
    import runpy
    import sys
    from pathlib import Path

    parser, baseline, overlay, out = map(Path, sys.argv[1:])
    original = json.loads(baseline.read_bytes())
    updated = json.loads(overlay.read_bytes())
    result = runpy.run_path(str(parser))["reconcile"](original["reviewed"], updated)
    target = "tests/instruction_binary_tables.rs"
    name = "go_schema_negatives_are_distinct_from_go_accepted_typed_boundary_controls"
    for profile, expected in original["candidate"].items():
        if expected["targets"][target][name] != "FAILED":
            raise SystemExit(f"{profile}: prior census missing the approved Binary Tables key")
        expected["targets"][target][name] = "ok"
        del expected["panicSites"][target][name]
        if not expected["panicSites"][target]:
            del expected["panicSites"][target]
        if updated[profile] != expected:
            raise SystemExit(f"{profile}: outcomes or panic sites changed beyond the approved Binary Tables key")
    out.mkdir()
    (out / "census.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("Only the one approved Binary Tables key changed; other instruction failures remain")
    PY
  ''
