# Approved opt-in Go expectations, not a change to the required exporter tests.
{
  pkgs,
  rawCensus,
  candidateCue,
}:
let
  candidate = rawCensus.candidate.overrideAttrs (previous: {
    pname = "cuestacean-exporter-go-expectations-candidate";
    CUESTACEAN_REVIEWED_CUE = "${pkgs.cue}/bin/cue";
    CUESTACEAN_CANDIDATE_CUE = "${candidateCue}/bin/cue";
    patches = (previous.patches or [ ]) ++ [ ../exporter-v018-go-expectations.patch ];
    patchFlags = [
      "-p1"
      "--fuzz=0"
    ];
    prePatch = (previous.prePatch or "") + ''
      sha256sum --check --strict <<'HASHES'
      58ada850f5a96c40949f0f8b0817a5119beaa1344b7a284142336ab37b2d6fcb  tests/container_readiness.rs
      72d9b824e00b83af8686b40ff987552f04317f2edda47f1b39fe7f3c2dc26c1d  tests/scalar_defaults.rs
      HASHES
    '';
    postPatch = (previous.postPatch or "") + ''
      sha256sum --check --strict <<'HASHES'
      bac9469162f4cbc20d16b1fd8a017b50ad57830be1be5a3b57b8ddaefe06672e  tests/container_readiness.rs
      49312aac4c85b2740d8c2c9f2acde9792bfa491a1c0fc4e614dcdc36e1dd4b2f  tests/scalar_defaults.rs
      HASHES
    '';
  });
in
pkgs.runCommand "cuestacean-exporter-go-expectations"
  {
    passthru = { inherit candidate; };
  }
  ''
    ${pkgs.python3}/bin/python3 -I -B - ${../reconcile-exporter-census.py} \
      ${rawCensus}/census.json ${candidate}/lane.json "$out" <<'PY'
    import json
    import runpy
    import sys
    from pathlib import Path

    parser, baseline, overlay, out = map(Path, sys.argv[1:])
    original = json.loads(baseline.read_bytes())
    updated = json.loads(overlay.read_bytes())
    reconcile = runpy.run_path(str(parser))["reconcile"]
    result = reconcile(original["reviewed"], updated)
    readiness = "tests/container_readiness.rs"
    scalar = "tests/scalar_defaults.rs"
    cleared = {
        (readiness, "list_bounds_not_projected_json_determine_readiness"),
        (readiness, "structural_closedness_is_not_definition_identity"),
        (readiness, "witnesses_preserve_positions_not_just_number_of_open_containers"),
        (readiness, "productive_recursive_definitions_keep_inherited_closures"),
        (scalar, "adjacent_bottom_like_spelling_is_not_an_unmarked_top_alternative"),
    }
    prior = {(row["target"], row["test"]) for row in original["changedAssertions"]}
    if not cleared <= prior:
        raise SystemExit("raw census missing an approved assertion key")
    for profile, expected in original["candidate"].items():
        for target, name in cleared:
            expected["targets"][target][name] = "ok"
            del expected["panicSites"][target][name]
            if not expected["panicSites"][target]:
                del expected["panicSites"][target]
        if updated[profile] != expected:
            raise SystemExit(f"{profile}: outcomes or panic sites changed beyond the approved keys")
    out.mkdir()
    (out / "census.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("Only the five approved Cargo keys changed; remaining candidate failures are retained")
    PY
  ''
