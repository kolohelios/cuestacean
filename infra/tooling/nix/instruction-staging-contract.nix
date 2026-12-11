# Audit the unmodified instruction staging fragment, not a Go semantics check.
{ pkgs, bootstrapRoot }:
let
  fragment = pkgs.writeText "instruction-staging-fragment.sh" (
    import ./instruction-verifier-oracle.nix { inherit pkgs; }
  );
in
pkgs.runCommand "cuestacean-instruction-staging-contract" { } ''
  mkdir "$out"
  env -i HOME="$PWD" TMPDIR="$TMPDIR" PATH=${
    pkgs.lib.makeBinPath [
      pkgs.coreutils
      pkgs.diffutils
      pkgs.gnugrep
    ]
  } \
    ${pkgs.bash}/bin/bash ${../test-instruction-staging-contract.sh} \
    ${fragment} ${bootstrapRoot + "/lowering-fragments.cue"} "$out/phases.tsv"
''
