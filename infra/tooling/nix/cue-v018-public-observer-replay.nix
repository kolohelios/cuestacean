# Standalone #401 consumer check; never a provider, seed input or required check.
{ nixpkgs }:
let
  lockedNixpkgs = "/nix/store/7sa2x9c9566lfxkaxs36n3z4yayl5cy4-source";
  pkgs = import lockedNixpkgs {
    system = "x86_64-linux";
    config = { };
    overlays = [ ];
  };
  oracleSources = ../../../bootstrap/oracles;
  reviewed = pkgs.cue;
  candidate = import ./cue-v018-candidate.nix { inherit pkgs; };
  reviewedObserver =
    (import ./default-oracles.nix {
      inherit oracleSources;
      codegenSeed = null;
    }).defaultObserver
      pkgs;
  candidateObserver = import ./cue-v018-candidate-observer.nix {
    inherit pkgs candidate;
    observerSource = oracleSources + "/default-observer";
  };
  testSource = ../../../bootstrap/executor/tests/default_observer.rs;
in
assert
  toString nixpkgs == lockedNixpkgs
  || throw "#401 public observer replay requires the locked Nixpkgs tree";
pkgs.runCommand "cue-v018-public-observer-replay"
  {
    nativeBuildInputs = [
      pkgs.rustc
      pkgs.stdenv.cc
    ];
    preferLocalBuild = true;
    allowSubstitutes = false;
  }
  ''
    set -euo pipefail
    src=${testSource}
    reviewedObserver=${reviewedObserver}/bin/cuestacean-default-observer
    candidateObserver=${candidateObserver}/bin/cuestacean-default-observer
    reviewedCue=${reviewed}/bin/cue
    candidateCue=${candidate}/bin/cue
    sha256sum --check <<EOF
    2649577bbf6d5a9f1766ce96b5d1079a71e0db727bf7720642adc9a1dd0d1662  $src
    f695f41dc0235c88834737c79625a785d4e3a9ec89798c57bc87fb5cd290b42a  $reviewedObserver
    bc023d24cffcbcf1bae7841c8c2ba256503742fcf0d3cd7cf368916cf26dbb8a  $candidateObserver
    e67cd476bb3e54cab81b60a3a041fdc969377d659001984368bfe28a77ec294a  $reviewedCue
    9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb  $candidateCue
    EOF
    rustc --edition=2024 --test --remap-path-prefix /nix/store=. "$src" -o observer-test
    run() {
      local mode=$1 observer=$2 cue=$3
      mkdir "$mode"
      printf 'Running %s Rust public observer consumer\n' "$mode"
      (
        cd "$mode"
        timeout -k 2s 80s env -i HOME="$PWD" TMPDIR="$PWD" LC_ALL=C CUE_REGISTRY=none \
          PATH="''${cue%/*}" CUESTACEAN_DEFAULT_OBSERVER="$observer" \
          ../observer-test --test-threads=1 2>stderr
        test ! -s stderr
      )
    }
    run reviewed "$reviewedObserver" "$reviewedCue"
    run candidate "$candidateObserver" "$candidateCue"
    mkdir "$out"
    printf '%s\n' 'Reviewed and candidate public observer tests passed independently.' > "$out/result.txt"
  ''
