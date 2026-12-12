# Approved candidate-only Binary and Core source-effect exports.
{
  pkgs,
  priorProfile,
  candidateCue,
  bootstrapRoot,
}:
let
  oracle = "${candidateCue}/bin/cue";
  python = "${pkgs.python3}/bin/python3";
  adapter = pkgs.writeShellScript "instruction-native-effects-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-native-effects-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} ${bootstrapRoot + "/instruction-core-cases.cue"} \
      ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} ${../instruction-live-effects-cargo-adapter.py} \
      ${../replay-instruction-binary-backfill.py} ${../replay-instruction-core-opcodes.py} \
      ${../replay-instruction-core-effects.py} "$@"
  '';
  candidate = priorProfile.candidate.overrideAttrs (previous: {
    pname = "cuestacean-exporter-native-effects-adapter-candidate";
    CUESTACEAN_NATIVE_EFFECTS_CARGO_ADAPTER = "${adapter}";
    # The Binary source already has the typed adapter. Verify that overlay
    # first, then apply this patch without fuzz to its exact resulting bytes.
    postPatch = previous.postPatch + ''
      sha256sum --check --strict <<'HASHES'
      554fc96205600c4d5d1e5d23e4b6f0ed2e2a52d5328dcc89a595cf8b2de55272  tests/instruction_binary_tables.rs
      b16b39df2903bcd2bfec561b87ee699f46f433bf0c4f9971baea0d08e84f8894  tests/instruction_core_cases.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-native-effects-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      ad23b262168b11337055697e637e94a6083f83545d608c57cdc61c4071956ce9  tests/instruction_binary_tables.rs
      37aa478000e8c50474eee3d1e8528ee7c23d85b8e32b5ecaddc36622bb4b5cf5  tests/instruction_core_cases.rs
      HASHES
    '';
    checkPhase = ''
      ${python} -I -B ${../test-instruction-native-effects-adapter.py} .. ${adapter} \
        ${oracle} ${pkgs.cue}/bin/cue ${../instruction-native-effects-cargo-adapter.py} \
        ${../binary-typed-cargo-adapter.py} ${../instruction-live-effects-cargo-adapter.py}
    ''
    + previous.checkPhase;
  });
in
pkgs.runCommand "cuestacean-exporter-native-effects-adapter" { passthru = { inherit candidate; }; }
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
    approved = {
        "tests/instruction_binary_tables.rs": "arbitrary_keys_methods_affixes_and_actual_source_swaps_predict_complete_data",
        "tests/instruction_core_cases.rs": "four_helper_source_effects_reach_complete_native_and_raw_policies",
    }
    for profile, expected in original["candidate"].items():
        for target, name in approved.items():
            if expected["targets"][target][name] != "FAILED":
                raise SystemExit(f"{profile}: prior census missing approved native-effects key")
            expected["targets"][target][name] = "ok"
            del expected["panicSites"][target][name]
            if not expected["panicSites"][target]:
                del expected["panicSites"][target]
        # Same held assertion (byte-identical source span), moved down by the
        # test-only dispatcher. The committed tests are not relocated.
        core = "tests/instruction_core_cases.rs"
        held = "go_opcode_shape_rejections_are_separate_from_typed_selector_limit"
        if expected["panicSites"][core][held] != core + ":689:5":
            raise SystemExit(f"{profile}: held Core panic baseline changed")
        expected["panicSites"][core][held] = core + ":722:5"
        if updated[profile] != expected:
            raise SystemExit(f"{profile}: outcomes or panic sites changed beyond approved native effects")
    out.mkdir()
    (out / "census.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("Only the two approved native-effects keys changed; one held panic moved without changing its assertion; other failures remain")
    PY
  ''
