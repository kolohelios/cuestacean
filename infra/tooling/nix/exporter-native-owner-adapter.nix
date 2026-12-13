# Approved candidate-only full exports for the native R and Group consumers.
{
  pkgs,
  priorProfile,
  candidateCue,
}:
let
  oracle = "${candidateCue}/bin/cue";
  python = "${pkgs.python3}/bin/python3";
  adapter = pkgs.writeShellScript "instruction-native-owner-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-native-owner-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} ${../binary-typed-cargo-adapter.py} \
      ${../pratt-cargo-adapter.py} ${../replay-instruction-selected-owners.py} \
      ${../replay-instruction-r-backfill.py} "$@"
  '';
  candidate = priorProfile.candidate.overrideAttrs (previous: {
    pname = "cuestacean-exporter-native-owner-adapter-candidate";
    CUESTACEAN_NATIVE_OWNER_CARGO_ADAPTER = "${adapter}";
    postPatch = previous.postPatch + ''
      sha256sum --check --strict <<'HASHES'
      56dc766d3409f36931f94b5dc680cd17d91d6f310f02800e0800abc073275778  tests/instruction_right_operand.rs
      e5bad7e350f81f9b83e1e44050b0a2575ce794c97c57c28366d5614b22ba4d9d  tests/instruction_operand_cases_native.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-native-owner-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      4e79579605ae84ca25034a67e72f7fa540cc893a7ac553d6547fed6bc6769cb3  tests/instruction_right_operand.rs
      9006e4b58f964cde9c7c13c2d2b11b9735c58f96f95b3556621a649475281c77  tests/instruction_operand_cases_native.rs
      HASHES
    '';
    checkPhase = ''
      ${python} -I -B ${../test-instruction-native-owner-adapter.py} .. ${adapter} \
        ${oracle} ${pkgs.cue}/bin/cue ${../instruction-native-owner-cargo-adapter.py} \
        ${../binary-typed-cargo-adapter.py} ${../replay-instruction-selected-owners.py} \
        ${../replay-instruction-r-backfill.py}
    ''
    + previous.checkPhase;
  });
in
pkgs.runCommand "cuestacean-exporter-native-owner-adapter" { passthru = { inherit candidate; }; } ''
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
      "tests/instruction_right_operand.rs": "complete_independent_native_wrapper_two_stages_and_both_raw_source_effects",
      "tests/instruction_operand_cases_native.rs": "both_source_owners_reach_whole_native_and_same_source_full_go_policies",
  }
  for profile, expected in original["candidate"].items():
      for target, name in approved.items():
          if expected["targets"][target][name] != "FAILED":
              raise SystemExit(f"{profile}: prior census missing approved native-owner key")
          expected["targets"][target][name] = "ok"
          del expected["panicSites"][target][name]
          if not expected["panicSites"][target]:
              del expected["panicSites"][target]
      if updated[profile] != expected:
          raise SystemExit(f"{profile}: outcomes or panic sites changed beyond approved native owners")
  out.mkdir()
  (out / "census.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
  print("Only the two approved native-owner keys changed; other failures remain")
  PY
''
