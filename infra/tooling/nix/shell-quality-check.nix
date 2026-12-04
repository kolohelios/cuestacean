{ pkgs, root }:
pkgs.runCommand "cuestacean-shell-quality"
  {
    # The required workflow evaluates a Git-backed flake, so this snapshot
    # contains tracked files only. Discover shell files at the repository root.
    src = pkgs.lib.cleanSourceWith {
      src = pkgs.lib.cleanSource root;
      filter = path: type: !(type == "directory" && baseNameOf path == ".jj");
    };
    nativeBuildInputs = with pkgs; [
      bash
      coreutils
      findutils
      gnugrep
      shellcheck
      shfmt
    ];
  }
  ''
    cd "$src"
    bash infra/tooling/shell-quality.sh check-snapshot
    bash infra/tooling/test-shell-quality.sh "$src/infra/tooling/shell-quality.sh"
    touch "$out"
  ''
