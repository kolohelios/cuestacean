# Checks consume the packaged CLI; they are not inputs to its construction.
{
  pkgs,
  cli,
  toolingRoot,
  bootstrapRoot,
}:
let
  shellScript = toolingRoot + "/test-cli.sh";
  parityRoot = toolingRoot + "/cli-parity";
  parityRoutes =
    {
      native,
      goCue,
      shellTest ? shellScript,
      pythonTest ? "${parityRoot}/check.py",
    }:
    ''
      ${pkgs.bash}/bin/bash ${shellTest} ${native}/bin/cuestacean ${goCue}/bin/cue ${pkgs.jq}/bin/jq
      mkdir cli-parity
      (cd cli-parity; ${pkgs.python3}/bin/python3 -I -B ${pythonTest} ${native}/bin/cuestacean ${goCue}/bin/cue)
      ${pkgs.python3}/bin/python3 -I -B ${toolingRoot + "/ast-atom-frontend-probe.py"} \
        ${native}/bin/cuestacean ${goCue}/bin/cue \
        ${bootstrapRoot + "/ast-schema.cue"} ${bootstrapRoot + "/ast-atom.cue"}
    '';
  reviewedRoutes =
    native:
    parityRoutes {
      inherit native;
      goCue = pkgs.cue;
    };
  runtimePaths = native: "${pkgs.closureInfo { rootPaths = [ native ]; }}/store-paths";
  rejectRuntimeReference = native: goCue: ''
    status=0
    grep -Fx ${goCue} ${runtimePaths native} || status=$?
    test "$status" -eq 1
  '';
in
{
  upstream-corpus-inventory =
    let
      manifest = toolingRoot + "/conformance/upstream-v0.16.1.json";
      inherit (builtins.fromJSON (builtins.readFile manifest)) pin;
    in
    assert pkgs.cue.src.outputHash == pin.narHash;
    assert "v${pkgs.cue.version}" == pin.version;
    pkgs.runCommand "cuestacean-upstream-corpus-inventory" { } ''
      ${pkgs.python3}/bin/python3 -I -B ${toolingRoot + "/conformance/inventory.py"} \
        ${pkgs.cue.src} --check ${manifest}
      touch "$out"
    '';
  upstream-conformance = pkgs.runCommand "cuestacean-upstream-conformance" { } ''
    python=${pkgs.python3}/bin/python3
    "$python" -I -B ${toolingRoot + "/conformance/test_runner.py"} ${
      toolingRoot + "/conformance/run.py"
    }
    "$python" -I -B ${toolingRoot + "/conformance/run.py"} ${pkgs.cue.src} \
      ${toolingRoot + "/conformance/upstream-v0.16.1.json"} ${
        toolingRoot + "/conformance/inventory.py"
      } \
      ${cli}/bin/cuestacean ${pkgs.cue}/bin/cue "$out" \
      --baseline ${toolingRoot + "/conformance/baseline.json"}
  '';
  cuestacean-cli = pkgs.runCommand "cuestacean-cli-verification" { } ''
    ${reviewedRoutes cli}${rejectRuntimeReference cli pkgs.cue}touch "$out"
  '';
  candidateParity =
    { candidateCli, candidateCue }:
    pkgs.runCommand "cue-v018-candidate-cli-parity" { } ''
      set -euo pipefail
      export LC_ALL=C CUE_REGISTRY=none
      stage="$PWD/staged"
      ${pkgs.python3}/bin/python3 -I -B ${./stage-cli-parity-v018.py} ${shellScript} ${parityRoot} "$stage"

      mkdir reviewed candidate
      (
        cd reviewed
        mkdir version-home
        export HOME="$PWD/version-home"
        echo 'CLI parity: reviewed Go CUE v0.16.1'
        ${reviewedRoutes candidateCli})

      (
        cd candidate
        mkdir version-home
        export HOME="$PWD/version-home"
        echo 'CLI parity: candidate Go CUE v0.18.0'
        ${
          parityRoutes {
            native = candidateCli;
            goCue = candidateCue;
            shellTest = ''"$stage/test-cli.sh"'';
            pythonTest = ''"$stage/cli-parity/check.py"'';
          }
        })

      grep -Fx ${candidateCli} ${runtimePaths candidateCli} >/dev/null
      ${rejectRuntimeReference candidateCli pkgs.cue}${rejectRuntimeReference candidateCli candidateCue}echo 'CLI runtime closure excludes both Go CUE pins'
      touch "$out"
    '';
}
