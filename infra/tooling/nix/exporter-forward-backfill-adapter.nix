# The two approved candidate-only forward Binary and Core counterfactuals.
{
  pkgs,
  priorProfile,
  candidateCue,
}:
let
  oracle = "${candidateCue}/bin/cue";
  python = "${pkgs.python3}/bin/python3";
  adapter = pkgs.writeShellScript "instruction-forward-backfill-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-forward-backfill-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} \
      ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} "$@"
  '';
  candidate = priorProfile.candidate.overrideAttrs (previous: {
    pname = "cuestacean-exporter-forward-backfill-adapter-candidate";
    CUESTACEAN_FORWARD_BACKFILL_CARGO_ADAPTER = "${adapter}";
    postPatch = previous.postPatch + ''
      sha256sum --check --strict <<'HASHES'
      4fa0e8db8e8cca3307b9a184c173b499f42e021bd4742380ce20ef75fae9711c  tests/instruction_binary_tables.rs
      5c923d70429f2bbfa534e90c92c5bbdeed518b790c203081704463bdfabee505  tests/instruction_core_cases.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-forward-backfill-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      065bf24d55515629b3200e56a0bcbc1ba47102dd4601323166231ff36f5c36f5  tests/instruction_binary_tables.rs
      fa413c5b1d60dfcaae9b46ad3908a8c1eb8ccd670f3b87ca76d58736561088e5  tests/instruction_core_cases.rs
      HASHES
    '';
    checkPhase = ''
      ${python} -I -B ${../test-instruction-forward-backfill-adapter.py} .. ${adapter} \
        ${oracle} ${pkgs.cue}/bin/cue ${../instruction-forward-backfill-cargo-adapter.py} \
        ${../binary-typed-cargo-adapter.py} ${../replay-instruction-binary-backfill.py} \
        ${../replay-instruction-core-opcodes.py}
    ''
    + previous.checkPhase;
  });
in
pkgs.runCommand "cuestacean-exporter-forward-backfill-adapter"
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
    core = "tests/instruction_core_cases.rs"
    approved = {
        "tests/instruction_binary_tables.rs": "bypass_counterfactual_backfills_select_op_but_real_consumer_stops_first",
        core: "real_backfill_and_fail_stop_shell_conditionals_without_shape_composition",
    }
    for profile, expected in original["candidate"].items():
        for target, name in approved.items():
            if expected["targets"][target][name] != "FAILED":
                raise SystemExit(f"{profile}: prior census missing approved forward backfill key")
            expected["targets"][target][name] = "ok"
            del expected["panicSites"][target][name]
            if not expected["panicSites"][target]:
                del expected["panicSites"][target]
        # The held assertion's bytes are unchanged in the patched file.
        held = "go_opcode_shape_rejections_are_separate_from_typed_selector_limit"
        if expected["panicSites"][core][held] != core + ":759:5":
            raise SystemExit(f"{profile}: held Core panic baseline changed")
        expected["panicSites"][core][held] = core + ":780:5"
        if updated[profile] != expected:
            raise SystemExit(f"{profile}: unexpected outcome or assertion site outside forward backfill")
    out.mkdir()
    (out / "census.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("Only the two approved forward backfill keys changed; the held Core assertion is unchanged")
    PY
  ''
