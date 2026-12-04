# Evaluate only output paths from an already-realized, locked Nixpkgs tree.
# Do not realize derivations here (including either CUE package).
{
  nixpkgs,
  system ? builtins.currentSystem,
}:
let
  pkgs = import nixpkgs {
    inherit system;
    config = { };
    overlays = [ ];
  };
  candidate = import ../nix/cue-v018-candidate.nix { inherit pkgs; };
in
builtins.concatStringsSep "\n" [
  "${pkgs.python3}/bin/python3"
  "${pkgs.nix}/bin/nix"
  (toString pkgs.cue.src)
  (toString candidate.src)
]
