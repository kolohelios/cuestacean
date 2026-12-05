# Standalone #401 verifier, with no production flake or seed wiring.
{ nixpkgs }:
let
  # Already-realized Nixpkgs from infra/tooling/flake.lock at the pilot pin.
  lockedNixpkgs = "/nix/store/7sa2x9c9566lfxkaxs36n3z4yayl5cy4-source";
  pkgs = import lockedNixpkgs {
    system = "x86_64-linux";
    config = { };
    overlays = [ ];
  };
  reviewed = pkgs.cue;
  candidate = import ./cue-v018-candidate.nix { inherit pkgs; };
  # Use the historical output, not a re-evaluation of the current executor.
  # Carry its .drv/out context so this is a sandbox input, not a bare path.
  native = builtins.appendContext "/nix/store/3cvjw1h4kzcn0vgf8vm4y6lg8bqi9lrd-cuestacean" {
    "/nix/store/xzz1amz1d47fs43w48fgw5m1bswxqv3j-cuestacean.drv".outputs = [ "out" ];
  };
  scripts = pkgs.lib.fileset.toSource {
    root = ../conformance;
    fileset = pkgs.lib.fileset.unions [
      ../conformance/sandbox_pilot.py
      ../conformance/candidate_inventory.py
      ../conformance/candidate_pilot.py
      ../conformance/inventory.py
      ../conformance/run.py
      ../conformance/reconcile_401.py
      ../conformance/baseline.json
      ../conformance/reconciliation-401.json
      ../conformance/upstream-v0.16.1.json
    ];
  };
in
assert
  toString nixpkgs == lockedNixpkgs || throw "#401 sandbox pilot requires its locked Nixpkgs tree";
pkgs.runCommand "cue-v018-sandbox-pilot"
  {
    preferLocalBuild = true;
    allowSubstitutes = false;
  }
  ''
    ${pkgs.python3}/bin/python3 -I -B ${scripts}/sandbox_pilot.py \
      ${pkgs.nix}/bin/nix ${reviewed.src} ${candidate.src} \
      ${native}/bin/cuestacean ${reviewed}/bin/cue ${candidate}/bin/cue "$out"
  ''
