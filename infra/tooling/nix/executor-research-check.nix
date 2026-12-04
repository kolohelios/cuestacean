# Required check using the same regenerated crate, without its non-research tests.
{
  pkgs,
  bootstrapRoot,
  executor,
  demandPolicies,
  defaultObserver,
  defaultTrace,
}:
let
  targets = import ./executor-research-targets.nix;
  flags = pkgs.lib.concatMap (target: [
    "--test"
    target
  ]) targets;
  args = pkgs.lib.escapeShellArgs flags;
in
executor.overrideAttrs (_: {
  pname = "bootstrap-research";
  src = import ./executor-sources.nix {
    inherit (pkgs) lib;
    inherit bootstrapRoot;
    researchOnly = true;
  };
  CUESTACEAN_DEMAND_POLICIES = demandPolicies;
  CUESTACEAN_DEFAULT_OBSERVER = "${defaultObserver}/bin/cuestacean-default-observer";
  CUESTACEAN_DEFAULT_TRACE = "${defaultTrace}/bin/cuestacean-default-trace";
  # Keep the pinned CUE and Rust test tools inherited from the executor. Cargo's
  # default-profile check hook compiles what it tests; don't install any binaries.
  doCheck = true;
  dontBuild = true;
  preCheck = ''
    cargo fmt --check
    cargo clippy --offline ${args} -- -D warnings
    cargo test --offline --no-default-features ${args}
  '';
  cargoTestFlags = flags;
  installPhase = ''
    runHook preInstall
    touch "$out"
    runHook postInstall
  '';
})
