{
  pkgs,
  provider,
  suite,
}:
pkgs.runCommand "cuestacean-slice-lower-provider-bats"
  {
    nativeBuildInputs = [ pkgs.coreutils ];
    SLICE_LOWER_PROVIDER = provider;
    CUE_BIN = "${pkgs.cue}/bin/cue";
    JQ_BIN = "${pkgs.jq}/bin/jq";
  }
  ''
    ${pkgs.bats}/bin/bats --tap ${suite}
    touch "$out"
  ''
