# Test-only native policy artifacts and their independent Go CUE verifier.
{
  pkgs,
  bootstrapRoot,
  specExporter,
}:
let
  demandPolicyPairs = builtins.concatStringsSep " " [
    "demand-policy-schema:demand-policy"
    "demand-policy-schema:demand-policy-defer"
    "preference-projection-schema:preference-projection"
    "preference-projection-schema:preference-projection-defer"
  ];
  demandPolicySources = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.unions [
      (bootstrapRoot + "/spikes/demand-policy-schema.cue")
      (bootstrapRoot + "/spikes/demand-policy.cue")
      (bootstrapRoot + "/spikes/demand-policy-defer.cue")
      (bootstrapRoot + "/spikes/preference-projection-schema.cue")
      (bootstrapRoot + "/spikes/preference-projection.cue")
      (bootstrapRoot + "/spikes/preference-projection-defer.cue")
    ];
  };
  nativeDemandPolicies = pkgs.runCommand "cuestacean-native-demand-policies" { } ''
    set -euo pipefail
    mkdir -p "$out"
    for pair in ${demandPolicyPairs}; do
      schema="''${pair%%:*}"
      program="''${pair#*:}"
      env -i PATH=/nonexistent ${specExporter}/bin/cuestacean-spec-export \
        ${demandPolicySources}/spikes/"$schema.cue" \
        ${demandPolicySources}/spikes/"$program.cue" > first.json
      env -i PATH=/nonexistent ${specExporter}/bin/cuestacean-spec-export \
        ${demandPolicySources}/spikes/"$schema.cue" \
        ${demandPolicySources}/spikes/"$program.cue" > second.json
      cmp first.json second.json
      cp first.json "$out/$program.json"
    done
  '';
  nativeDemandPolicyBuildClosure = pkgs.closureInfo {
    # Derivation roots attest build inputs, not merely runtime references.
    rootPaths = [
      specExporter.drvPath
      nativeDemandPolicies.drvPath
    ];
  };
in
{
  inherit nativeDemandPolicies;
  verify =
    {
      jsonExports,
      executor,
      defaultObserver,
      defaultTrace,
      candidateCue ? null,
    }:
    let
      inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
      candidate = candidateCue != null;
      extraPaths = pkgs.lib.optionalString candidate (
        extraForbidden + " ${pkgs.cue} ${pkgs.cue.goModules} ${pkgs.cue.goModules.drvPath}"
      );
      name =
        if candidate then
          "cue-v018-candidate-demand-policies"
        else
          "cuestacean-native-demand-policies-verification";
    in
    pkgs.runCommand name
      {
        nativeBuildInputs = [
          goCue
          pkgs.jq
        ];
      }
      ''
        set -euo pipefail
        # These identities are forbidden only in the native construction
        # graph. This separate oracle/check package is not Go-CUE-free.
        for forbidden in ${pkgs.cue.drvPath} ${pkgs.cue.src}${extraPaths} ${jsonExports.drvPath} ${executor.drvPath} ${defaultObserver.drvPath} ${defaultTrace.drvPath}; do
          if grep -Fx "$forbidden" ${nativeDemandPolicyBuildClosure}/store-paths; then
            echo "forbidden bootstrap dependency: $forbidden" >&2; exit 1
          fi
        done
        for pair in ${demandPolicyPairs}; do
          schema="''${pair%%:*}"
          program="''${pair#*:}"
          cue export ${demandPolicySources}/spikes/"$schema.cue" \
            ${demandPolicySources}/spikes/"$program.cue" --out json | jq -S . > oracle.json
          cmp oracle.json ${nativeDemandPolicies}/"$program.json"
        done
        mkdir -p "$out"
        cp ${nativeDemandPolicyBuildClosure}/store-paths "$out/native-build-paths"
        cp ${nativeDemandPolicyBuildClosure}/registration "$out/native-build-registration"
        printf '%s\n' ${specExporter.drvPath} ${nativeDemandPolicies.drvPath} > "$out/native-build-roots"
      '';
}
