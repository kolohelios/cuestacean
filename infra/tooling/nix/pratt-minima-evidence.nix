# Functional evidence is reusable independently of the producer attestations.
{
  pkgs,
  bootstrapRoot,
  toolingRoot,
  specExporter,
  nativePrattCodegen,
  jsonExports,
  indexMinimum,
  sliceMinimum,
  candidateCue ? null,
}:
let
  fixtures = [
    "pratt"
    "file-pratt"
    "tests/valid/pratt-no-slices"
    "tests/valid/pratt-slice-high-minimum"
    "tests/valid/pratt-no-selectors"
    "tests/valid/pratt-no-index"
    "tests/valid/pratt-index-high-minimum"
    "tests/valid/pratt-right"
  ];
  baselines = map (key: bootstrapRoot + "/generated/${baseNameOf key}.rs") fixtures;
  sources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions (
      map (name: bootstrapRoot + "/${name}.cue") (
        [
          "schema"
          "pratt-fragments"
          "pratt-index-minimum-input"
          "pratt-index-minimum-input-root"
          "pratt-slice-minimum-input"
          "pratt-slice-minimum-input-root"
        ]
        ++ fixtures
      )
      ++ baselines
    );
  };
  lane =
    candidateCue:
    let
      inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue;
      verifierScript = import ./minima-verifier-script.nix {
        inherit pkgs candidateCue;
        script = toolingRoot + "/test-pratt-minima.sh";
      };
      name =
        if candidateCue == null then
          "cuestacean-pratt-minima-evidence"
        else
          "cue-v018-candidate-pratt-minima-evidence";
    in
    {
      inherit verifierScript;
      evidence = pkgs.runCommand name { } ''
        set -euo pipefail
        mkdir -p "$out"
        ${pkgs.bash}/bin/bash ${verifierScript} \
          ${goCue}/bin/cue ${pkgs.jq}/bin/jq \
          ${specExporter}/bin/cuestacean-spec-export \
          ${nativePrattCodegen}/bin/bootstrap-pratt-codegen \
          ${pkgs.rustfmt}/bin/rustfmt ${jsonExports} \
          ${sources} ${toolingRoot + "/pratt-minima-provider.sh"} \
          ${indexMinimum}/pratt-index-minimum.json \
          ${sliceMinimum}/pratt-slice-minimum.json "$out"
      '';
    };
in
{
  inherit sources baselines;
  inherit (lane candidateCue) evidence verifierScript;
  reviewedEvidence = (lane null).evidence;
}
