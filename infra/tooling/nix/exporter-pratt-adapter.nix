# The approved Pratt Cargo slice; never change the required or raw exporter lanes.
{
  pkgs,
  priorProfile,
  candidateCue,
  bootstrapRoot,
}:
let
  oracle = "${candidateCue}/bin/cue";
  python = "${pkgs.python3}/bin/python3";
  adapter = pkgs.writeShellScript "pratt-cargo-adapter" ''
    exec ${python} -I -B ${../pratt-cargo-adapter.py} \
      ${oracle} ${pkgs.jq}/bin/jq \
      ${../pratt-raw-probe.py} ${../pratt-verifier-stage.py} ${../replay-pratt-owner-phases.py} \
      ${../replay-pratt-consumers.py} ${../replay-pratt-slots.py} ${../replay-pratt-context-operands.py} \
      ${../pratt-raw-probe/slots.cue} ${bootstrapRoot + "/spec-export/tests/pratt_tables.rs"} "$@"
  '';
  candidate = priorProfile.candidate.overrideAttrs (previous: {
    pname = "cuestacean-exporter-pratt-adapter-candidate";
    CUESTACEAN_PRATT_CARGO_ADAPTER = "${adapter}";
    patches = previous.patches ++ [ ../exporter-v018-pratt-cargo.patch ];
    prePatch = previous.prePatch + ''
      sha256sum --check --strict <<'HASHES'
      82c74f217b23e1fb16bb9430ee9cadf16e672a5bbb67788c3a96b06f6e479793  tests/pratt_policy.rs
      6de8dd80bb9ec8907172a18b0001f2e058fda8b9a5f512a29895b4e9ff85737f  tests/pratt_tables.rs
      HASHES
    '';
    postPatch = previous.postPatch + ''
      sha256sum --check --strict <<'HASHES'
      f636c1d631f7716db1718859778d93f8ffb02f83d00924ddedfe6193ca83c38c  tests/pratt_policy.rs
      e5fe15b330e0f46fb2002b58c39914ae72843369713f9c49f19b187f22b6856f  tests/pratt_tables.rs
      HASHES
    '';
    checkPhase = ''
      ${python} -I -B ${../test-pratt-cargo-adapter.py} .. ${adapter} \
        ${oracle} ${pkgs.cue}/bin/cue ${../replay-pratt-slots.py}
    ''
    + previous.checkPhase;
  });
in
pkgs.runCommand "cuestacean-exporter-pratt-adapter"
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
    policy = "tests/pratt_policy.rs"
    cleared = {
        (policy, "profiles_work_guard_setup_errors_and_recovery_do_not_fallback"),
        (policy, "complete_independent_trees_native_cli_oracle_and_closed_helpers"),
        (policy, "all_47_required_slots_are_incomplete_without_raw_provider_filling"),
        ("tests/pratt_tables.rs", "complete_go_policy_keeps_raw_defaults_and_requires_every_provider_slot"),
    }
    prior = {(row["target"], row["test"]) for row in original["changedAssertions"]}
    if not cleared <= prior:
        raise SystemExit("prior census missing an approved Pratt key")
    for profile, expected in original["candidate"].items():
        for target, name in cleared:
            expected["targets"][target][name] = "ok"
            del expected["panicSites"][target][name]
            if not expected["panicSites"][target]:
                del expected["panicSites"][target]
        if updated[profile] != expected:
            raise SystemExit(f"{profile}: outcomes or panic sites changed beyond Pratt scope")
    out.mkdir()
    (out / "census.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("Only the four approved Pratt keys changed; instruction failures remain")
    PY
  ''
