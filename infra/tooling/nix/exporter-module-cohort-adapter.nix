# Approved candidate-only Module cohort and source-effect full exports.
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
  registry = ../exporter-v018-module-cohort-fixtures.tsv;
  adapter = pkgs.writeShellScript "instruction-module-cohort-cargo-adapter" ''
    exec ${python} -I -B ${../instruction-module-cohort-cargo-adapter.py} \
      ${oracle} ${../instruction-closedness-probe.py} ${original} ${registry} \
      ${../binary-typed-cargo-adapter.py} ${../pratt-cargo-adapter.py} \
      ${../module-replay-expectations.py} "$@"
  '';
  candidate = priorProfile.candidate.overrideAttrs (previous: {
    pname = "cuestacean-exporter-module-cohort-adapter-candidate";
    CUESTACEAN_MODULE_COHORT_CARGO_ADAPTER = "${adapter}";
    postPatch = previous.postPatch + ''
      sha256sum --check --strict <<'HASHES'
      dbde9c3763f0ce1c4dc3e72088ae9334e5fad8856e8f22cbfa9a76a280429177  tests/instruction_module.rs
      HASHES
      patch --batch --forward --fuzz=0 -p1 < ${../exporter-v018-module-cohort-cargo.patch}
      sha256sum --check --strict <<'HASHES'
      79da5b7e6bbfe00d7e41d9e4c999a35b39058979f2584cf27ccad111a86cf76b  tests/instruction_module.rs
      HASHES
    '';
    checkPhase = ''
      ${python} -I -B ${../test-instruction-module-cohort-adapter.py} .. ${original} ${adapter} \
        ${oracle} ${pkgs.cue}/bin/cue ${../instruction-module-cohort-cargo-adapter.py} \
        ${../binary-typed-cargo-adapter.py} ${../module-replay-expectations.py} ${registry}
    ''
    + previous.checkPhase;
  });
in
pkgs.runCommand "cuestacean-exporter-module-cohort-adapter" { passthru = { inherit candidate; }; }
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
    target = "tests/instruction_module.rs"
    approved = (
        "complete_independent_tree_payloads_chain_orders_repeats_names_and_original_bridge",
        "whole_source_effects_rebuild_entire_cohort_raw_contexts_and_all_unaffected_siblings",
    )
    for profile, expected in original["candidate"].items():
        for name in approved:
            if expected["targets"][target][name] != "FAILED":
                raise SystemExit(f"{profile}: prior census missing approved Module cohort key")
            expected["targets"][target][name] = "ok"
            del expected["panicSites"][target][name]
        if not expected["panicSites"][target]:
            del expected["panicSites"][target]
        if updated[profile] != expected:
            raise SystemExit(f"{profile}: outcomes or panic sites changed beyond approved Module cohort")
    out.mkdir()
    (out / "census.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("Only the two approved Module cohort keys changed; other failures remain")
    PY
  ''
