# Verify file and vet profile overlays against the independent Go oracle.
{
  pkgs,
  bootstrapRoot,
  testScript,
  loweringPolicy,
  fileProfile,
  vetProfile,
  specExporter,
  prattCodegen,
  jsonExports,
}:
let
  sources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions [
      (bootstrapRoot + "/compose-policy.jq")
      (bootstrapRoot + "/native-policy-package.cue")
      (bootstrapRoot + "/schema.cue")
      (bootstrapRoot + "/pratt-profile-oracle.cue")
      (bootstrapRoot + "/file-pratt-lowering.cue")
      (bootstrapRoot + "/vet-pratt-lowering.cue")
    ];
  };
in
pkgs.runCommand "cuestacean-pratt-profile-verification" { } ''
  set -euo pipefail
  schema=${bootstrapRoot + "/schema.cue"}
  gate=${bootstrapRoot + "/pratt-profile-oracle.cue"}
  base=${loweringPolicy}/pratt-lowering.json
  verify() {
    local owner=$1 assembled=$2
    ${pkgs.cue}/bin/cue export "$schema" "$gate" "$owner" "$base" > first.json
    ${pkgs.cue}/bin/cue export "$base" "$owner" "$gate" "$schema" > reverse.json
    cmp "$assembled" first.json
    ${pkgs.jq}/bin/jq --indent 4 -S . reverse.json > reverse-sorted.json
    cmp "$assembled" reverse-sorted.json
  }
  verify ${bootstrapRoot + "/file-pratt-lowering.cue"} ${fileProfile}/file-pratt-lowering.json
  verify ${bootstrapRoot + "/vet-pratt-lowering.cue"} ${vetProfile}/vet-pratt-lowering.json
  ${pkgs.bash}/bin/bash ${testScript} \
    ${pkgs.cue}/bin/cue ${pkgs.jq}/bin/jq ${specExporter}/bin/cuestacean-spec-export \
    ${prattCodegen}/bin/bootstrap-pratt-codegen \
    "$base" ${sources} ${jsonExports}/file-pratt.json ${jsonExports}/vet-primary.json "$out"
''
