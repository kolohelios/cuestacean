# Nine exact Module calls and one distinct repaired shell control.
{
  pkgs,
  priorProfile,
  candidateCue,
  bootstrapRoot,
}:
let
  oracle = "${candidateCue}/bin/cue";
  python = "${pkgs.python3}/bin/python3";
  original = bootstrapRoot + "/spec-export/tests/instruction_module.rs";
  adapter = pkgs.writeShellScript "instruction-module-shape-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-module-shape-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} \
      ${original} \
      ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} \
      ${../module-replay-expectations.py} "$@"
  '';
  candidate = priorProfile.candidate.overrideAttrs (previous: {
    pname = "cuestacean-exporter-module-shape-adapter-candidate";
    CUESTACEAN_MODULE_SHAPE_CARGO_ADAPTER = "${adapter}";
    postPatch = previous.postPatch + ''
      sha256sum --check --strict <<'HASHES'
      79da5b7e6bbfe00d7e41d9e4c999a35b39058979f2584cf27ccad111a86cf76b  tests/instruction_module.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-module-shape-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      d279ebc51ffcad2a8d29924f887f01f0d25356b702aa78898379e6aaeb18b06c  tests/instruction_module.rs
      HASHES
    '';
    checkPhase = ''
      ${python} -I -B ${../test-instruction-module-shape-adapter.py} \
        ${adapter} ${oracle} ${pkgs.cue}/bin/cue ${../instruction-module-shape-cargo-adapter.py} \
        ${../binary-typed-cargo-adapter.py} ${../module-replay-expectations.py} \
        .. ${original} ${../replay-instruction-binary-backfill.py} ${../replay-instruction-core-opcodes.py}
    ''
    + previous.checkPhase;
  });
in
pkgs.runCommand "cuestacean-exporter-module-shape-adapter" { passthru = { inherit candidate; }; } ''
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
  target = "tests/instruction_module.rs"
  name = "exhaustive_shape_provider_phases_quad_gate_fail_stop_and_direct_hybrid_negative_control"
  for profile, expected in original["candidate"].items():
      if expected["targets"][target][name] != "FAILED" or expected["panicSites"][target] != {name: target + ":72:5"}:
          raise SystemExit(f"{profile}: prior census lost the exact Module shape failure")
      expected["targets"][target][name] = "ok"
      del expected["panicSites"][target]
      if updated[profile] != expected:
          raise SystemExit(f"{profile}: unexpected inventory, outcome, or assertion site outside Module shape")
  out.mkdir()
  (out / "census.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
  print("Only the approved Module shape/hybrid failure was cleared")
  PY
''
