# Approved candidate-only native Runtime source effects and recovered consumers.
{
  pkgs,
  priorProfile,
  candidateCue,
}:
let
  oracle = "${candidateCue}/bin/cue";
  python = "${pkgs.python3}/bin/python3";
  adapter = pkgs.writeShellScript "instruction-native-runtime-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-native-runtime-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} ${../binary-typed-cargo-adapter.py} \
      ${../pratt-cargo-adapter.py} ${../replay-instruction-selected-owners.py} \
      ${../replay-instruction-runtime-native.py} ${../replay-instruction-binary-backfill.py} \
      ${../replay-instruction-group-native.py} "$@"
  '';
  candidate = priorProfile.candidate.overrideAttrs (previous: {
    pname = "cuestacean-exporter-native-runtime-adapter-candidate";
    CUESTACEAN_NATIVE_RUNTIME_CARGO_ADAPTER = "${adapter}";
    postPatch = previous.postPatch + ''
      sha256sum --check --strict <<'HASHES'
      8e7c50ded7fe0185a0a5967f3895af98a1fbca875bb3253e5ae23c0b123e4e0a  tests/instruction_binary_runtime_native.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-native-runtime-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      ce95068265cc325f1060d2c3be2755f10dc474f38068d435ae12286434250c19  tests/instruction_binary_runtime_native.rs
      HASHES
    '';
    checkPhase = ''
      ${python} -I -B ${../test-instruction-native-runtime-adapter.py} .. ${adapter} \
        ${oracle} ${pkgs.cue}/bin/cue ${../instruction-native-runtime-cargo-adapter.py} \
        ${../binary-typed-cargo-adapter.py} ${../replay-instruction-selected-owners.py} \
        ${../replay-instruction-runtime-native.py} ${../replay-instruction-binary-backfill.py} \
        ${../replay-instruction-group-native.py}
    ''
    + previous.checkPhase;
  });
in
pkgs.runCommand "cuestacean-exporter-native-runtime-adapter" { passthru = { inherit candidate; }; }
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
    target = "tests/instruction_binary_runtime_native.rs"
    approved = (
        "all_six_source_effects_rebuild_native_chain_and_complete_raw_native_policies",
        "independent_preparation_ledger_source_provider_adapter_bounds_and_pipeline_isolation",
    )
    for profile, expected in original["candidate"].items():
        for name in approved:
            if expected["targets"][target][name] != "FAILED":
                raise SystemExit(f"{profile}: prior census missing approved native Runtime key")
            expected["targets"][target][name] = "ok"
            del expected["panicSites"][target][name]
        if not expected["panicSites"][target]:
            del expected["panicSites"][target]
        if updated[profile] != expected:
            raise SystemExit(f"{profile}: outcomes or panic sites changed beyond approved native Runtime")
    out.mkdir()
    (out / "census.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("Only the two approved native Runtime keys changed; other failures remain")
    PY
  ''
