# Set up the mixed JSON bundle's Go consumer without changing native producers.
{
  pkgs,
  goCue,
  toolingRoot,
  binaryTables,
  moduleText,
  instructionCoreConsumer,
  instructionModuleConsumer,
  canonicalConsumer,
}:
''
  set -euo pipefail
  export LC_ALL=C TZ=UTC
  # Import concrete native DATA into the existing Go-backed consumer,
  # never into the independent native constructor.
  cue import -p bootstrap -l '#InstructionBinaryTables:' \
    -o "$PWD/instruction-binary-tables.cue" \
    ${binaryTables}/instruction-binary-tables.json
  ${instructionCoreConsumer}
  ${instructionModuleConsumer}
  ${canonicalConsumer}
  export_policy() {
    case "$fixture" in
      lowering|tests/valid/lowering-left-twice|tests/valid/lowering-reverse) policy_gates || return ;;
    esac
    touch full-export-started
    cue export "$@"
  }
  cue import -p bootstrap -l '#InstructionModuleText:' \
    -o "$PWD/instruction-module-text.cue" \
    ${moduleText}/instruction-module-text.json
  cue() { ${goCue}/bin/cue "$@"; }
  jq() { ${pkgs.jq}/bin/jq "$@"; }
  source ${toolingRoot + "/slice-lower-provider.sh"}
  source ${toolingRoot + "/primary-minimum-provider.sh"}
  source ${toolingRoot + "/primary-control-minima-provider.sh"}
  source ${toolingRoot + "/pratt-minima-provider.sh"}
''
