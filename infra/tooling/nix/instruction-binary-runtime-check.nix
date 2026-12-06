# Independent instruction binary-runtime verification.
{
  pkgs,
  bootstrapRoot,
  runtime,
  groupSources,
  operandSources,
  jsonExports,
  executor,
  legacyCodegenSeed,
  codegenSeed,
  defaultObserver,
  nativeInstructionCodegen,
  defaultTrace,
  exporterSources,
  specExporter,
  nativeCodegenCore,
  instructionCoreConsumer,
  instructionModuleConsumer,
  instructionRuntimeConsumerProbe,
  candidateCue ? null,
}:
let
  inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
  candidate = candidateCue != null;
  name =
    if candidate then
      "cue-v018-candidate-instruction-binary-runtime"
    else
      "cuestacean-native-instruction-binary-runtime-verification";
  # For the candidate, extraForbidden already includes the reviewed source drv.
  forbiddenSourceDrvs = if candidate then extraForbidden else " ${pkgs.cue.src.drvPath}";
  discardStagedBridge = pkgs.lib.optionalString candidate ''
    # The projected bridge is verifier setup, not part of the evidence tree.
    rm "$staged_bridge"
  '';
  materialization = import ./instruction-binary-runtime-materialize.nix {
    inherit bootstrapRoot;
  };
  oracleRoutes = import ./instruction-binary-runtime-oracle.nix {
    inherit
      pkgs
      candidate
      instructionCoreConsumer
      instructionModuleConsumer
      ;
    inherit bootstrapRoot;
    runtimeSources = runtime.sources;
    inherit groupSources operandSources;
  };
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
    if grep -Fx "$forbidden" ${runtime.buildClosure}/store-paths; then
      echo "forbidden Runtime construction dependency: $forbidden" >&2; exit 1
    fi
  done
  test "$(find ${runtime.sources} -type f | wc -l)" -eq 2
  test "$(find ${exporterSources} -type f | wc -l)" -eq 11
  mkdir -p "$out" "$PWD/probe/home"
  cd probe
  exporter=${specExporter}/bin/cuestacean-spec-export
  oracle=${goCue}/bin/cue
  compiler=${executor}/bin/bootstrap-codegen
  driver=${nativeCodegenCore}/bin/bootstrap-lower-codegen
  jq=${pkgs.jq}/bin/jq
  rustfmt=${pkgs.rustfmt}/bin/rustfmt
  for tool in "$exporter" "$oracle" "$compiler" "$driver" "$jq" "$rustfmt"; do
    test -f "$tool" && test -r "$tool" && test -x "$tool"
    case "$tool" in /*) ;; *) exit 1 ;; esac
  done
  native() { env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$@"; }
  cue() { env -i HOME="$PWD/home" PATH=/nonexistent "$oracle" "$@"; }
  query() { env -i HOME="$PWD/home" PATH=/nonexistent "$jq" "$@"; }
  json() { query -S .; }
  place() { cue import -f -p bootstrap -l "$1:" -o "$3" "$2"; }
  bounded() { for input in "$@"; do test "$(wc -c < "$input")" -le 65536; done; }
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
  adapter() {
    local target=$2
    cp "$1" "$target"
    chmod u+w "$target"
    shift 2
    for provider in "$@"; do
      printf '\n#Instruction%s: ' "''${provider%%=*}" >> "$target"
      cat "''${provider#*=}" >> "$target"
    done
  }
  ${pkgs.lib.removeSuffix "\n" oracleRoutes.setup}
  ${pkgs.lib.removeSuffix "\n" materialization.expectations}
  ${pkgs.lib.removeSuffix "\n" oracleRoutes.policy}
  ${pkgs.lib.removeSuffix "\n" materialization.materialize}
  ${pkgs.lib.removeSuffix "\n" (
    import ./instruction-binary-runtime-mutations.nix {
      inherit bootstrapRoot;
      runtimeSources = runtime.sources;
    }
  )}
  cmp canonical/runtime-forward-first.json ${runtime.artifact}/binary-runtime.json
  test "$(wc -c < canonical/runtime-forward-first.json)" -eq 1652
  test "$(wc -c < canonical/go-forward.json)" -eq 2286
  json < ${jsonExports}/lowering.json > canonical/bundle.json
  cmp canonical/bundle.json canonical/native-forward.json
  right=canonical/placed-right.cue; operand=canonical/placed-operand.cue
  group=canonical/placed-group.cue; binary=canonical/binary.cue; runtime=canonical/placed-runtime.cue
  consume_core() { policy forward; }
  ${instructionRuntimeConsumerProbe}
  ${pkgs.lib.removeSuffix "\n" (import ./instruction-binary-runtime-rejection-checks.nix)}
  ${discardStagedBridge}cp -R . "$out/evidence"
  rm -rf "$out/evidence/home"
  cp ${runtime.buildClosure}/store-paths "$out/native-build-paths"
  cp ${runtime.buildClosure}/registration "$out/native-build-registration"
  printf '%s\n' ${specExporter.drvPath} ${runtime.artifact.drvPath} > "$out/native-build-roots"
''
