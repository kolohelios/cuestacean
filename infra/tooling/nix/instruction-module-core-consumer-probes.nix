# Verification-only probes for the shared Module and Core gates.
{
  instructionModuleConsumerProbe = ''
    savedModule=$module; savedText=$text; savedFirst=$first; savedStep=$step
    printf '%s\n' 'package bootstrap' > absent.cue
    for absent in Text First Step Module; do
      module=$savedModule; text=$savedText; first=$savedFirst; step=$savedStep
      case "$absent" in Text) text=absent.cue ;; First) first=absent.cue ;; Step) step=absent.cue ;; Module) module=absent.cue ;; esac
      rm -f full-export-started
      set +e
      consume_module > "$absent-normal.json" 2> "$absent-normal.err"
      moduleStatus=$?
      set -e
      test "$moduleStatus" -eq 1
      moduleStatus=0
      (if consume_module; then exit 99; else exit 17; fi) > "$absent-if.json" 2> "$absent-if.err" || moduleStatus=$?
      test "$moduleStatus" -eq 17
      moduleStatus=0
      (consume_module || exit 17) > "$absent-or.json" 2> "$absent-or.err" || moduleStatus=$?
      test "$moduleStatus" -eq 17
      for mode in normal if or; do
        test ! -s "$absent-$mode.json" && test -s "$absent-$mode.err"
      done
      test ! -e full-export-started
    done
    module=$savedModule; text=$savedText; first=$savedFirst; step=$savedStep
    consume_module > module-recovered.json
    test -s module-recovered.json && test -e full-export-started
  '';
  instructionCoreConsumerProbe =
    { coreCases, jq }:
    ''
      savedCore=$core
      core=${coreCases}/instruction-core-cases.json
      consume_core > core-present.json
      test -s core-present.json
      ${jq}/bin/jq 'del(.cases.text.op)' "$core" > core-missing.json
      core="$PWD/core-missing.json"
      set +e
      consume_core > core-stopped-normal.json 2> core-stopped-normal.err
      coreStatus=$?
      set -e
      test "$coreStatus" -ne 0
      if consume_core > core-stopped-if.json 2> core-stopped-if.err; then exit 1; fi
      coreStatus=0
      consume_core > core-stopped-or.json 2> core-stopped-or.err || coreStatus=$?
      test "$coreStatus" -ne 0
      for mode in normal if or; do
        test ! -s "core-stopped-$mode.json" && test -s "core-stopped-$mode.err"
      done
      core=$savedCore
    '';
}
