# Approved candidate-only live Runtime and Group source effects.
{
  pkgs,
  priorProfile,
  candidateCue,
}:
let
  oracle = "${candidateCue}/bin/cue";
  python = "${pkgs.python3}/bin/python3";
  adapter = pkgs.writeShellScript "instruction-live-effects-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-live-effects-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} ${../binary-typed-cargo-adapter.py} \
      ${../pratt-cargo-adapter.py} ${../replay-instruction-runtime-selection.py} \
      ${../replay-instruction-selected-owners.py} ${../replay-instruction-binary-backfill.py} "$@"
  '';
  candidate = priorProfile.candidate.overrideAttrs (previous: {
    pname = "cuestacean-exporter-live-effects-adapter-candidate";
    CUESTACEAN_LIVE_EFFECTS_CARGO_ADAPTER = "${adapter}";
    patches = previous.patches ++ [ ../exporter-v018-live-effects-cargo.patch ];
    prePatch = previous.prePatch + ''
      sha256sum --check --strict <<'HASHES'
      57253eb7312b474df95d53dc47c0418b9f3b56a8c808211ab4ffe185be4eab3d  tests/instruction_binary_runtime.rs
      b46968b1273ad9c556a8389b043a5c8474bf4e32cbca4423109d70300a161c5f  tests/instruction_operand_cases.rs
      HASHES
    '';
    postPatch = previous.postPatch + ''
      sha256sum --check --strict <<'HASHES'
      5c8821780159b3bb529678bc677fcc509ed5a6b790fdbd78f09ac6d89033dc26  tests/instruction_binary_runtime.rs
      7a3e06ad87c8dec51b594ba53a245266318012b555d0e47975b4471085a10f73  tests/instruction_operand_cases.rs
      HASHES
    '';
    checkPhase = ''
      ${python} -I -B ${../test-instruction-live-effects-adapter.py} .. ${adapter} \
        ${oracle} ${pkgs.cue}/bin/cue ${../instruction-live-effects-cargo-adapter.py} \
        ${../replay-instruction-binary-backfill.py}
    ''
    + previous.checkPhase;
  });
in
pkgs.runCommand "cuestacean-exporter-live-effects-adapter" { passthru = { inherit candidate; }; } ''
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
      "tests/instruction_binary_runtime.rs": "whole_handwritten_tree_orders_repeats_names_and_source_effects",
      "tests/instruction_operand_cases.rs": "complete_handwritten_tree_raw_orders_repeats_names_and_source_effects",
  }
  for profile, expected in original["candidate"].items():
      for target, name in approved.items():
          if expected["targets"][target][name] != "FAILED":
              raise SystemExit(f"{profile}: prior census missing approved live-effects key")
          expected["targets"][target][name] = "ok"
          del expected["panicSites"][target][name]
          if not expected["panicSites"][target]:
              del expected["panicSites"][target]
      if updated[profile] != expected:
          raise SystemExit(f"{profile}: outcomes or panic sites changed beyond approved live effects")
  out.mkdir()
  (out / "census.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
  print("Only the two approved live-effects keys changed; other instruction failures remain")
  PY
''
