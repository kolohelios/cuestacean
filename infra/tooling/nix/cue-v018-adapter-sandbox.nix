# Standalone #401 verifier for the #540/#541 receipts. No flake wiring.
{ nixpkgs }:
let
  lockedNixpkgs = "/nix/store/7sa2x9c9566lfxkaxs36n3z4yayl5cy4-source";
  pkgs = import lockedNixpkgs {
    system = "x86_64-linux";
    config = { };
    overlays = [ ];
  };
  inherit (pkgs) lib;
  # Use the exact already-realized #532 outputs, not re-evaluated packages or
  # bare paths. Each .drv/out context makes that output a sandbox dependency.
  fixedOut =
    drv: out:
    builtins.appendContext "/nix/store/${out}" {
      "/nix/store/${drv}.drv".outputs = [ "out" ];
    };
  python = fixedOut "fncl5lhhbvd51jg8pyrjpwkzh9l2gimy-python3-3.13.17" "kp6p38x6zb21n7gdlnp9nsm2aagq7sg2-python3-3.13.17";
  nix = fixedOut "sy99lb0jyin6qgp4xg662dyk2chk283k-nix-2.34.9" "yhr7fyambqxzwvr8z3scq302vdc2dyzp-nix-2.34.9";
  reviewedSource = fixedOut "jma8gpdq79kgbrbfyyh895kpwicaizv8-source" "f2wbig2h7zi6q39ynn7sakvp50m4j3i5-source";
  candidateSource = fixedOut "l89q9qk2sbdfq6j0apswj6y59mrrvamv-cue-81b90d2963ed1d60b99306e45507fe6d73f37bb5-source" "7cbl1p0didfw4h2z2bk5lk1s09cmla2f-cue-81b90d2963ed1d60b99306e45507fe6d73f37bb5-source";
  native = fixedOut "xzz1amz1d47fs43w48fgw5m1bswxqv3j-cuestacean" "3cvjw1h4kzcn0vgf8vm4y6lg8bqi9lrd-cuestacean";
  reviewed = fixedOut "cxgwbvkhgrz3jzy702jhqwm2ysxidi5b-cue-0.16.1" "nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1";
  candidate = fixedOut "7kcdn1rza8zrapmbq6n07yijcg37fja1-cue-v018-candidate-0.18.0" "23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0";
  receipts = fixedOut "wrf2rfil6w385nbp8ygs43898vhf5wym-cue-v018-sandbox-pilot" "d8yqipwz5cx8n02sbjiw0p51xd699s6s-cue-v018-sandbox-pilot";
  src = lib.fileset.toSource {
    root = ../conformance;
    fileset = lib.fileset.unions [
      ../conformance/adapter_sandbox.py
      ../conformance/candidate_literal.py
      ../conformance/candidate_paths.py
      ../conformance/sandbox_pilot.py
      ../conformance/candidate_inventory.py
      ../conformance/candidate_pilot.py
      ../conformance/inventory.py
      ../conformance/run.py
      ../conformance/reconcile_401.py
      ../conformance/baseline.json
      ../conformance/upstream-v0.16.1.json
    ];
  };
in
assert
  toString nixpkgs == lockedNixpkgs || throw "#401 adapter sandbox requires its locked Nixpkgs tree";
pkgs.runCommand "cue-v018-adapter-sandbox"
  {
    preferLocalBuild = true;
    allowSubstitutes = false;
  }
  ''
    # Launch with the absolute argv[0] so Python attests its own fixed path.
    ${python}/bin/python3 -I -B ${src}/adapter_sandbox.py \
      ${nix}/bin/nix ${reviewedSource} ${candidateSource} \
      ${native}/bin/cuestacean ${reviewed}/bin/cue ${candidate}/bin/cue ${receipts}
  ''
