{
  pkgs,
  shakaPackage,
  workflowPackages,
  bootstrapJson,
  demandPolicies,
  defaultObserver,
  defaultTrace,
}:
{
  # CI orchestrates validation; compilers and oracles used by the
  # checks are explicit sandbox inputs, not developer-shell inputs.
  ci = pkgs.mkShellNoCC {
    packages = [
      shakaPackage
      pkgs.jujutsu
      pkgs.git
      pkgs.cue
      pkgs.just
      pkgs.typos
      pkgs.actionlint
      pkgs.shellcheck
      pkgs.shfmt
      pkgs.taplo
      pkgs.bash
      pkgs.coreutils
      pkgs.findutils
    ];
  };
  default = pkgs.mkShell {
    CUESTACEAN_BOOTSTRAP_JSON = bootstrapJson;
    CUESTACEAN_DEMAND_POLICIES = demandPolicies;
    CUESTACEAN_DEFAULT_OBSERVER = "${defaultObserver}/bin/cuestacean-default-observer";
    CUESTACEAN_DEFAULT_TRACE = "${defaultTrace}/bin/cuestacean-default-trace";
    packages = [
      pkgs.cue
      pkgs.jq
      pkgs.bats
      pkgs.python3
      pkgs.time
      pkgs.rustc
      pkgs.cargo
      pkgs.rustfmt
      pkgs.clippy
      pkgs.actionlint
      pkgs.shellcheck
      pkgs.shfmt
      pkgs.taplo
    ]
    ++ workflowPackages;

    # The shared tooling includes a monorepo-only shaka shim.
    shellHook = ''
      export PATH="${shakaPackage}/bin:$PATH"
    '';
  };
}
