# Only the approved live/selected Module cursor comparisons.
{
  pkgs,
  priorProfile,
  candidateCue,
}:
let
  oracle = "${candidateCue}/bin/cue";
  python = "${pkgs.python3}/bin/python3";
  adapter = pkgs.writeShellScript "instruction-cursor-selection-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-cursor-selection-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} \
      ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} "$@"
  '';
  candidate = priorProfile.candidate.overrideAttrs (previous: {
    pname = "cuestacean-exporter-cursor-selection-adapter-candidate";
    CUESTACEAN_CURSOR_SELECTION_CARGO_ADAPTER = "${adapter}";
    postPatch = previous.postPatch + ''
      sha256sum --check --strict <<'HASHES'
      d5b65d7c2c5c79e15f5acb815cef004945438c1982d92847351806037199989c  tests/instruction_module_controls.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-cursor-selection-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      b601fe075149b749e4fd5312bd25355e67df259e21b5c2e8e7b2c60e50ffec46  tests/instruction_module_controls.rs
      HASHES
    '';
    checkPhase = ''
      ${python} -I -B ${../test-instruction-cursor-selection-adapter.py} .. ${adapter} \
        ${oracle} ${pkgs.cue}/bin/cue ${../instruction-cursor-selection-cargo-adapter.py} \
        ${../binary-typed-cargo-adapter.py}
    ''
    + previous.checkPhase;
  });
in
pkgs.runCommand "cuestacean-exporter-cursor-selection-adapter"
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
    target = "tests/instruction_module_controls.rs"
    approved = "four_independent_raw_cursor_states_and_materialized_canonical_are_not_late_refinement_inputs"
    held = "both_helpers_and_op_slots_are_required_and_schema_negatives_publish_no_json"
    for profile, expected in original["candidate"].items():
        sites = expected["panicSites"][target]
        if expected["targets"][target][approved] != "FAILED" or sites != {approved: target + ":307:5", held: target + ":505:13"}:
            raise SystemExit(f"{profile}: prior census lost an exact Module Controls assertion site")
        expected["targets"][target][approved] = "ok"
        del sites[approved]
        # The missing-owner inspection is byte-identical after the patch.
        sites[held] = target + ":570:13"
        if updated[profile] != expected:
            raise SystemExit(f"{profile}: unexpected outcome or assertion site outside cursor selection")
    out.mkdir()
    (out / "census.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("Only the approved Module Controls selection test cleared; the held assertion is unchanged")
    PY
  ''
