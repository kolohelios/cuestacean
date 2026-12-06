# Independent instruction module verification.
{
  pkgs,
  bootstrapRoot,
  module,
  canonicalSources,
  canonicalConsumer,
  exporterSources,
  instructionCoreConsumer,
  instructionModuleConsumer,
  instructionModuleInverse,
  instructionModuleConsumerProbe,
  moduleText,
  moduleControls,
  loweringVerification,
  unaryTables,
  rightField,
  rightOperand,
  operandCases,
  binaryRuntime,
  binaryTables,
  coreCases,
  jsonExports,
  executor,
  legacyCodegenSeed,
  codegenSeed,
  defaultObserver,
  nativeInstructionCodegen,
  defaultTrace,
  specExporter,
  nativeCodegenCore,
  candidateCue ? null,
}:
let
  inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
  candidate = candidateCue != null;
  name =
    if candidate then
      "cue-v018-candidate-instruction-module"
    else
      "cuestacean-native-instruction-module-verification";
  forbiddenSourceDrvs = if candidate then extraForbidden else " ${pkgs.cue.src.drvPath}";
  consumer =
    if candidate then
      import ./instruction-canonical-consumer.nix {
        inherit
          bootstrapRoot
          candidate
          coreCases
          unaryTables
          ;
        sources = canonicalSources;
      }
    else
      canonicalConsumer;
in
pkgs.runCommand name { } ''
  set -euo pipefail
  for forbidden in ${pkgs.cue} ${pkgs.cue.drvPath} ${pkgs.cue.src}${forbiddenSourceDrvs} \
    ${bootstrapRoot + "/schema.cue"} ${jsonExports} ${jsonExports.drvPath} \
    ${executor} ${executor.drvPath} \
    ${legacyCodegenSeed} ${legacyCodegenSeed.drvPath} \
    ${codegenSeed} ${codegenSeed.drvPath} \
    ${defaultObserver} ${defaultObserver.drvPath} \
    ${nativeInstructionCodegen} ${nativeInstructionCodegen.drvPath} \
    ${defaultTrace} ${defaultTrace.drvPath}; do
    if grep -Fx "$forbidden" ${module.buildClosure}/store-paths; then
      echo "forbidden Module construction dependency: $forbidden" >&2; exit 1
    fi
  done
  for dependency in ${moduleText.drvPath} ${moduleControls.drvPath}; do
    grep -Fx "$dependency" ${module.buildClosure}/store-paths
  done
  # Inspect actual scripts/selected paths, not invented cohort metadata.
  for artifact in ${moduleText}/instruction-module-text.json \
    ${moduleControls}/first.json ${moduleControls}/step.json; do
    grep -F "$artifact" ${module.artifact.drvPath}
    grep -F "$artifact" ${loweringVerification.drvPath}
  done
  grep -F '${module.artifact}/module.json' ${loweringVerification.drvPath}
  test "$(find ${module.sources} -type f | wc -l)" -eq 2
  test "$(find ${exporterSources} -type f | wc -l)" -eq 11
  mkdir -p "$out" "$PWD/probe/home"
  cd probe
  exporter=${specExporter}/bin/cuestacean-spec-export
  oracle=${goCue}/bin/cue
  compiler=${executor}/bin/bootstrap-codegen
  driver=${nativeCodegenCore}/bin/bootstrap-lower-codegen
  jq=${pkgs.jq}/bin/jq
  for tool in "$exporter" "$oracle" "$compiler" "$driver" "$jq"; do
    test -f "$tool" && test -r "$tool" && test -x "$tool"
    case "$tool" in /*) ;; *) exit 1 ;; esac
  done
  cue() { printf '%s\n' -- invocation "$@" >> actual-arguments; env -i HOME="$PWD/home" PATH=/nonexistent "$oracle" "$@"; }
  query() { env -i HOME="$PWD/home" PATH=/nonexistent "$jq" "$@"; }
  json() { query -S .; }
  native() { env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$@"; }
  place() { cue import -f -p bootstrap -l "$1:" -o "$3" "$2"; }
  bounded() { for file in "$@"; do test "$(wc -c < "$file")" -le 65536; done; }
  pair() {
    bounded "$1" "$2"
    test "$(($(wc -c < "$1") + $(wc -c < "$2")))" -le 65536
    for order in forward reverse; do
      for repeat in first second; do
        inputs=("$1" "$2")
        if test "$order" = reverse; then inputs=("$2" "$1"); fi
        native "''${inputs[@]}" > "$3-$order-$repeat.json"
        bounded "$3-$order-$repeat.json"
        cmp "$3-forward-first.json" "$3-$order-$repeat.json"
      done
    done
  }
  ${pkgs.lib.removeSuffix "\n" (
    import ./instruction-module-oracle.nix {
      inherit instructionCoreConsumer instructionModuleConsumer instructionModuleInverse;
      inherit pkgs bootstrapRoot candidate;
      moduleSources = module.sources;
      canonicalConsumer = consumer;
      inherit unaryTables;
      inherit rightField;
      inherit rightOperand;
      inherit operandCases;
      inherit binaryRuntime;
      inherit binaryTables;
      instructionModule = module.artifact;
      inherit moduleText;
      inherit moduleControls;
    }
  )}
  ${pkgs.lib.removeSuffix "\n" (
    import ./instruction-module-materialize.nix {
      inherit bootstrapRoot;
    }
  )}
  ${pkgs.lib.removeSuffix "\n" (
    import ./instruction-module-mutations.nix {
      inherit bootstrapRoot;
      moduleSources = module.sources;
    }
  )}
  cmp canonical/module-forward-first.json ${module.artifact}/module.json
  cmp canonical/text-forward-first.json ${moduleText}/instruction-module-text.json
  cmp canonical/first-forward-first.json ${moduleControls}/first.json
  cmp canonical/step-forward-first.json ${moduleControls}/step.json
  json < ${jsonExports}/lowering.json > published-policy.json
  cmp published-policy.json canonical/native-policy.json
  # Arbitrary helper/root names and unrelated filenames remain ordinary inputs.
  substitute canonical/owner.cue arbitrary.cue --replace-fail '#InstructionModuleText' '#Words' --replace-fail '#InstructionModuleFirst' '#Begin' --replace-fail '#InstructionModuleStep' '#Move' --replace-fail '#InstructionModule:' '#Program:'
  substitute canonical/adapter.cue unrelated.cue --replace-fail '#InstructionModuleText' '#Words' --replace-fail '#InstructionModuleFirst' '#Begin' --replace-fail '#InstructionModuleStep' '#Move' --replace-fail $'#InstructionModule\n' $'#Program\n'
  pair arbitrary.cue unrelated.cue renamed
  cmp renamed-forward-first.json canonical/module-forward-first.json
  ${pkgs.lib.removeSuffix "\n" (
    import ./instruction-module-canonical-checks.nix {
      inherit instructionModuleConsumerProbe;
      inherit bootstrapRoot candidate;
      inherit canonicalSources;
      inherit coreCases;
      inherit unaryTables;
    }
  )}
  ${pkgs.lib.removeSuffix "\n" (
    import ./instruction-module-rejection-checks.nix {
      inherit bootstrapRoot candidate unaryTables;
    }
  )}
  ${pkgs.lib.optionalString candidate "rm \"$staged_bridge\"\n"}cp -R . "$out/evidence"
  rm -rf "$out/evidence/home"
  cp ${module.buildClosure}/store-paths "$out/native-build-paths"
  cp ${module.buildClosure}/registration "$out/native-build-registration"
  printf '%s\n' ${specExporter.drvPath} ${module.artifact.drvPath} > "$out/native-build-roots"
''
