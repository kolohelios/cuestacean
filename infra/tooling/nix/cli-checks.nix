# Checks consume the packaged CLI; they are not inputs to its construction.
{
  pkgs,
  cli,
  toolingRoot,
  bootstrapRoot,
}:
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
    ${pkgs.bash}/bin/bash ${toolingRoot + "/test-cli.sh"} ${cli}/bin/cuestacean ${pkgs.cue}/bin/cue ${pkgs.jq}/bin/jq
    mkdir cli-parity
    (cd cli-parity; ${pkgs.python3}/bin/python3 -I -B ${toolingRoot + "/cli-parity"}/check.py ${cli}/bin/cuestacean ${pkgs.cue}/bin/cue)
    ${pkgs.python3}/bin/python3 -I -B ${toolingRoot + "/ast-atom-frontend-probe.py"} \
      ${cli}/bin/cuestacean ${pkgs.cue}/bin/cue \
      ${bootstrapRoot + "/ast-schema.cue"} ${bootstrapRoot + "/ast-atom.cue"}
    status=0
    grep -Fx ${pkgs.cue} ${pkgs.closureInfo { rootPaths = [ cli ]; }}/store-paths || status=$?
    test "$status" -eq 1
    touch "$out"
  '';
}
