# Approved candidate-only Binary and Core five-context import exports.
{
  pkgs,
  priorProfile,
  candidateCue,
}:
let
  oracle = "${candidateCue}/bin/cue";
  python = "${pkgs.python3}/bin/python3";
  adapter = pkgs.writeShellScript "instruction-import-contexts-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-import-contexts-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} ${../binary-typed-cargo-adapter.py} \
      ${../pratt-cargo-adapter.py} "$@"
  '';
  candidate = priorProfile.candidate.overrideAttrs (previous: {
    pname = "cuestacean-exporter-import-contexts-adapter-candidate";
    CUESTACEAN_IMPORT_CONTEXTS_CARGO_ADAPTER = "${adapter}";
    # Append after the verified typed and native-effects patches.
    postPatch = previous.postPatch + ''
      sha256sum --check --strict <<'HASHES'
      ad23b262168b11337055697e637e94a6083f83545d608c57cdc61c4071956ce9  tests/instruction_binary_tables.rs
      37aa478000e8c50474eee3d1e8528ee7c23d85b8e32b5ecaddc36622bb4b5cf5  tests/instruction_core_cases.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-import-contexts-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      4fa0e8db8e8cca3307b9a184c173b499f42e021bd4742380ce20ef75fae9711c  tests/instruction_binary_tables.rs
      5c923d70429f2bbfa534e90c92c5bbdeed518b790c203081704463bdfabee505  tests/instruction_core_cases.rs
      HASHES
    '';
    checkPhase = ''
      ${python} -I -B ${../test-instruction-import-contexts-adapter.py} .. ${adapter} \
        ${oracle} ${pkgs.cue}/bin/cue ${../instruction-import-contexts-cargo-adapter.py} \
        ${../binary-typed-cargo-adapter.py}
    ''
    + previous.checkPhase;
  });
in
pkgs.runCommand "cuestacean-exporter-import-contexts-adapter" { passthru = { inherit candidate; }; }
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
        "tests/instruction_binary_tables.rs": "raw_default_free_go_import_and_native_import_preserve_scoped_r_and_cursor_contexts",
        "tests/instruction_core_cases.rs": "whole_policy_raw_native_both_orders_and_unresolved_contexts",
    }
    for profile, expected in original["candidate"].items():
        for target, name in approved.items():
            if expected["targets"][target][name] != "FAILED":
                raise SystemExit(f"{profile}: prior census missing approved import-contexts key")
            expected["targets"][target][name] = "ok"
            del expected["panicSites"][target][name]
            if not expected["panicSites"][target]:
                del expected["panicSites"][target]
        # Same held assertion (byte-identical source span), moved down by the
        # test-only dispatcher. The committed tests are not relocated.
        core = "tests/instruction_core_cases.rs"
        held = "go_opcode_shape_rejections_are_separate_from_typed_selector_limit"
        if expected["panicSites"][core][held] != core + ":722:5":
            raise SystemExit(f"{profile}: held Core panic baseline changed")
        expected["panicSites"][core][held] = core + ":759:5"
        if updated[profile] != expected:
            raise SystemExit(f"{profile}: outcomes or panic sites changed beyond approved native effects")
    out.mkdir()
    (out / "census.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("Only the two approved import-contexts keys changed; one held panic moved without changing its assertion; other failures remain")
    PY
  ''
