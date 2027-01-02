# Approved candidate-only Unary replacement phases.
{
  pkgs,
  priorProfile,
  candidateCue,
}:
let
  oracle = "${candidateCue}/bin/cue";
  python = "${pkgs.python3}/bin/python3";
  registry = ../exporter-v018-unary-replacement-fixtures.tsv;
  adapter = pkgs.writeShellScript "instruction-unary-replacement-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-unary-replacement-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} ${registry} \
      ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} \
      ${../replay-instruction-unary-replacement.py} "$@"
  '';
  candidate = priorProfile.candidate.overrideAttrs (previous: {
    pname = "cuestacean-exporter-unary-replacement-adapter-candidate";
    CUESTACEAN_UNARY_REPLACEMENT_CARGO_ADAPTER = "${adapter}";
    postPatch = previous.postPatch + ''
      sha256sum --check --strict <<'HASHES'
      398181b008ecd227f7d71d7799b658068a716149e29e5df437e755c01933b49a  tests/instruction_unary_tables.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-unary-replacement-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      131c9062116067b7e9dde8c96aabefb48ba9ce27d11eff2bd76168ea3a8de1f2  tests/instruction_unary_tables.rs
      HASHES
    '';
    checkPhase = ''
      ${python} -I -B ${../test-instruction-unary-replacement-adapter.py} .. ${adapter} \
        ${oracle} ${pkgs.cue}/bin/cue ${../instruction-unary-replacement-cargo-adapter.py} \
        ${../binary-typed-cargo-adapter.py} ${../replay-instruction-unary-replacement.py}
    ''
    + previous.checkPhase;
  });
in
pkgs.runCommand "cuestacean-exporter-unary-replacement-adapter"
  { passthru = { inherit candidate; }; }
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
    target = "tests/instruction_unary_tables.rs"
    name = "replacement_bridge_retains_live_go_policy_contexts_and_requires_all_eleven_slots"
    for profile, expected in original["candidate"].items():
        if expected["targets"][target][name] != "FAILED":
            raise SystemExit(f"{profile}: prior census missing approved Unary replacement key")
        expected["targets"][target][name] = "ok"
        del expected["panicSites"][target][name]
        if not expected["panicSites"][target]:
            del expected["panicSites"][target]
        if updated[profile] != expected:
            raise SystemExit(f"{profile}: outcomes or panic sites changed beyond approved Unary replacement")
    out.mkdir()
    (out / "census.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("Only the approved Unary replacement key changed; other failures remain")
    PY
  ''
