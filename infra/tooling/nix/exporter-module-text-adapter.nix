# Approved candidate-only Module Text full exports and incomplete inspection.
{
  pkgs,
  priorProfile,
  candidateCue,
  bootstrapRoot,
}:
let
  oracle = "${candidateCue}/bin/cue";
  python = "${pkgs.python3}/bin/python3";
  original = bootstrapRoot + "/spec-export/tests/instruction_module_text.rs";
  adapter = pkgs.writeShellScript "instruction-module-text-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-module-text-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} ${original} \
      ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} \
      ${../replay-instruction-module-text.py} "$@"
  '';
  candidate = priorProfile.candidate.overrideAttrs (previous: {
    pname = "cuestacean-exporter-module-text-adapter-candidate";
    CUESTACEAN_MODULE_TEXT_CARGO_ADAPTER = "${adapter}";
    postPatch = previous.postPatch + ''
      sha256sum --check --strict <<'HASHES'
      497e0e4525efa04c6756ac5467b00718b94a19709872003865bc1a9d80edca8a  tests/instruction_module_text.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-module-text-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      3725e34b1801ba3aeac84f770cee48997ae0e56de48f1a16e100c00beadc2904  tests/instruction_module_text.rs
      HASHES
    '';
    checkPhase = ''
      ${python} -I -B ${../test-instruction-module-text-adapter.py} .. ${original} ${adapter} \
        ${oracle} ${pkgs.cue}/bin/cue ${../instruction-module-text-cargo-adapter.py} \
        ${../binary-typed-cargo-adapter.py} ${../replay-instruction-module-text.py}
    ''
    + previous.checkPhase;
  });
in
pkgs.runCommand "cuestacean-exporter-module-text-adapter" { passthru = { inherit candidate; }; } ''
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
  target = "tests/instruction_module_text.rs"
  name = "standard_go_import_keeps_actual_overrides_live_and_requires_both_text_slots"
  for profile, expected in original["candidate"].items():
      if expected["targets"][target][name] != "FAILED":
          raise SystemExit(f"{profile}: prior census missing approved Module Text key")
      expected["targets"][target][name] = "ok"
      del expected["panicSites"][target][name]
      if not expected["panicSites"][target]:
          del expected["panicSites"][target]
      if updated[profile] != expected:
          raise SystemExit(f"{profile}: outcomes or panic sites changed beyond approved Module Text")
  out.mkdir()
  (out / "census.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
  print("Only the approved Module Text key changed; other failures remain")
  PY
''
