# Approved candidate-only Complete Policy full exports.
{
  pkgs,
  priorProfile,
  candidateCue,
  bootstrapRoot,
}:
let
  oracle = "${candidateCue}/bin/cue";
  python = "${pkgs.python3}/bin/python3";
  original = bootstrapRoot + "/spec-export/tests/instruction_policy.rs";
  registry = ../exporter-v018-complete-policy-fixtures.tsv;
  adapter = pkgs.writeShellScript "instruction-complete-policy-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-complete-policy-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} ${registry} \
      ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} "$@"
  '';
  candidate = priorProfile.candidate.overrideAttrs (previous: {
    pname = "cuestacean-exporter-complete-policy-adapter-candidate";
    CUESTACEAN_COMPLETE_POLICY_CARGO_ADAPTER = "${adapter}";
    postPatch = previous.postPatch + ''
      sha256sum --check --strict <<'HASHES'
      6c696d87a372a27f80adcef46c57a968fde8041e185e68e6e3d0601a25a8f4b0  tests/instruction_policy.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-complete-policy-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      be514456dceb4ed30843ca0a08b8c24160e7abbe119b823b5958623c6d60f8f4  tests/instruction_policy.rs
      HASHES
    '';
    checkPhase = ''
      ${python} -I -B ${../test-instruction-complete-policy-adapter.py} .. ${original} ${adapter} \
        ${oracle} ${pkgs.cue}/bin/cue ${../instruction-complete-policy-cargo-adapter.py} \
        ${../binary-typed-cargo-adapter.py} ${registry} \
        ${../replay-instruction-policy-cohort.py} ${../replay-instruction-policy-effects.py} \
        ${../replay-instruction-core-opcodes.py} ${../replay-instruction-binary-backfill.py} \
        ${../replay-instruction-runtime-selection.py} ${../replay-instruction-selected-owners.py} \
        ${../replay-instruction-unary-replacement.py}
    ''
    + previous.checkPhase;
  });
in
pkgs.runCommand "cuestacean-exporter-complete-policy-adapter" { passthru = { inherit candidate; }; }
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
    target = "tests/instruction_policy.rs"
    approved = (
        "whole_independent_policy_native_stages_cli_orders_repeats_go_and_renames",
        "every_original_owner_rebuilds_whole_affected_native_chain_with_independent_siblings",
    )
    for profile, expected in original["candidate"].items():
        for name in approved:
            if expected["targets"][target][name] != "FAILED":
                raise SystemExit(f"{profile}: prior census missing approved Complete Policy key")
            expected["targets"][target][name] = "ok"
            del expected["panicSites"][target][name]
        if not expected["panicSites"][target]:
            del expected["panicSites"][target]
        if updated[profile] != expected:
            raise SystemExit(f"{profile}: outcomes or panic sites changed beyond approved Complete Policy")
    out.mkdir()
    (out / "census.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("Only the two approved Complete Policy keys changed; other failures remain")
    PY
  ''
