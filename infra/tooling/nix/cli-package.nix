# Install only the public CLI from the bootstrap executor build.
{ pkgs, executor }:
pkgs.runCommand "cuestacean" { meta.mainProgram = "cuestacean"; } ''
  install -Dm755 ${executor}/bin/cuestacean "$out/bin/cuestacean"
''
