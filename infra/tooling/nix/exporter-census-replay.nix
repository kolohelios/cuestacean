# Reproduce the raw exporter survey, independently of every required check.
{
  pkgs,
  reviewedTests,
  candidateCue,
}:
let
  parser = ../reconcile-exporter-census.py;
  python = "${pkgs.python3}/bin/python3";
  originalCheck = ''
    cargo fmt --check
    cargo clippy --offline --all-targets -- -D warnings
    cargo test --offline --all-targets
    cargo test --offline --all-targets --release
  '';
  lane =
    role: oracle: expectedExit:
    reviewedTests.overrideAttrs (
      previous:
      let
        isReviewed = tool: toString tool == toString pkgs.cue;
      in
      assert previous.checkPhase == originalCheck;
      assert builtins.length (builtins.filter isReviewed previous.nativeCheckInputs) == 1;
      {
        pname = "cuestacean-exporter-census-${role}";
        nativeCheckInputs = map (tool: if isReviewed tool then oracle else tool) previous.nativeCheckInputs;
        checkPhase = ''
          set -o pipefail
          test "$(command -v cue)" = ${oracle}/bin/cue
          test "$(command -v jq)" = ${pkgs.jq}/bin/jq
          cargo fmt --check
          cargo clippy --offline --all-targets -- -D warnings
          : > census.log
          survey() {
            local profile=$1
            local -a statuses
            shift
            printf 'SURVEY_%s_BEGIN\n' "$profile" | tee -a census.log
            if cargo test --offline --all-targets --no-fail-fast "$@" 2>&1 | tee -a census.log; then
              statuses=("''${PIPESTATUS[@]}")
            else
              statuses=("''${PIPESTATUS[@]}")
            fi
            test "''${statuses[1]}" -eq 0
            printf 'SURVEY_%s_EXIT=%s\n' "$profile" "''${statuses[0]}" | tee -a census.log
            test "''${statuses[0]}" -eq ${toString expectedExit}
          }
          survey DEBUG
          survey RELEASE --release
          ${python} -I -B - ${parser} <<'PY'
          import json
          import runpy
          import sys
          from pathlib import Path

          parse = runpy.run_path(sys.argv[1])["parse"]
          log = Path("census.log").read_text(encoding="utf-8")
          results = {profile: parse(log, profile) for profile in ("debug", "release")}
          with Path("lane.json").open("x", encoding="utf-8") as stream:
              json.dump(results, stream, indent=2, sort_keys=True)
              stream.write("\n")
          PY
        '';
        installPhase = ''
          mkdir "$out"
          cp lane.json "$out/lane.json"
        '';
      }
    );
  reviewed = lane "reviewed" pkgs.cue 0;
  candidate =
    assert toString candidateCue != toString pkgs.cue;
    lane "candidate" candidateCue 101;
in
pkgs.runCommand "cuestacean-exporter-raw-census"
  {
    passthru = { inherit reviewed candidate; };
  }
  ''
    ${python} -I -B - ${parser} ${reviewed}/lane.json ${candidate}/lane.json "$out" <<'PY'
    from hashlib import sha256
    import json
    import runpy
    import sys
    from pathlib import Path

    parser, reviewed, candidate, out = map(Path, sys.argv[1:])
    reconcile = runpy.run_path(str(parser))["reconcile"]
    report = reconcile(json.loads(reviewed.read_bytes()), json.loads(candidate.read_bytes()))
    data = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    if sha256(data).hexdigest() != "bc7072b8e7d815d8a3bd9f498f7cfbb91ad7688769ceb8312e4c298e5e1105a7":
        raise SystemExit("raw exporter census differs from the reviewed diagnostic record")
    out.mkdir()
    (out / "census.json").write_bytes(data)
    print("Reproduced the raw exporter census; candidate Cargo statuses are 101, not a suite pass")
    PY
  ''
