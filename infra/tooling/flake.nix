{
  description = "Cuestacean development and validation tools";

  inputs = {
    kolohelios-nix.url = "https://flakehub.com/f/kolohelios/kolohelios-nix/*.tar.gz";
    nixpkgs.follows = "kolohelios-nix/nixpkgs";
    shaka.url = "https://flakehub.com/f/kolohelios/shaka/*.tar.gz";
  };

  outputs =
    {
      kolohelios-nix,
      shaka,
      ...
    }:
    let
      filePrattFixtures = [
        "file-primary"
        "file-pratt"
      ];
      filePrattNames = builtins.concatStringsSep " " filePrattFixtures;
      # Vet overlay is a consumer input, not canonical native-policy evidence.
      vetPrattFixtures = [
        "vet-primary"
        "vet-primary-high-minimum"
      ];
      vetPrattNames = builtins.concatStringsSep " " vetPrattFixtures;
      scannerFixtures = [
        "file-label"
        "package-label"
        "package-reference"
        "package-disjunction"
        "package-preference"
        "file-colon"
        "file-boundary"
        "file-tail"
        "selector-open"
        "slice-separator"
        "selector-identifier"
        "record-open"
        "conjunction-open"
        "record-close"
        "record-label"
        "record-colon"
        "record-tail"
        "tests/valid/bound-inclusive-only"
        "index-close"
        "list-open"
        "list-close"
        "list-tail"
        "list-ellipsis"
        "list-ellipsis-close"
        "call-open"
        "whitespace"
        "after-operand"
        "after-word-operator"
        "group-open"
        "group-close"
        "negation-prefix"
        "not-prefix"
        "bound-prefix"
        "infix"
        "decimal"
        "integer-literal"
        "identifier"
        "string-literal"
        "tests/valid/string-no-unicode"
        "tests/valid/string-no-wide"
        "tests/valid/string-nested"
        "tests/valid/scanner-predicates"
        "tests/valid/scanner-repeat"
        "tests/valid/repeat-scopes"
        "tests/valid/repeat-zero"
        "tests/valid/repeat-fuel"
        "tests/valid/repeat-fuel-over"
        "tests/valid/string-unrolled"
        "tests/valid/scanner-horizontal"
        "tests/valid/scanner-stalled"
        "tests/valid/scanner-advance"
        "tests/valid/scanner-decimal-permissive"
        "tests/valid/scanner-reject"
        "tests/valid/scanner-state"
        "tests/valid/scanner-lookahead"
        "tests/valid/scanner-char-break"
      ];
      scannerNames = builtins.concatStringsSep " " scannerFixtures;
      builderFixtures = [
        "ast-program"
        "ast-atom"
        "ast-integer"
        "ast-text"
        "ast-binary"
        "ast-ternary"
        "ast-unary"
        "ast-record-field"
        "tests/valid/ast-program-v2"
        "tests/valid/ast-escaped"
        "tests/valid/ast-duplicate"
      ];
      builderNames = builtins.concatStringsSep " " builderFixtures;
      builderExportFixtures = builderFixtures ++ [ "tests/valid/ast-literal" ];
      builderExportNames = builtins.concatStringsSep " " builderExportFixtures;
      prattFixtures = [
        "slice-control"
        "tests/valid/slice-control-lower-one"
        "tests/valid/slice-control-tail"
        "conjunction-control"
        "tests/valid/conjunction-control-reverse"
        "tests/valid/conjunction-control-tail"
        "list-control"
        "tests/valid/list-control-homogeneous"
        "record-control"
        "tests/valid/record-control-homogeneous"
        "tests/valid/record-control-reverse"
        "tests/valid/record-control-scalars"
        "tests/valid/list-control-reverse"
        "tests/valid/list-control-scalars"
        "tests/valid/list-control-stalled"
        "tests/valid/list-control-unfinished"
        "primary"
        "record-primary"
        "conjunction-primary"
        "tests/valid/conjunction-primary-high-minimum"
        "tests/valid/primary-no-conjunction"
        "tests/valid/record-primary-high-minimum"
        "tests/valid/primary-no-records"
        "tests/valid/primary-nested"
        "tests/valid/primary-return"
        "tests/valid/primary-return-empty"
        "tests/valid/pratt-return-loop"
        "tests/valid/primary-bound-high-minimum"
        "tests/valid/primary-no-calls"
        "tests/valid/primary-call-high-minimum"
        "tests/valid/primary-no-lists"
        "tests/valid/primary-no-atoms"
        "tests/valid/primary-high-minimum"
        "tests/valid/primary-low-negation"
        "tests/valid/primary-cross-phase"
        "pratt"
        "tests/valid/pratt-no-selectors"
        "tests/valid/pratt-no-slices"
        "tests/valid/pratt-slice-high-minimum"
        "tests/valid/pratt-no-index"
        "tests/valid/pratt-index-high-minimum"
        "tests/valid/pratt-right"
        "tests/valid/pratt-stalled"
        "tests/valid/pratt-invalid-state"
        "tests/valid/pratt-overflow"
      ];
      prattNames = builtins.concatStringsSep " " prattFixtures;
      unifyFixtures = [
        "list-slice"
        "tests/valid/list-slice-identity"
        "index"
        "tests/valid/index-zero"
        "record-index"
        "record-length"
        "tests/valid/record-index-zero"
        "lower-exclusive-bound"
        "upper-exclusive-bound"
        "tests/valid/exclusive-reversed"
        "list-index"
        "tests/valid/list-index-zero"
        "length-control"
        "list-length-control"
        "tests/valid/list-length-zero"
        "string-length-control"
        "tests/valid/length-zero"
        "unify"
        "sum"
        "equal"
        "not-equal"
        "less"
        "less-equal"
        "greater"
        "greater-equal"
        "logical-and"
        "logical-or"
        "logical-not"
        "json-output"
        "integer-output"
        "tests/valid/output-zero"
        "lower-bound"
        "upper-bound"
        "tests/valid/bound-reversed"
        "tests/valid/unary-bound-endpoints"
        "negate-control"
        "difference-control"
        "product-control"
        "divide-control"
        "modulo-control"
        "quotient-control"
        "remainder-control"
        "tests/valid/not-true"
        "tests/valid/control-default"
        "tests/valid/unary-conditions"
        "tests/valid/integer-literals"
        "tests/valid/logic-false"
        "tests/valid/less-false"
        "tests/valid/equal-false"
        "tests/valid/sum-right"
        "tests/valid/unify-right"
        "tests/valid/unify-scoped"
      ];
      unifyNames = builtins.concatStringsSep " " unifyFixtures;
      loweringFixtures = [
        "lowering"
        "pratt-lowering"
        "unify-lowering"
        "ast-lowering"
        "scan-lowering"
        "meta-lowering"
        "tests/valid/lowering-bindings"
        "tests/valid/lowering-identifier"
        "tests/valid/meta-driver-keys"
        "tests/valid/lowering-numbers"
        "tests/valid/lowering-select"
        "tests/valid/lowering-left-twice"
        "tests/valid/lowering-escaped"
        "tests/valid/lowering-reverse"
        "tests/valid/lowering-module-escaped"
        "tests/valid/lowering-collections"
      ];
      loweringNames = builtins.concatStringsSep " " loweringFixtures;
      exportFixtures = [
        "literal"
        "addition"
        "subtraction"
        "negation"
        "multiplication"
        "division"
        "unification"
        "int-constraint"
        "bounds"
        "exclusive-bounds"
        "booleans"
        "strings"
        "string-length"
        "lists"
        "list-length"
        "list-expressions"
        "conjunction"
        "conjunction-conflict"
        "record-expressions"
        "mixed-collections"
        "mixed-unify"
        "mixed-conflict"
        "nested-records"
        "nested-records-unify"
        "nested-records-conflict"
        "nested-records-scalar-conflict"
        "nested-lists"
        "records"
        "records-unify"
        "records-index"
        "records-length"
        "records-equal"
        "records-logical"
        "records-conflict"
        "records-fields-conflict"
        "list-indexing"
        "list-slicing"
        "optional-slices"
        "optional-slices-domain"
        "optional-slices-range"
        "list-slicing-range"
        "list-slicing-domain"
        "collection-index"
        "selectors"
        "collection-index-record"
        "tests/valid/lists-unify"
        "tests/valid/lists-capacity"
        "tests/valid/lists-equal"
        "concatenation"
        "equality"
        "inequality"
        "ordering"
        "ordering-text"
        "logic-and"
        "logic-or"
        "not"
        "null"
        "top"
        "top-null"
        "tests/valid/equality-mixed"
        "tests/valid/strings-empty"
        "tests/valid/strings-equal"
        "tests/valid/strings-incomplete"
        "tests/valid/strings-conflict"
        "tests/valid/strings-mixed"
        "evaluation"
        "grammar"
        "vet-grammar"
        "tests/valid/grammar-no-brackets"
        "tests/valid/evaluation-left-twice"
        "tests/valid/pratt-lowering-no-increment"
        "tests/valid/unify-lowering-permissive"
        "tests/valid/integer-kernel-alternate"
        "tests/valid/division-kernel-alternate"
        "tests/valid/unify-equality-probe"
        "tests/valid/ast-lowering-forced"
        "tests/valid/scan-lowering-unicode"
        "tests/valid/meta-lowering-forced"
        "tests/valid/meta-driver-previous"
        "tests/valid/ast-literal"
      ]
      ++ filePrattFixtures
      ++ [
        "file-pratt-lowering"
        "vet-pratt-lowering"
      ]
      ++ vetPrattFixtures
      ++ scannerFixtures
      ++ builderFixtures
      ++ prattFixtures
      ++ unifyFixtures
      ++ loweringFixtures;
      fixtureNames = builtins.concatStringsSep " " exportFixtures;
      # Verification of the real consumer functions, not a native input/seed.
      # The all-left context would conceal an absent provider without isolation.
      rightFieldConsumerProbe = ''
        printf '%s\n' 'package bootstrap' '#InstructionLowering & {' \
          'cases:{binaryRuntime:{parts:[_,_,_,_,{value:{value:{field:"left"}}},_]}}' \
          'cases:{sum:{args:[_,{value:{value:{field:"left"}}}]}}' \
          'cases:{less:{args:[_,{value:{value:{field:"left"}}}]}}' \
          'cases:{lessEqual:{args:[_,{value:{value:{field:"left"}}}]}}' \
          'cases:{greater:{args:[_,{value:{value:{field:"left"}}}]}}' \
          'cases:{greaterEqual:{args:[_,{value:{value:{field:"left"}}}]}}' \
          'cases:{notEqual:{args:[_,{value:{value:{field:"left"}}}]}}' \
          'cases:{remainder:{args:[_,{value:{value:{field:"left"}}}]}}' \
          'cases:{unify:{parts:[_,{args:[_,{value:{value:{field:"left"}}}]},_]}}' \
          '}' > right-backfill.cue
        savedRight=$right
        right=${../../bootstrap/instruction-right-field.cue}
        consume_right > right-backfill-positive.json
        test -s right-backfill-positive.json
        printf '%s\n' 'package bootstrap' '#InstructionRightField:{}' > right-missing.cue
        right=right-missing.cue
        if consume_right > right-stopped.json 2> right-stopped.err; then exit 1; fi
        test ! -s right-stopped.json && test -s right-stopped.err
        rightStatus=0
        consume_right > right-stopped-or.json 2> right-stopped-or.err || rightStatus=$?
        test "$rightStatus" -ne 0
        test ! -s right-stopped-or.json && test -s right-stopped-or.err
        right=$savedRight
      '';
      # The dependent operand must be complete before ANY policy/context is loaded.
      instructionOperandConsumer = ''
        group=${../../bootstrap/instruction-operand-cases.cue}
        group_gate() { cue export "$schema" "$bridge" "$right" "$operand" "$group" -e '#InstructionOperandCases' > /dev/null; }
        operand=${../../bootstrap/instruction-right-operand.cue}
        operand_gate() { cue export "$schema" "$bridge" "$right" "$operand" -e '#InstructionRightOperand' > /dev/null; }
        right_gate() {
          cue export "$schema" "$bridge" "$right" -e '#InstructionRightField' > /dev/null || return
          operand_gate || return
          group_gate
        }
        ${instructionRuntimeConsumer}
      '';
      # Only completeness/types: identity comes from closed selection or raw owners.
      instructionModuleConsumer = ''
        module=${../../bootstrap/instruction-module.cue}
        module_gate() {
          local helper
          for helper in InstructionModuleText InstructionModuleFirst InstructionModuleStep InstructionModule; do
            cue export ${../../bootstrap/instruction-module-schema.cue} "$module" "$@" \
              -e "#$helper" > /dev/null || return
          done
        }
      '';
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
      instructionModuleInverse = ''
        restore_module() {
          awk -v owner=${../../bootstrap/instruction-module.cue} '
            BEGIN {
              while ((getline line < owner) > 0) {
                if (line ~ /^\tmodule:/) copying = 1
                if (copying) body = body line "\n"
                if (copying && line == "\t}]") break
              }
            }
            /^#InstructionModule: close\(\{module: _\}\)$/ { skip = 1; next }
            skip && /^$/ { skip = 0; next }
            /^\tmodule: #InstructionModule.module$/ { printf "%s", body; next }
            { print }
          ' "$1" > "$2"
        }
      '';
      instructionRuntimeConsumer = ''
        ${instructionModuleConsumer}
        runtime=${../../bootstrap/instruction-binary-runtime.cue}
        runtime_gate() { cue export "$schema" "$bridge" "$right" "$operand" "$group" "$1" "$runtime" -e '#InstructionBinaryRuntime' > /dev/null; }
      '';
      instructionRuntimeConsumerProbe = ''
        savedRuntime=$runtime
        printf '%s\n' 'package bootstrap' '#InstructionBinaryRuntime:{}' > runtime-missing.cue
        runtime=runtime-missing.cue
        rm -f full-export-started
        set +e
        consume_core > runtime-stopped-normal.json 2> runtime-stopped-normal.err
        runtimeStatus=$?
        set -e
        test "$runtimeStatus" -eq 1
        runtimeStatus=0
        (if consume_core; then exit 99; else exit 17; fi) > runtime-stopped-if.json 2> runtime-stopped-if.err || runtimeStatus=$?
        test "$runtimeStatus" -eq 17
        runtimeStatus=0
        (consume_core || exit 17) > runtime-stopped-or.json 2> runtime-stopped-or.err || runtimeStatus=$?
        test "$runtimeStatus" -eq 17
        for mode in normal if or; do
          test ! -s "runtime-stopped-$mode.json" && test -s "runtime-stopped-$mode.err"
        done
        test ! -e full-export-started
        runtime=$savedRuntime
        consume_core > runtime-recovery.json
        test -s runtime-recovery.json && test -e full-export-started
      '';
      instructionGroupConsumerProbe = ''
        savedGroup=$group
        printf '%s\n' 'package bootstrap' '#InstructionOperandCases:{}' > group-missing.cue
        group=group-missing.cue
        rm -f full-export-started
        set +e
        consume_operand > group-stopped-normal.json 2> group-stopped-normal.err
        groupStatus=$?
        set -e
        test "$groupStatus" -ne 0
        if consume_operand > group-stopped-if.json 2> group-stopped-if.err; then exit 1; fi
        groupStatus=0
        consume_operand > group-stopped-or.json 2> group-stopped-or.err || groupStatus=$?
        test "$groupStatus" -ne 0
        for mode in normal if or; do
          test ! -s "group-stopped-$mode.json" && test -s "group-stopped-$mode.err"
        done
        test ! -e full-export-started
        group=$savedGroup
      '';
      # Verification-only source inverse; never a constructor or answer provider.
      instructionGroupInverse = ''
        ${instructionModuleInverse}
        restore_runtime() {
          awk -v owner=${../../bootstrap/instruction-binary-runtime.cue} '
            BEGIN {
              while ((getline line < owner) > 0) {
                if (line ~ /^\tlet L = /) forward = 1
                if (line ~ /^\top: /) {
                  forward = 0; body = "\t\tbinaryRuntime: {" substr(line, 2) "\n"; continue
                }
                if (forward) declarations = declarations line "\n"
                if (line == "\t]") { body = body "\t\t]}\n"; break }
                if (body != "") body = body "\t" line "\n"
              }
            }
            /^#InstructionBinaryRuntimeShape:/ { shape = 1; next }
            shape && /^\/\/ Executable recursion/ { shape = 0 }
            shape { next }
            /^#InstructionLowering: / { print; printf "%s", declarations; next }
            /^\tcases: \{/ { cases = 1 }
            cases && /^\t\tbinaryRuntime:/ { printf "%s", body; next }
            cases && /^\t\t[^:]+:[[:space:]]*_$/ { sub(/:[[:space:]]*_$/, ": _") }
            { print }
          ' "$1" > "$2"
        }
        restore_group() {
          awk -v owner=${../../bootstrap/instruction-operand-cases.cue} '
            BEGIN {
              while ((getline line < owner) > 0) {
                if (line ~ /^\tlet L = /) left = line
                if (line == "\tcases: {") { cases = 1; continue }
                if (line == "\t}") cases = 0
                if (cases) {
                  if (line ~ /^\t\t[a-zA-Z]+:/) { key = line; sub(/:.*/, "", key); sub(/^\t\t/, "", key) }
                  body[key] = body[key] line "\n"
                }
              }
            }
            /^#InstructionOperandCases: close\(\{/ { shape = 1; next }
            shape && /^\/\/ Executable recursion/ { shape = 0 }
            shape { next }
            /^\tlet L = #InstructionOperandCases.leftOperand$/ { print left; next }
            /^\t\t#InstructionOperandCases.cases$/ { next }
            /^\t\t(sum|less|lessEqual|greater|greaterEqual|notEqual|remainder|unify):[[:space:]]*_$/ {
              key = $0; sub(/:.*/, "", key); sub(/^\t\t/, "", key); printf "%s", body[key]; next
            }
            { print }
          ' "$1" > "$2"
        }
      '';
      instructionOperandConsumerProbe = ''
        savedOperand=$operand
        printf '%s\n' 'package bootstrap' '#InstructionRightOperand:{}' > operand-missing.cue
        operand=operand-missing.cue
        rm -f full-export-started
        set +e
        consume_operand > operand-stopped-normal.json 2> operand-stopped-normal.err
        operandStatus=$?
        set -e
        test "$operandStatus" -ne 0
        if consume_operand > operand-stopped-if.json 2> operand-stopped-if.err; then exit 1; fi
        operandStatus=0
        consume_operand > operand-stopped-or.json 2> operand-stopped-or.err || operandStatus=$?
        test "$operandStatus" -ne 0
        for mode in normal if or; do
          test ! -s "operand-stopped-$mode.json" && test -s "operand-stopped-$mode.err"
        done
        test ! -e full-export-started
        operand=$savedOperand
        ${instructionGroupConsumerProbe}
      '';
      # Consumer-only validation: no policy schema/context may complete core DATA.
      instructionCoreConsumer = ''
        core=${../../bootstrap/instruction-core-cases.cue}
        coreShape=${../../bootstrap/instruction-core-cases-schema.cue}
        core_gate() { cue export "$coreShape" "$core" > /dev/null; }
      '';
      instructionCoreConsumerProbe = pkgs: ''
        savedCore=$core
        core=${nativeInstructionCoreCases pkgs}/instruction-core-cases.json
        consume_core > core-present.json
        test -s core-present.json
        ${pkgs.jq}/bin/jq 'del(.cases.text.op)' "$core" > core-missing.json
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
      # Shared actual production boundary, also executed by the independent verifier.
      instructionCanonicalConsumer = pkgs: sources: ''
        policy_gates() {
          module_gate "''${moduleProviders[@]}" || return
          core_gate || return
          cue export ${sources}/schema.cue ${sources}/lowering-fragments.cue "$rightProvider" -e '#InstructionRightField' > /dev/null || return
          cue export ${sources}/schema.cue ${sources}/lowering-fragments.cue "$rightProvider" "$operand" -e '#InstructionRightOperand' > /dev/null || return
          cue export ${sources}/schema.cue ${sources}/lowering-fragments.cue "$rightProvider" "$operand" "$group" -e '#InstructionOperandCases' > /dev/null || return
          cue export ${sources}/schema.cue ${sources}/lowering-fragments.cue "$PWD/instruction-binary-tables.cue" -e '#InstructionBinaryTables' > /dev/null || return
          cue export ${sources}/schema.cue ${sources}/lowering-fragments.cue "$rightProvider" "$operand" "$group" "$PWD/instruction-binary-tables.cue" "$runtime" -e '#InstructionBinaryRuntime' > /dev/null || return
        }
        export_instruction() {
          test "$#" -eq 0 || return 2
          local module="$PWD/instruction-module.cue"
          local core=${nativeInstructionCoreCases pkgs}/instruction-core-cases.json
          local coreShape=${../../bootstrap/instruction-core-cases-schema.cue}
          local rightProvider="$PWD/instruction-right-field.cue"
          local operand="$PWD/instruction-right-operand.cue"
          local group="$PWD/instruction-operand-cases.cue"
          local runtime="$PWD/instruction-binary-runtime.cue"
          local moduleProviders=("$PWD/instruction-module-text.cue" "$PWD/instruction-module-first.cue" "$PWD/instruction-module-step.cue")
          local inputs=(${sources}/schema.cue ${sources}/lowering-fragments.cue
            "$core" "$rightProvider" "$operand" "$group" "$runtime"
            "$PWD/instruction-binary-tables.cue" ${nativeInstructionUnaryTables pkgs}/instruction-unary-tables.json
            "$module" "''${moduleProviders[@]}" ${sources}/lowering.cue)
          policy_gates || return
          touch full-export-started
          cue export "''${inputs[@]}"
        }
      '';
      instructionCanonicalVerification =
        pkgs: sources:
        import ./nix/instruction-canonical-checks.nix {
          inherit
            sources
            instructionCoreConsumer
            instructionModuleConsumer
            rightFieldConsumerProbe
            instructionOperandConsumerProbe
            instructionRuntimeConsumerProbe
            ;
          bootstrapRoot = ../../bootstrap;
          canonicalConsumer = instructionCanonicalConsumer pkgs sources;
          instructionCoreConsumerProbe = instructionCoreConsumerProbe pkgs;
          jsonExports = jsonExports pkgs;
          binaryRuntime = nativeInstructionBinaryRuntime pkgs;
          binaryTables = nativeInstructionBinaryTables pkgs;
          coreCases = nativeInstructionCoreCases pkgs;
          module = nativeInstructionModule pkgs;
          moduleControls = nativeInstructionModuleControls pkgs;
          moduleText = nativeInstructionModuleText pkgs;
          operandCases = nativeInstructionOperandCases pkgs;
          rightField = nativeInstructionRightField pkgs;
          rightOperand = nativeInstructionRightOperand pkgs;
          unaryTables = nativeInstructionUnaryTables pkgs;
        };
      makeJsonExports =
        pkgs:
        let
          cueSources = pkgs.lib.fileset.toSource {
            root = ../../bootstrap;
            fileset = pkgs.lib.fileset.unions (
              [
                ../../bootstrap/schema.cue
                ../../bootstrap/scanner-schema.cue
                ../../bootstrap/ast-schema.cue
                ../../bootstrap/scanner-fragments.cue
                ../../bootstrap/file-scanner-fragments.cue
                ../../bootstrap/decimal-fragments.cue
                ../../bootstrap/primary-fragments.cue
                ../../bootstrap/primary-bound-minimum-input.cue
                ../../bootstrap/primary-call-minimum-input.cue
                ../../bootstrap/primary-list-minimum-input.cue
                ../../bootstrap/pratt-fragments.cue
                ../../bootstrap/pratt-index-minimum-input.cue
                ../../bootstrap/pratt-slice-minimum-input.cue
                ../../bootstrap/list-control-fragments.cue
                ../../bootstrap/record-control-fragments.cue
                ../../bootstrap/conjunction-control-fragments.cue
                ../../bootstrap/slice-control-fragments.cue
                ../../bootstrap/slice-lower-default.cue
                ../../bootstrap/record-primary-fragments.cue
                ../../bootstrap/conjunction-primary-fragments.cue
                ../../bootstrap/record-minimum-input.cue
                ../../bootstrap/conjunction-minimum-input.cue
                ../../bootstrap/string-literal-fragments.cue
                ../../bootstrap/equality-fragments.cue
                ../../bootstrap/ordering-fragments.cue
                ../../bootstrap/logic-fragments.cue
                ../../bootstrap/integer-control-fragments.cue
                ../../bootstrap/division-control-fragments.cue
                ../../bootstrap/output-control-fragments.cue
                ../../bootstrap/bound-control-fragments.cue
                ../../bootstrap/exclusive-bound-fragments.cue
                ../../bootstrap/lowering-fragments.cue
                ../../bootstrap/instruction-module.cue
                ../../bootstrap/instruction-operand-cases.cue
                ../../bootstrap/instruction-binary-runtime.cue
                ../../bootstrap/instruction-core-cases.cue
                ../../bootstrap/instruction-core-cases-schema.cue
                ../../bootstrap/instruction-right-field.cue
                ../../bootstrap/instruction-right-operand.cue
                ../../bootstrap/instruction-module-first.cue
                ../../bootstrap/instruction-module-step.cue
                ../../bootstrap/pratt-lowering-fragments.cue
                ../../bootstrap/pratt-lowering-body.cue
                ../../bootstrap/pratt-add-policy.cue
                ../../bootstrap/pratt-lowering-tables.cue
                ../../bootstrap/unify-lowering-fragments.cue
                ../../bootstrap/unify-lowering-helpers.cue
                ../../bootstrap/unify-lowering-values.cue
                ../../bootstrap/unify-lowering-control.cue
                ../../bootstrap/unify-difference-policy.cue
                ../../bootstrap/unify-divide-policy.cue
                ../../bootstrap/unify-same-policy.cue
                ../../bootstrap/ast-lowering-fragments.cue
                ../../bootstrap/ast-lowering-body.cue
                ../../bootstrap/ast-integer-policy.cue
                ../../bootstrap/scan-lowering-fragments.cue
                ../../bootstrap/scan-lowering-helpers.cue
                ../../bootstrap/scan-lowering-flow.cue
                ../../bootstrap/scan-lowering-predicates.cue
                ../../bootstrap/scan-advance-policy.cue
                ../../bootstrap/meta-lowering-fragments.cue
                ../../bootstrap/meta-lowering-body.cue
                ../../bootstrap/meta-text-alias.cue
                ../../bootstrap/meta-next-rule-alias.cue
                ../../bootstrap/tests/invalid
              ]
              ++ map (fixture: ../../bootstrap + "/${fixture}.cue") exportFixtures
            );
          };
        in
        pkgs.runCommand "cuestacean-bootstrap-json"
          {
            nativeBuildInputs = [
              pkgs.cue
              pkgs.jq
            ];
          }
          ''
            set -euo pipefail
            export LC_ALL=C TZ=UTC
            # Import concrete native DATA into the existing Go-backed consumer,
            # never into the independent native constructor.
            cue import -p bootstrap -l '#InstructionBinaryTables:' \
              -o "$PWD/instruction-binary-tables.cue" \
              ${nativeInstructionBinaryTables pkgs}/instruction-binary-tables.json
            ${instructionCoreConsumer}
            ${instructionModuleConsumer}
            ${instructionCanonicalConsumer pkgs cueSources}
            export_policy() {
              case "$fixture" in
                lowering|tests/valid/lowering-left-twice|tests/valid/lowering-reverse) policy_gates || return ;;
              esac
              touch full-export-started
              cue export "$@"
            }
            cue import -p bootstrap -l '#InstructionModuleText:' \
              -o "$PWD/instruction-module-text.cue" \
              ${nativeInstructionModuleText pkgs}/instruction-module-text.json
            cue() { ${pkgs.cue}/bin/cue "$@"; }
            jq() { ${pkgs.jq}/bin/jq "$@"; }
            source ${./slice-lower-provider.sh}
            source ${./primary-minimum-provider.sh}
            source ${./primary-control-minima-provider.sh}
            source ${./pratt-minima-provider.sh}
            for fixture in ${fixtureNames}; do
              echo "exporting $fixture"
              case "$fixture" in
                lowering)
                  mkdir -p "$out"
                  cp ${nativeInstructionLoweringPolicy pkgs}/lowering.json "$out/lowering.json"
                  continue
                  ;;
                pratt-lowering)
                  mkdir -p "$out"
                  cp ${nativePrattLoweringPolicy pkgs}/pratt-lowering.json "$out/pratt-lowering.json"
                  continue
                  ;;
                unify-lowering)
                  mkdir -p "$out"
                  cp ${nativeUnifyLoweringPolicy pkgs}/unify-lowering.json "$out/unify-lowering.json"
                  continue
                  ;;
                scan-lowering)
                  mkdir -p "$out"
                  cp ${nativeScanLoweringPolicy pkgs}/scan-lowering.json "$out/scan-lowering.json"
                  continue
                  ;;
                meta-lowering)
                  mkdir -p "$out"
                  cp ${nativeMetaLoweringPolicy pkgs}/meta-lowering.json "$out/meta-lowering.json"
                  continue
                  ;;
                ast-lowering)
                  mkdir -p "$out"
                  cp ${nativeAstLoweringPolicy pkgs}/ast-lowering.json "$out/ast-lowering.json"
                  continue
                  ;;
                ${builtins.concatStringsSep "|" builderExportFixtures})
                  mkdir -p "$(dirname "$out/$fixture.json")"
                  cp ${nativeBuilders pkgs}/"$fixture.json" "$out/$fixture.json"
                  continue
                  ;;
              esac
              # Load only the fixture's definition closure. Loading every compiler
              # for a literal can exhaust the CI runner while checking unused CUE.
              schema=schema
              case "$fixture" in
                ${builtins.concatStringsSep "|" scannerFixtures}) schema=scanner-schema ;;
              esac
              fragments=()
              case "$fixture" in
                file-pratt-lowering)
                  cp ${nativePrattProfilePolicy pkgs "file"}/file-pratt-lowering.json "$out/$fixture.json"
                  continue ;;
                vet-pratt-lowering)
                  cp ${nativePrattProfilePolicy pkgs "vet"}/vet-pratt-lowering.json "$out/$fixture.json"
                  continue ;;
                file-pratt) fragments=(pratt-fragments) ;;
                vet-grammar) fragments=(grammar) ;;
                vet-primary|vet-primary-high-minimum) fragments=(primary-fragments) ;;
                file-label|file-colon|file-boundary|file-tail|package-label) fragments=(scanner-fragments file-scanner-fragments) ;;
                pratt|tests/valid/pratt-no-slices|tests/valid/pratt-slice-high-minimum|tests/valid/pratt-no-selectors|tests/valid/pratt-no-index|tests/valid/pratt-index-high-minimum|tests/valid/pratt-right) fragments=(pratt-fragments) ;;
                list-control|tests/valid/list-control-reverse|tests/valid/list-control-scalars|tests/valid/list-control-homogeneous) fragments=(list-control-fragments) ;;
                slice-control|tests/valid/slice-control-lower-one|tests/valid/slice-control-tail) fragments=(slice-control-fragments) ;;
                conjunction-control|tests/valid/conjunction-control-reverse|tests/valid/conjunction-control-tail) fragments=(conjunction-control-fragments) ;;
                record-control|tests/valid/record-control-reverse|tests/valid/record-control-scalars|tests/valid/record-control-homogeneous) fragments=(record-control-fragments) ;;
                conjunction-primary|tests/valid/conjunction-primary-high-minimum) fragments=(conjunction-primary-fragments) ;;
                record-primary|tests/valid/record-primary-high-minimum) fragments=(record-primary-fragments) ;;
                primary|tests/valid/primary-no-conjunction|tests/valid/primary-bound-high-minimum|tests/valid/primary-call-high-minimum|tests/valid/primary-no-lists|tests/valid/primary-no-records) fragments=(primary-fragments) ;;
                decimal|integer-literal) fragments=(decimal-fragments) ;;
                string-literal|tests/valid/string-no-unicode|tests/valid/string-no-wide|tests/valid/string-nested|tests/valid/string-unrolled) fragments=(string-literal-fragments) ;;
                whitespace|after-operand|after-word-operator|group-close|call-open|index-close)
                  fragments=(scanner-fragments) ;;
                lowering|tests/valid/lowering-left-twice|tests/valid/lowering-reverse)
                  fragments=(lowering-fragments) ;;
                pratt-lowering|tests/valid/pratt-lowering-*) fragments=(pratt-lowering-fragments) ;;
                unify-lowering|tests/valid/unify-lowering-*|tests/valid/integer-kernel-alternate|tests/valid/division-kernel-alternate) fragments=(unify-lowering-fragments) ;;
                ast-lowering|tests/valid/ast-lowering-*) fragments=(ast-lowering-fragments) ;;
                scan-lowering|tests/valid/scan-lowering-*) fragments=(scan-lowering-fragments) ;;
                meta-lowering|tests/valid/meta-lowering-*|tests/valid/meta-driver-previous)
                  fragments=(meta-lowering-fragments) ;;
                equal|not-equal) fragments=(equality-fragments) ;;
                less|less-equal|greater|greater-equal) fragments=(ordering-fragments) ;;
                logical-and|logical-or) fragments=(equality-fragments logic-fragments) ;;
                json-output|integer-output) fragments=(output-control-fragments) ;;
                lower-exclusive-bound|upper-exclusive-bound|tests/valid/exclusive-reversed) fragments=(exclusive-bound-fragments) ;;
                lower-bound|upper-bound|tests/valid/bound-reversed) fragments=(bound-control-fragments) ;;
                difference-control|product-control) fragments=(integer-control-fragments) ;;
                divide-control|modulo-control|quotient-control|remainder-control) fragments=(division-control-fragments) ;;
              esac
              # Every open/context path chooses RAW Module and the complete provider
              # tuple BEFORE constructing any array, never by patching it afterwards.
              module=${cueSources}/instruction-module.cue
              moduleProviders=("$PWD/instruction-module-text.cue" ${cueSources}/instruction-module-first.cue ${cueSources}/instruction-module-step.cue)
              slice_lower_provider "$fixture" ${nativeSliceLower pkgs}/slice-lower.json \
                ${cueSources}/slice-lower-default.cue
              primary_minimum_provider "$fixture" \
                ${nativePrimaryMinimum pkgs "record"}/record-minimum.json \
                ${nativePrimaryMinimum pkgs "conjunction"}/conjunction-minimum.json \
                ${cueSources}/record-minimum-input.cue ${cueSources}/conjunction-minimum-input.cue
              primary_control_minima_provider "$fixture" \
                ${nativePrimaryMinimum pkgs "primary-bound"}/primary-bound-minimum.json \
                ${nativePrimaryMinimum pkgs "primary-call"}/primary-call-minimum.json \
                ${nativePrimaryMinimum pkgs "primary-list"}/primary-list-minimum.json \
                ${cueSources}/primary-bound-minimum-input.cue \
                ${cueSources}/primary-call-minimum-input.cue \
                ${cueSources}/primary-list-minimum-input.cue
              pratt_minima_provider "$fixture" \
                ${nativePrimaryMinimum pkgs "pratt-index"}/pratt-index-minimum.json \
                ${nativePrimaryMinimum pkgs "pratt-slice"}/pratt-slice-minimum.json \
                ${cueSources}/pratt-index-minimum-input.cue \
                ${cueSources}/pratt-slice-minimum-input.cue
              inputs=("${cueSources}/$schema.cue" "''${primary_control_providers[@]}" "''${pratt_minimum_providers[@]}")
              if [ -n "$slice_provider" ]; then inputs+=("$slice_provider"); fi
              if [ -n "$min_provider" ]; then inputs+=("$min_provider"); fi
              for fragment in "''${fragments[@]}"; do inputs+=("${cueSources}/$fragment.cue"); done
              case "$fixture" in
                lowering|tests/valid/lowering-left-twice|tests/valid/lowering-reverse)
                  inputs+=("${nativeInstructionUnaryTables pkgs}/instruction-unary-tables.json"
                    "$module" "''${moduleProviders[@]}" "$PWD/instruction-binary-tables.cue")
                  core=${nativeInstructionCoreCases pkgs}/instruction-core-cases.json
                  case "$fixture" in
                    lowering)
                      group="$PWD/instruction-operand-cases.cue"
                      runtime="$PWD/instruction-binary-runtime.cue" ;;
                    *)
                      core="${cueSources}/instruction-core-cases.cue"
                      group="${cueSources}/instruction-operand-cases.cue"
                      runtime="${cueSources}/instruction-binary-runtime.cue" ;;
                  esac
                  inputs+=("$core" "$group" "$runtime") ;;
              esac
              case "$fixture" in
                lowering)
                  rightProvider="$PWD/instruction-right-field.cue"
                  operand="$PWD/instruction-right-operand.cue"
                  inputs+=("$operand" "$rightProvider") ;;
                tests/valid/lowering-left-twice|tests/valid/lowering-reverse)
                  rightProvider="${cueSources}/instruction-right-field.cue"
                  operand="${cueSources}/instruction-right-operand.cue"
                  inputs+=("$operand" "$rightProvider") ;;
              esac
              inputs+=("${cueSources}/$fixture.cue")
              # Choose the provider before execution: overrides need the raw
              # preference, never the already materialized default artifact.
              case "$fixture" in
                tests/valid/pratt-lowering-*)
                  inputs+=("${cueSources}/pratt-lowering-body.cue" "${cueSources}/pratt-add-policy.cue"
                    "${cueSources}/pratt-lowering-tables.cue") ;;
                tests/valid/unify-lowering-*|tests/valid/integer-kernel-alternate|tests/valid/division-kernel-alternate)
                  inputs+=("${cueSources}/unify-lowering-helpers.cue" "${cueSources}/unify-lowering-values.cue"
                    "${cueSources}/unify-lowering-control.cue" "${cueSources}/unify-difference-policy.cue"
                    "${cueSources}/unify-divide-policy.cue" "${cueSources}/unify-same-policy.cue") ;;
                tests/valid/ast-lowering-*)
                  inputs+=("${cueSources}/ast-lowering-body.cue" "${cueSources}/ast-integer-policy.cue") ;;
                tests/valid/scan-lowering-*)
                  inputs+=("${cueSources}/scan-lowering-helpers.cue" "${cueSources}/scan-lowering-flow.cue"
                    "${cueSources}/scan-lowering-predicates.cue" "${cueSources}/scan-advance-policy.cue") ;;
                tests/valid/meta-lowering-*|tests/valid/meta-driver-previous)
                  inputs+=("${cueSources}/meta-lowering-body.cue" "${cueSources}/meta-text-alias.cue" "${cueSources}/meta-next-rule-alias.cue") ;;
              esac
              export_policy "''${inputs[@]}" --out json | jq -S . > first.json
              export_policy "''${inputs[@]}" --out json | jq -S . > second.json
              cmp first.json second.json
              mkdir -p "$(dirname "$out/$fixture.json")"
              cp first.json "$out/$fixture.json"
            done
            for fixture in ${cueSources}/tests/invalid/*.cue; do
              if cue export ${cueSources}/schema.cue ${cueSources}/scanner-schema.cue ${cueSources}/ast-schema.cue "$fixture" --out json > invalid.log 2>&1; then
                echo "Expected rejection: $fixture" >&2
                exit 1
              fi
              if grep -Eq 'reference .*not found|undefined' invalid.log; then
                echo "Missing definition in invalid fixture: $fixture" >&2
                exit 1
              fi
            done
          '';

      rustPackage =
        pkgs:
        import ./nix/executor-base.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          demandPolicies = nativeDemandPolicies pkgs;
        };

      inherit
        (import ./nix/default-oracles.nix {
          oracleSources = ../../bootstrap/oracles;
          inherit codegenSeed;
        })
        defaultObserver
        defaultTrace
        defaultObserverVerification
        ;

      # Delete only staged build copies, never the working tree. Neither stage
      # may consume leftover working-tree JSON or committed Rust intermediates.
      clearArtifacts = ''
        for fixture in ${fixtureNames}; do
          rm -f "../$fixture.json"
        done
        rm -f ../generated/*.rs
      '';

      coreCodegenFor =
        pkgs:
        import ./nix/core-codegen.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          astLoweringPolicy = nativeAstLoweringPolicy pkgs;
          metaLoweringPolicy = nativeMetaLoweringPolicy pkgs;
        };
      nativeCoreSources = pkgs: (coreCodegenFor pkgs).sources;
      nativeCorePolicies = pkgs: (coreCodegenFor pkgs).policies;
      nativeCodegenCore = pkgs: (coreCodegenFor pkgs).compiler;
      sourceCodegenTestsFor =
        pkgs:
        import ./nix/source-codegen-tests.nix {
          inherit pkgs scannerFixtures;
          core = nativeCodegenCore pkgs;
          coreSources = nativeCoreSources pkgs;
          corePolicies = nativeCorePolicies pkgs;
          nativeBuilders = nativeBuilders pkgs;
          scanner = nativeScanCodegen pkgs;
          scannerSources = nativeScannerSources pkgs;
          scannerPolicies = nativeScannerPolicies pkgs;
          jsonExports = jsonExports pkgs;
        };
      nativeCoreTests = pkgs: (sourceCodegenTestsFor pkgs).coreTests;
      scannerCodegenFor =
        pkgs:
        import ./nix/scanner-codegen.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          scanLoweringPolicy = nativeScanLoweringPolicy pkgs;
          metaLoweringPolicy = nativeMetaLoweringPolicy pkgs;
        };
      nativeScannerSources = pkgs: (scannerCodegenFor pkgs).sources;
      nativeScannerPolicies = pkgs: (scannerCodegenFor pkgs).policies;
      nativeScanCodegen = pkgs: (scannerCodegenFor pkgs).compiler;
      nativeScannerTests = pkgs: (sourceCodegenTestsFor pkgs).scannerTests;
      nativeScannerVerification =
        pkgs:
        import ./nix/scanner-codegen-check.nix {
          inherit pkgs scannerNames;
          bootstrapRoot = ../../bootstrap;
          scanner = nativeScanCodegen pkgs;
          sources = nativeScannerSources pkgs;
          policies = nativeScannerPolicies pkgs;
          featureTests = nativeScannerTests pkgs;
          policyVerification = nativeScanLoweringPolicyVerification pkgs;
          fullExecutor = executor pkgs;
          jsonExports = jsonExports pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          instructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      unifierCodegenFor =
        pkgs:
        import ./nix/unifier-codegen.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          unifyLoweringPolicy = nativeUnifyLoweringPolicy pkgs;
          metaLoweringPolicy = nativeMetaLoweringPolicy pkgs;
        };
      nativeUnifierSources = pkgs: (unifierCodegenFor pkgs).sources;
      nativeUnifierPolicies = pkgs: (unifierCodegenFor pkgs).policies;
      nativeUnifyCodegen = pkgs: (unifierCodegenFor pkgs).compiler;
      loweringCodegenTests = import ./nix/lowering-codegen-tests.nix;
      nativeUnifierTests =
        pkgs:
        loweringCodegenTests {
          inherit pkgs;
          core = nativeCodegenCore pkgs;
          compiler = nativeUnifyCodegen pkgs;
          sources = nativeUnifierSources pkgs;
          policies = nativeUnifierPolicies pkgs;
          pname = "cuestacean-native-unify-codegen-tests";
          home = "unifier-home";
          lowering = "unify-lowering";
          validateTool = ''test -r "$tool" && test -x "$tool"'';
        };
      nativeUnifierVerification =
        pkgs:
        import ./nix/unifier-codegen-check.nix {
          inherit pkgs unifyNames;
          unifier = nativeUnifyCodegen pkgs;
          sources = nativeUnifierSources pkgs;
          policies = nativeUnifierPolicies pkgs;
          featureTests = nativeUnifierTests pkgs;
          policyVerification = nativeUnifyLoweringPolicyVerification pkgs;
          fullExecutor = executor pkgs;
          jsonExports = jsonExports pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          instructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          core = nativeCodegenCore pkgs;
          scanner = nativeScanCodegen pkgs;
          bootstrapRoot = ../../bootstrap;
        };
      prattCodegenFor =
        pkgs:
        import ./nix/pratt-codegen.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          prattLoweringPolicy = nativePrattLoweringPolicy pkgs;
          metaLoweringPolicy = nativeMetaLoweringPolicy pkgs;
        };
      nativePrattSources = pkgs: (prattCodegenFor pkgs).sources;
      nativePrattPolicies = pkgs: (prattCodegenFor pkgs).policies;
      nativePrattCodegen = pkgs: (prattCodegenFor pkgs).compiler;
      nativePrattTests =
        pkgs:
        loweringCodegenTests {
          inherit pkgs;
          core = nativeCodegenCore pkgs;
          compiler = nativePrattCodegen pkgs;
          sources = nativePrattSources pkgs;
          policies = nativePrattPolicies pkgs;
          pname = "cuestacean-native-pratt-codegen-tests";
          home = "pratt-home";
          lowering = "pratt-lowering";
          validateTool = ''test -f "$tool" && test -r "$tool" && test -x "$tool"'';
        };
      nativePrattVerification =
        pkgs:
        import ./nix/pratt-codegen-check.nix {
          inherit
            pkgs
            prattNames
            filePrattNames
            vetPrattNames
            ;
          pratt = nativePrattCodegen pkgs;
          sources = nativePrattSources pkgs;
          policies = nativePrattPolicies pkgs;
          featureTests = nativePrattTests pkgs;
          policyVerification = nativePrattLoweringPolicyVerification pkgs;
          fullExecutor = executor pkgs;
          jsonExports = jsonExports pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          instructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          core = nativeCodegenCore pkgs;
          scanner = nativeScanCodegen pkgs;
          unifier = nativeUnifyCodegen pkgs;
          bootstrapRoot = ../../bootstrap;
        };
      instructionCodegenFor =
        pkgs:
        import ./nix/instruction-codegen.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          instructionLoweringPolicy = nativeInstructionLoweringPolicy pkgs;
          metaLoweringPolicy = nativeMetaLoweringPolicy pkgs;
        };
      nativeInstructionSources = pkgs: (instructionCodegenFor pkgs).sources;
      nativeInstructionPolicies = pkgs: (instructionCodegenFor pkgs).policies;
      nativeInstructionCodegen = pkgs: (instructionCodegenFor pkgs).compiler;
      nativeInstructionTests =
        pkgs:
        loweringCodegenTests {
          inherit pkgs;
          core = nativeCodegenCore pkgs;
          compiler = nativeInstructionCodegen pkgs;
          sources = nativeInstructionSources pkgs;
          policies = nativeInstructionPolicies pkgs;
          pname = "cuestacean-native-instruction-codegen-tests";
          home = "instruction-home";
          lowering = "lowering";
          validateTool = ''test -f "$tool"; test -r "$tool"; test -x "$tool"'';
        };
      nativeInstructionVerification =
        pkgs:
        import ./nix/instruction-codegen-check.nix {
          inherit pkgs;
          compiler = nativeInstructionCodegen pkgs;
          sources = nativeInstructionSources pkgs;
          policies = nativeInstructionPolicies pkgs;
          featureTests = nativeInstructionTests pkgs;
          policyVerification = nativeInstructionLoweringPolicyVerification pkgs;
          instructionLoweringPolicy = nativeInstructionLoweringPolicy pkgs;
          metaLoweringPolicy = nativeMetaLoweringPolicy pkgs;
          executor = executor pkgs;
          jsonExports = jsonExports pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
          core = nativeCodegenCore pkgs;
          scanner = nativeScanCodegen pkgs;
          unifier = nativeUnifyCodegen pkgs;
          pratt = nativePrattCodegen pkgs;
          bootstrapRoot = ../../bootstrap;
        };

      seedBuilders = import ./nix/codegen-seeds.nix;

      nativeCoreVerification =
        pkgs:
        import ./nix/core-codegen-check.nix {
          inherit pkgs builderExportNames;
          bootstrapRoot = ../../bootstrap;
          core = nativeCodegenCore pkgs;
          sources = nativeCoreSources pkgs;
          policies = nativeCorePolicies pkgs;
          featureTests = nativeCoreTests pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          instructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          nativeBuilders = nativeBuilders pkgs;
        };
      makeExecutor =
        pkgs:
        import ./nix/executor-build.nix {
          inherit
            pkgs
            clearArtifacts
            loweringNames
            scannerNames
            builderNames
            prattNames
            filePrattNames
            vetPrattNames
            unifyNames
            ;
          rustPackage = rustPackage pkgs;
          codegenSeed = codegenSeed pkgs;
          jsonExports = jsonExports pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      specExporterFor =
        pkgs:
        import ./nix/spec-exporter.nix {
          inherit pkgs builderExportFixtures;
          bootstrapRoot = ../../bootstrap;
        };
      specSources = pkgs: (specExporterFor pkgs).sources;
      makeSpecExporter = pkgs: (specExporterFor pkgs).exporter;
      specTests = pkgs: (specExporterFor pkgs).tests (specExporter pkgs);
      demandPolicies =
        pkgs:
        import ./nix/demand-policies.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeDemandPolicies = pkgs: (demandPolicies pkgs).nativeDemandPolicies;
      nativeDemandPolicyVerification =
        pkgs:
        (demandPolicies pkgs).verify {
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      astIntegerPolicy =
        pkgs:
        import ./nix/ast-integer-policy.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      astIntegerPolicySources = pkgs: (astIntegerPolicy pkgs).sources;
      nativeAstIntegerPolicy = pkgs: (astIntegerPolicy pkgs).artifact;
      nativeAstIntegerPolicyVerification =
        pkgs:
        import ./nix/ast-integer-policy-check.nix {
          inherit pkgs builderNames;
          bootstrapRoot = ../../bootstrap;
          astIntegerPolicy = astIntegerPolicy pkgs;
          specExporter = specExporter pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      unifyLoweringPolicy =
        pkgs:
        import ./nix/unify-lowering-policy.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeUnifyLoweringPolicy = pkgs: (unifyLoweringPolicy pkgs).artifact;
      unifyPolicyOracle =
        pkgs:
        import ./nix/unify-policy-oracle.nix {
          inherit pkgs unifyNames;
          bootstrapRoot = ../../bootstrap;
          jsonExports = jsonExports pkgs;
          nativePolicy = unifyLoweringPolicy pkgs;
        };
      nativeUnifyLoweringPolicyVerification =
        pkgs:
        import ./nix/unify-lowering-policy-check.nix {
          inherit pkgs;
          nativePolicy = unifyLoweringPolicy pkgs;
          oracle = unifyPolicyOracle pkgs;
          specExporter = specExporter pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      prattLoweringPolicy =
        pkgs:
        import ./nix/pratt-lowering-policy.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
          prattTableSources = prattTableSources pkgs;
          nativePrattTables = nativePrattTables pkgs;
        };
      nativePrattProfilePolicy = pkgs: (prattLoweringPolicy pkgs).profile;
      nativePrattLoweringPolicy = pkgs: (prattLoweringPolicy pkgs).artifact;
      nativePrattLoweringPolicyVerification =
        pkgs:
        import ./nix/pratt-lowering-policy-check.nix {
          inherit pkgs prattNames;
          bootstrapRoot = ../../bootstrap;
          nativePolicy = prattLoweringPolicy pkgs;
          specExporter = specExporter pkgs;
          exporterSources = specSources pkgs false;
          prattTables = nativePrattTables pkgs;
          tableSources = prattTableSources pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      instructionTables =
        pkgs:
        import ./nix/instruction-tables.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeInstructionBinaryTables = pkgs: (instructionTables pkgs).binary.artifact;
      instructionOverrideFixtures =
        pkgs:
        pkgs.lib.fileset.toSource {
          root = ../../bootstrap/tests/valid;
          fileset = pkgs.lib.fileset.unions [
            ../../bootstrap/tests/valid/lowering-left-twice.cue
            ../../bootstrap/tests/valid/lowering-reverse.cue
          ];
        };
      nativeInstructionBinaryTablesVerification =
        pkgs:
        import ./nix/instruction-binary-tables-check.nix {
          inherit
            pkgs
            loweringNames
            rightFieldConsumerProbe
            instructionOperandConsumerProbe
            instructionRuntimeConsumerProbe
            ;
          bootstrapRoot = ../../bootstrap;
          tables = (instructionTables pkgs).binary;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          exporterSources = specSources pkgs false;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          instructionCoreConsumerProbe = instructionCoreConsumerProbe pkgs;
          instructionOverrideFixtures = instructionOverrideFixtures pkgs;
          oracleComparisons = import ./nix/instruction-binary-tables-oracle.nix {
            inherit instructionCoreConsumer instructionOperandConsumer;
            bootstrapRoot = ../../bootstrap;
            tableSources = (instructionTables pkgs).binary.sources;
          };
        };
      nativeInstructionUnaryTables = pkgs: (instructionTables pkgs).unary.artifact;
      nativeInstructionUnaryTablesVerification =
        pkgs:
        import ./nix/instruction-unary-tables-check.nix {
          inherit pkgs loweringNames;
          bootstrapRoot = ../../bootstrap;
          tables = (instructionTables pkgs).unary;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          exporterSources = specSources pkgs false;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          oracleComparisons = import ./nix/instruction-unary-tables-oracle.nix {
            inherit instructionOperandConsumer instructionCoreConsumer rightFieldConsumerProbe;
            inherit instructionOperandConsumerProbe instructionRuntimeConsumerProbe;
            bootstrapRoot = ../../bootstrap;
            tables = (instructionTables pkgs).unary;
            jsonExports = jsonExports pkgs;
            instructionCoreConsumerProbe = instructionCoreConsumerProbe pkgs;
          };
        };
      instructionLoweringPolicy =
        pkgs:
        import ./nix/instruction-lowering-policy.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
          nativeInstructionOperandCases = nativeInstructionOperandCases pkgs;
          nativeInstructionBinaryTables = nativeInstructionBinaryTables pkgs;
          nativeInstructionBinaryRuntime = nativeInstructionBinaryRuntime pkgs;
          nativeInstructionCoreCases = nativeInstructionCoreCases pkgs;
          nativeInstructionUnaryTables = nativeInstructionUnaryTables pkgs;
          nativeInstructionModule = nativeInstructionModule pkgs;
        };
      nativeInstructionLoweringPolicy = pkgs: (instructionLoweringPolicy pkgs).artifact;
      nativeInstructionLoweringPolicyVerification =
        pkgs:
        import ./nix/instruction-lowering-policy-check.nix {
          inherit pkgs;
          schema = ../../bootstrap/schema.cue;
          nativePolicy = instructionLoweringPolicy pkgs;
          canonicalConsumer = instructionCanonicalVerification pkgs (specSources pkgs true);
          coreConsumer = instructionCoreConsumer;
          moduleConsumer = instructionModuleConsumer;
          proofConsumer = instructionCanonicalConsumer pkgs (specSources pkgs true);
          exporterSources = specSources pkgs false;
          canonicalSources = specSources pkgs true;
          specExporter = specExporter pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          nativeInstructionOperandCases = nativeInstructionOperandCases pkgs;
          nativeInstructionBinaryTables = nativeInstructionBinaryTables pkgs;
          nativeInstructionBinaryRuntime = nativeInstructionBinaryRuntime pkgs;
          nativeInstructionCoreCases = nativeInstructionCoreCases pkgs;
          nativeInstructionUnaryTables = nativeInstructionUnaryTables pkgs;
          nativeInstructionModule = nativeInstructionModule pkgs;
        };
      instructionModule =
        pkgs:
        import ./nix/instruction-module.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
          nativeInstructionModuleText = nativeInstructionModuleText pkgs;
          nativeInstructionModuleControls = nativeInstructionModuleControls pkgs;
        };
      nativeInstructionModule = pkgs: (instructionModule pkgs).artifact;
      nativeInstructionModuleVerification =
        pkgs:
        import ./nix/instruction-module-check.nix {
          inherit
            pkgs
            instructionCoreConsumer
            instructionModuleConsumer
            instructionModuleInverse
            instructionModuleConsumerProbe
            ;
          bootstrapRoot = ../../bootstrap;
          module = instructionModule pkgs;
          canonicalSources = specSources pkgs true;
          canonicalConsumer = instructionCanonicalConsumer pkgs (specSources pkgs true);
          exporterSources = specSources pkgs false;
          moduleText = nativeInstructionModuleText pkgs;
          moduleControls = nativeInstructionModuleControls pkgs;
          loweringVerification = nativeInstructionLoweringPolicyVerification pkgs;
          unaryTables = nativeInstructionUnaryTables pkgs;
          rightField = nativeInstructionRightField pkgs;
          rightOperand = nativeInstructionRightOperand pkgs;
          operandCases = nativeInstructionOperandCases pkgs;
          binaryRuntime = nativeInstructionBinaryRuntime pkgs;
          binaryTables = nativeInstructionBinaryTables pkgs;
          coreCases = nativeInstructionCoreCases pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
        };
      instructionModuleInputs =
        pkgs:
        import ./nix/instruction-module-inputs.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeInstructionModuleText = pkgs: (instructionModuleInputs pkgs).text.artifact;
      nativeInstructionModuleTextVerification =
        pkgs:
        import ./nix/instruction-module-text-check.nix {
          inherit
            pkgs
            instructionOperandConsumer
            instructionCoreConsumer
            rightFieldConsumerProbe
            instructionOperandConsumerProbe
            instructionRuntimeConsumerProbe
            ;
          bootstrapRoot = ../../bootstrap;
          moduleText = (instructionModuleInputs pkgs).text;
          exporterSources = specSources pkgs false;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          specExporter = specExporter pkgs;
          instructionCoreConsumerProbe = instructionCoreConsumerProbe pkgs;
          overrideFixtures = instructionOverrideFixtures pkgs;
        };
      sliceLower =
        pkgs:
        import ./nix/slice-lower.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      sliceLowerSources = pkgs: (sliceLower pkgs).sources;
      nativeSliceLower = pkgs: (sliceLower pkgs).artifact;
      nativeSliceLowerVerification =
        pkgs:
        import ./nix/slice-lower-check.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          toolingRoot = ./.;
          sliceLower = sliceLower pkgs;
          specExporter = specExporter pkgs;
          exporterSources = specSources pkgs false;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          nativeScanCodegen = nativeScanCodegen pkgs;
          nativeUnifyCodegen = nativeUnifyCodegen pkgs;
          nativePrattCodegen = nativePrattCodegen pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
        };
      primaryMinimum =
        pkgs: kind:
        import ./nix/primary-minimum.nix {
          inherit pkgs kind;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      primaryMinimumSources = pkgs: kind: (primaryMinimum pkgs kind).sources;
      nativePrimaryMinimum = pkgs: kind: (primaryMinimum pkgs kind).artifact;
      primaryMinimumBuildClosure = pkgs: kind: (primaryMinimum pkgs kind).buildClosure;
      primaryMinimaCheck =
        pkgs:
        import ./nix/primary-minima-check.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          toolingRoot = ./.;
          primaryMinimum = primaryMinimum pkgs;
          specExporter = specExporter pkgs;
          exporterSources = specSources pkgs false;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          nativeScanCodegen = nativeScanCodegen pkgs;
          nativeUnifyCodegen = nativeUnifyCodegen pkgs;
          nativePrattCodegen = nativePrattCodegen pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
        };
      primaryMinimaVerificationSources = pkgs: (primaryMinimaCheck pkgs).sources;
      nativePrimaryMinimaVerification = pkgs: (primaryMinimaCheck pkgs).verification;
      primaryRuntimeChecks =
        pkgs:
        import ./nix/primary-minima-runtime.nix {
          executor = executor pkgs;
          toolingRoot = ./.;
        };
      primaryMinimaRuntime =
        pkgs: (primaryRuntimeChecks pkgs).primary (nativePrimaryMinimaVerification pkgs);
      primaryControlMinimaCheck =
        pkgs:
        import ./nix/primary-control-minima-check.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          toolingRoot = ./.;
          primaryMinimum = primaryMinimum pkgs;
          exporterSources = specSources pkgs false;
          sliceLower = sliceLower pkgs;
          specExporter = specExporter pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          nativeScanCodegen = nativeScanCodegen pkgs;
          nativeUnifyCodegen = nativeUnifyCodegen pkgs;
          nativePrattCodegen = nativePrattCodegen pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          primaryMinimaVerificationSources = primaryMinimaVerificationSources pkgs;
        };
      primaryControlMinimaSources = pkgs: (primaryControlMinimaCheck pkgs).sources;
      nativePrimaryControlMinimaVerification = pkgs: (primaryControlMinimaCheck pkgs).verification;
      primaryControlMinimaRuntime =
        pkgs: (primaryRuntimeChecks pkgs).control (nativePrimaryControlMinimaVerification pkgs);
      prattMinima =
        pkgs:
        import ./nix/pratt-minima-evidence.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          toolingRoot = ./.;
          specExporter = specExporter pkgs;
          nativePrattCodegen = nativePrattCodegen pkgs;
          jsonExports = jsonExports pkgs;
          indexMinimum = nativePrimaryMinimum pkgs "pratt-index";
          sliceMinimum = nativePrimaryMinimum pkgs "pratt-slice";
        };
      prattMinimaEvidence = pkgs: (prattMinima pkgs).evidence;
      nativePrattMinimaVerification =
        pkgs:
        import ./nix/pratt-minima-check.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          toolingRoot = ./.;
          primaryMinimum = primaryMinimum pkgs;
          specExporter = specExporter pkgs;
          exporterSources = specSources pkgs false;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          nativeScanCodegen = nativeScanCodegen pkgs;
          nativeUnifyCodegen = nativeUnifyCodegen pkgs;
          nativePrattCodegen = nativePrattCodegen pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          sliceLower = sliceLower pkgs;
          prattMinima = prattMinima pkgs;
          primaryControlMinimaSources = primaryControlMinimaSources pkgs;
          primaryMinimaVerificationSources = primaryMinimaVerificationSources pkgs;
        };
      prattMinimaRuntime =
        pkgs: row:
        import ./nix/pratt-minima-runtime.nix {
          inherit row;
          executor = executor pkgs;
          evidence = prattMinimaEvidence pkgs;
          runtimeTest = ./pratt-minima-runtime.rs;
        };
      nativeInstructionModuleControls = pkgs: (instructionModuleInputs pkgs).controls.artifact;
      nativeInstructionModuleControlsVerification =
        pkgs:
        import ./nix/instruction-module-controls-check.nix {
          inherit
            pkgs
            instructionOperandConsumer
            instructionCoreConsumer
            rightFieldConsumerProbe
            instructionOperandConsumerProbe
            instructionRuntimeConsumerProbe
            loweringNames
            ;
          bootstrapRoot = ../../bootstrap;
          controls = (instructionModuleInputs pkgs).controls;
          exporterSources = specSources pkgs false;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          instructionCoreConsumerProbe = instructionCoreConsumerProbe pkgs;
        };
      instructionCoreCases =
        pkgs:
        import ./nix/instruction-core-cases.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeInstructionCoreCases = pkgs: (instructionCoreCases pkgs).artifact;
      nativeInstructionCoreCasesVerification =
        pkgs:
        import ./nix/instruction-core-cases-check.nix {
          inherit
            pkgs
            loweringNames
            instructionOperandConsumerProbe
            instructionRuntimeConsumerProbe
            ;
          bootstrapRoot = ../../bootstrap;
          coreCases = instructionCoreCases pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          exporterSources = specSources pkgs false;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          instructionCoreConsumerProbe = instructionCoreConsumerProbe pkgs;
          overrideFixtures = instructionOverrideFixtures pkgs;
          oracleComparisons = import ./nix/instruction-core-cases-oracle.nix {
            inherit instructionCoreConsumer instructionOperandConsumer;
            bootstrapRoot = ../../bootstrap;
            coreSources = (instructionCoreCases pkgs).sources;
          };
        };
      instructionRightField =
        pkgs:
        import ./nix/instruction-right-field.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeInstructionRightField = pkgs: (instructionRightField pkgs).artifact;
      nativeInstructionRightFieldVerification =
        pkgs:
        import ./nix/instruction-right-field-check.nix {
          inherit
            pkgs
            instructionCoreConsumer
            instructionRuntimeConsumer
            instructionRuntimeConsumerProbe
            instructionOperandConsumerProbe
            loweringNames
            ;
          bootstrapRoot = ../../bootstrap;
          rightField = instructionRightField pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          exporterSources = specSources pkgs false;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
          instructionCoreConsumerProbe = instructionCoreConsumerProbe pkgs;
        };
      instructionRightOperand =
        pkgs:
        import ./nix/instruction-right-operand.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
          nativeInstructionRightField = nativeInstructionRightField pkgs;
        };
      instructionOperandSources = pkgs: (instructionRightOperand pkgs).sources;
      nativeInstructionRightOperand = pkgs: (instructionRightOperand pkgs).artifact;
      nativeInstructionRightOperandVerification =
        pkgs:
        import ./nix/instruction-right-operand-check.nix {
          inherit
            pkgs
            instructionCoreConsumer
            instructionRuntimeConsumer
            instructionGroupInverse
            instructionOperandConsumerProbe
            instructionRuntimeConsumerProbe
            ;
          bootstrapRoot = ../../bootstrap;
          rightOperand = instructionRightOperand pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          exporterSources = specSources pkgs false;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
        };
      instructionOperandCases =
        pkgs:
        import ./nix/instruction-operand-cases.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
          nativeInstructionRightOperand = nativeInstructionRightOperand pkgs;
        };
      instructionOperandCaseSources = pkgs: (instructionOperandCases pkgs).sources;
      nativeInstructionOperandCases = pkgs: (instructionOperandCases pkgs).artifact;
      nativeInstructionOperandCasesVerification =
        pkgs:
        import ./nix/instruction-operand-cases-check.nix {
          inherit
            pkgs
            instructionCoreConsumer
            instructionRuntimeConsumer
            instructionGroupConsumerProbe
            instructionRuntimeConsumerProbe
            ;
          bootstrapRoot = ../../bootstrap;
          group = instructionOperandCases pkgs;
          operandSources = instructionOperandSources pkgs;
          binaryTables = nativeInstructionBinaryTables pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          exporterSources = specSources pkgs false;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
        };
      instructionBinaryRuntime =
        pkgs:
        import ./nix/instruction-binary-runtime.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
          nativeInstructionBinaryTables = nativeInstructionBinaryTables pkgs;
          nativeInstructionOperandCases = nativeInstructionOperandCases pkgs;
          nativeInstructionRightOperand = nativeInstructionRightOperand pkgs;
        };
      nativeInstructionBinaryRuntime = pkgs: (instructionBinaryRuntime pkgs).artifact;
      nativeInstructionBinaryRuntimeVerification =
        pkgs:
        import ./nix/instruction-binary-runtime-check.nix {
          inherit
            pkgs
            instructionCoreConsumer
            instructionModuleConsumer
            instructionRuntimeConsumerProbe
            ;
          bootstrapRoot = ../../bootstrap;
          runtime = instructionBinaryRuntime pkgs;
          groupSources = instructionOperandCaseSources pkgs;
          operandSources = instructionOperandSources pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
          exporterSources = specSources pkgs false;
          specExporter = specExporter pkgs;
          nativeCodegenCore = nativeCodegenCore pkgs;
        };
      prattTables =
        pkgs:
        import ./nix/pratt-tables.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      prattTableSources = pkgs: (prattTables pkgs).sources;
      nativePrattTables = pkgs: (prattTables pkgs).artifact;
      nativePrattTablesVerification =
        pkgs:
        import ./nix/pratt-tables-check.nix {
          inherit pkgs prattNames;
          bootstrapRoot = ../../bootstrap;
          tables = prattTables pkgs;
          specExporter = specExporter pkgs;
          exporterSources = specSources pkgs false;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      scanLoweringPolicy =
        pkgs:
        import ./nix/scan-lowering-policy.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeScanLoweringPolicy = pkgs: (scanLoweringPolicy pkgs).artifact;
      nativeScanLoweringPolicyVerification =
        pkgs:
        import ./nix/scan-lowering-policy-check.nix {
          inherit pkgs scannerNames;
          bootstrapRoot = ../../bootstrap;
          nativePolicy = scanLoweringPolicy pkgs;
          specExporter = specExporter pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          legacyCodegenSeed = legacyCodegenSeed pkgs;
          codegenSeed = codegenSeed pkgs;
          defaultObserver = defaultObserver pkgs;
          nativeInstructionCodegen = nativeInstructionCodegen pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      metaLoweringPolicy =
        pkgs:
        import ./nix/meta-lowering-policy.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeMetaLoweringPolicy = pkgs: (metaLoweringPolicy pkgs).artifact;
      nativeMetaLoweringPolicyVerification =
        pkgs:
        import ./nix/meta-lowering-policy-check.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          nativePolicy = metaLoweringPolicy pkgs;
          specExporter = specExporter pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      astLoweringPolicy =
        pkgs:
        import ./nix/ast-lowering-policy.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
          integerPolicy = nativeAstIntegerPolicy pkgs;
        };
      nativeAstLoweringPolicy = pkgs: (astLoweringPolicy pkgs).artifact;
      nativeAstLoweringPolicyVerification =
        pkgs:
        import ./nix/ast-lowering-policy-check.nix {
          inherit pkgs builderNames;
          bootstrapRoot = ../../bootstrap;
          nativePolicy = astLoweringPolicy pkgs;
          integerPolicy = astIntegerPolicy pkgs;
          specExporter = specExporter pkgs;
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      astBuilders =
        pkgs:
        import ./nix/ast-builders.nix {
          inherit pkgs builderExportFixtures builderExportNames;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeBuilders = pkgs: (astBuilders pkgs).nativeBuilders;
      nativeBuilderVerification =
        pkgs:
        (astBuilders pkgs).verify {
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
        };
      astAtom =
        pkgs:
        import ./nix/ast-atom.nix {
          inherit pkgs;
          bootstrapRoot = ../../bootstrap;
          specExporter = specExporter pkgs;
        };
      nativeAtom = pkgs: (astAtom pkgs).nativeAtom;
      nativeVerification =
        pkgs:
        (astAtom pkgs).verify {
          jsonExports = jsonExports pkgs;
          executor = executor pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
          astIntegerPolicySources = astIntegerPolicySources pkgs;
        };
      # These constructors are referenced by many verifiers and outputs.
      # Share their lazy values across those references within each system.
      shared = kolohelios-nix.lib.forEachSupportedSystem (
        { pkgs, ... }: {
          specExporter = makeSpecExporter pkgs;
          jsonExports = makeJsonExports pkgs;
          legacyCodegenSeed = seedBuilders.makeLegacyCodegenSeed {
            inherit pkgs clearArtifacts;
            bootstrapRoot = ../../bootstrap;
            rustPackage = rustPackage pkgs;
            bootstrapJson = jsonExports pkgs;
          };
          codegenSeed = seedBuilders.makeCodegenSeed {
            inherit pkgs;
            core = nativeCodegenCore pkgs;
            scan = nativeScanCodegen pkgs;
            unify = nativeUnifyCodegen pkgs;
            pratt = nativePrattCodegen pkgs;
            instruction = nativeInstructionCodegen pkgs;
          };
          executor = makeExecutor pkgs;
        }
      );
      sharedFor = pkgs: shared.${pkgs.stdenv.hostPlatform.system};
      specExporter = pkgs: (sharedFor pkgs).specExporter;
      jsonExports = pkgs: (sharedFor pkgs).jsonExports;
      legacyCodegenSeed = pkgs: (sharedFor pkgs).legacyCodegenSeed;
      codegenSeed = pkgs: (sharedFor pkgs).codegenSeed;
      executor = pkgs: (sharedFor pkgs).executor;
      cli =
        pkgs:
        pkgs.runCommand "cuestacean" { meta.mainProgram = "cuestacean"; } ''
          install -Dm755 ${executor pkgs}/bin/cuestacean "$out/bin/cuestacean"
        '';
    in
    {
      packages = kolohelios-nix.lib.forEachSupportedSystem (
        { pkgs, ... }: {
          default = executor pkgs;
          cuestacean = cli pkgs;
          exports = jsonExports pkgs;
          spec-export = specExporter pkgs;
          native-ast-atom = nativeAtom pkgs;
          native-ast-builders = nativeBuilders pkgs;
          native-demand-policies = nativeDemandPolicies pkgs;
          native-ast-integer-policy = nativeAstIntegerPolicy pkgs;
          native-ast-lowering-policy = nativeAstLoweringPolicy pkgs;
          native-meta-lowering-policy = nativeMetaLoweringPolicy pkgs;
          native-unify-lowering-policy = nativeUnifyLoweringPolicy pkgs;
          native-scan-lowering-policy = nativeScanLoweringPolicy pkgs;
          native-instruction-core-cases = nativeInstructionCoreCases pkgs;
          native-instruction-right-field = nativeInstructionRightField pkgs;
          native-instruction-right-operand = nativeInstructionRightOperand pkgs;
          native-instruction-operand-cases = nativeInstructionOperandCases pkgs;
          native-instruction-binary-runtime = nativeInstructionBinaryRuntime pkgs;
          native-instruction-binary-tables = nativeInstructionBinaryTables pkgs;
          native-instruction-unary-tables = nativeInstructionUnaryTables pkgs;
          native-instruction-module = nativeInstructionModule pkgs;
          native-instruction-lowering-policy = nativeInstructionLoweringPolicy pkgs;
          native-instruction-module-text = nativeInstructionModuleText pkgs;
          native-instruction-module-controls = nativeInstructionModuleControls pkgs;
          native-slice-lower = nativeSliceLower pkgs;
          native-record-minimum = nativePrimaryMinimum pkgs "record";
          native-conjunction-minimum = nativePrimaryMinimum pkgs "conjunction";
          native-primary-bound-minimum = nativePrimaryMinimum pkgs "primary-bound";
          native-primary-call-minimum = nativePrimaryMinimum pkgs "primary-call";
          native-primary-list-minimum = nativePrimaryMinimum pkgs "primary-list";
          native-pratt-tables = nativePrattTables pkgs;
          native-pratt-lowering-policy = nativePrattLoweringPolicy pkgs;
          native-file-pratt-lowering = nativePrattProfilePolicy pkgs "file";
          native-vet-pratt-lowering = nativePrattProfilePolicy pkgs "vet";
          native-codegen-core = nativeCodegenCore pkgs;
          native-scan-codegen = nativeScanCodegen pkgs;
          native-unify-codegen = nativeUnifyCodegen pkgs;
          native-pratt-codegen = nativePrattCodegen pkgs;
          native-instruction-codegen = nativeInstructionCodegen pkgs;
          default-observer = defaultObserver pkgs;
          default-trace = defaultTrace pkgs;
        }
      );

      apps = kolohelios-nix.lib.forEachSupportedSystem (
        { pkgs, ... }:
        {
          cuestacean = {
            type = "app";
            program = "${cli pkgs}/bin/cuestacean";
            meta.description = "Export a bounded CUE expression as JSON";
          };
          generated = {
            type = "app";
            program = "${executor pkgs}/bin/bootstrap-generated";
            meta.description = "Evaluate JSON with the CUE-defined rules compiled into Rust";
          };
          source = {
            type = "app";
            program = "${executor pkgs}/bin/bootstrap-source";
            meta.description = "Evaluate the bootstrap decimal integer expression subset";
          };
        }
      );

      devShells = kolohelios-nix.lib.forEachSupportedSystem (
        { system, pkgs, ... }:
        import ./nix/dev-shells.nix {
          inherit pkgs;
          shakaPackage = shaka.packages.${system}.default;
          workflowPackages = kolohelios-nix.lib.workflowPackages pkgs;
          bootstrapJson = jsonExports pkgs;
          demandPolicies = nativeDemandPolicies pkgs;
          defaultObserver = defaultObserver pkgs;
          defaultTrace = defaultTrace pkgs;
        }
      );

      checks = kolohelios-nix.lib.forEachSupportedSystem (
        { pkgs, ... }:
        let
          cliChecks = import ./nix/cli-checks.nix {
            inherit pkgs;
            cli = cli pkgs;
            toolingRoot = ./.;
          };
        in
        {
          bootstrap-executor = executor pkgs;
          inherit (cliChecks) upstream-corpus-inventory upstream-conformance cuestacean-cli;
          markdown-links =
            let
              root = ../..;
              markdown = pkgs.lib.fileset.toSource {
                inherit root;
                fileset = pkgs.lib.fileset.fileFilter (file: file.hasExt "md") root;
              };
              paths = pkgs.writeText "markdown-target-paths.json" (
                builtins.toJSON (
                  map (path: pkgs.lib.removePrefix "${toString root}/" (toString path)) (pkgs.lib.fileset.toList root)
                )
              );
            in
            pkgs.runCommand "cuestacean-markdown-links" { } ''
              ${pkgs.python3}/bin/python3 -I -B ${./check-markdown-links.py} ${markdown} ${paths}
              touch "$out"
            '';
          native-spec-tests = specTests pkgs;
          default-observer = defaultObserverVerification pkgs;
          native-spec-closure = nativeVerification pkgs;
          native-builder-family = nativeBuilderVerification pkgs;
          native-demand-policies = nativeDemandPolicyVerification pkgs;
          native-ast-integer-policy = nativeAstIntegerPolicyVerification pkgs;
          native-ast-lowering-policy = nativeAstLoweringPolicyVerification pkgs;
          native-meta-lowering-policy = nativeMetaLoweringPolicyVerification pkgs;
          native-unify-lowering-policy = nativeUnifyLoweringPolicyVerification pkgs;
          native-scan-lowering-policy = nativeScanLoweringPolicyVerification pkgs;
          native-instruction-core-cases = nativeInstructionCoreCasesVerification pkgs;
          native-instruction-right-field = nativeInstructionRightFieldVerification pkgs;
          native-instruction-right-operand = nativeInstructionRightOperandVerification pkgs;
          native-instruction-operand-cases = nativeInstructionOperandCasesVerification pkgs;
          native-instruction-binary-runtime = nativeInstructionBinaryRuntimeVerification pkgs;
          native-instruction-binary-tables = nativeInstructionBinaryTablesVerification pkgs;
          native-instruction-unary-tables = nativeInstructionUnaryTablesVerification pkgs;
          native-instruction-module = nativeInstructionModuleVerification pkgs;
          native-instruction-lowering-policy = nativeInstructionLoweringPolicyVerification pkgs;
          native-instruction-module-text = nativeInstructionModuleTextVerification pkgs;
          native-instruction-module-controls = nativeInstructionModuleControlsVerification pkgs;
          native-slice-lower = nativeSliceLowerVerification pkgs;
          native-primary-minima = nativePrimaryMinimaVerification pkgs;
          primary-minima-runtime = primaryMinimaRuntime pkgs;
          native-primary-control-minima = nativePrimaryControlMinimaVerification pkgs;
          primary-control-minima-runtime = primaryControlMinimaRuntime pkgs;
          native-pratt-minima = nativePrattMinimaVerification pkgs;
          pratt-minima-runtime-base = prattMinimaRuntime pkgs "base";
          pratt-minima-runtime-index = prattMinimaRuntime pkgs "index";
          pratt-minima-runtime-slice = prattMinimaRuntime pkgs "slice";
          native-pratt-tables = nativePrattTablesVerification pkgs;
          native-pratt-lowering-policy = nativePrattLoweringPolicyVerification pkgs;
          native-pratt-profile-policies = import ./nix/pratt-profile-check.nix {
            inherit pkgs;
            bootstrapRoot = ../../bootstrap;
            testScript = ./test-pratt-profile-overlays.sh;
            loweringPolicy = nativePrattLoweringPolicy pkgs;
            fileProfile = nativePrattProfilePolicy pkgs "file";
            vetProfile = nativePrattProfilePolicy pkgs "vet";
            specExporter = specExporter pkgs;
            prattCodegen = nativePrattCodegen pkgs;
            jsonExports = jsonExports pkgs;
          };
          native-codegen-core = nativeCoreVerification pkgs;
          native-scan-codegen = nativeScannerVerification pkgs;
          native-unify-codegen = nativeUnifierVerification pkgs;
          native-pratt-codegen = nativePrattVerification pkgs;
          native-instruction-codegen = nativeInstructionVerification pkgs;
          bootstrap-codegen =
            pkgs.runCommand "cuestacean-bootstrap-codegen"
              {
                nativeBuildInputs = [
                  (executor pkgs)
                  pkgs.rustfmt
                ];
              }
              ''
                set -euo pipefail
                for rules in ${jsonExports pkgs}/evaluation.json ${jsonExports pkgs}/tests/valid/evaluation-left-twice.json ${../../bootstrap/executor/tests/fixtures}/codegen-escaped-rules.json; do
                  name=$(basename "$rules" .json)
                  bootstrap-codegen "$rules" | rustfmt --edition 2024 > first.rs
                  bootstrap-codegen "$rules" | rustfmt --edition 2024 > second.rs
                  cmp first.rs second.rs
                  diff -u ${../../bootstrap/generated}/"$name.rs" first.rs
                done
                for policy in ${loweringNames}; do
                  name=$(basename "$policy")
                  bootstrap-lower-codegen ${jsonExports pkgs}/"$policy.json" | rustfmt --edition 2024 > first.rs
                  bootstrap-lower-codegen ${jsonExports pkgs}/"$policy.json" | rustfmt --edition 2024 > second.rs
                  cmp first.rs second.rs
                  diff -u ${../../bootstrap/generated}/"$name.rs" first.rs
                done
                bootstrap-codegen ${jsonExports pkgs}/evaluation.json ${jsonExports pkgs}/tests/valid/lowering-left-twice.json | rustfmt --edition 2024 > policy.rs
                diff -u ${../../bootstrap/generated}/evaluation-left-twice.rs policy.rs
                bootstrap-codegen ${jsonExports pkgs}/evaluation.json ${jsonExports pkgs}/tests/valid/lowering-reverse.json | rustfmt --edition 2024 > reverse.rs
                bootstrap-codegen ${jsonExports pkgs}/evaluation.json ${jsonExports pkgs}/tests/valid/lowering-reverse.json | rustfmt --edition 2024 > reverse-second.rs
                cmp reverse.rs reverse-second.rs
                diff -u ${../../bootstrap/generated}/evaluation-reverse.rs reverse.rs
                bootstrap-lower-codegen ${jsonExports pkgs}/tests/valid/lowering-numbers.json ${jsonExports pkgs}/tests/valid/meta-lowering-forced.json | rustfmt --edition 2024 > meta-forced.rs
                bootstrap-lower-codegen ${jsonExports pkgs}/tests/valid/lowering-numbers.json ${jsonExports pkgs}/tests/valid/meta-lowering-forced.json | rustfmt --edition 2024 > meta-forced-second.rs
                cmp meta-forced.rs meta-forced-second.rs
                diff -u ${../../bootstrap/generated}/lowering-meta-forced.rs meta-forced.rs
                bootstrap-lower-codegen ${jsonExports pkgs}/tests/valid/meta-driver-keys.json ${jsonExports pkgs}/tests/valid/meta-driver-previous.json | rustfmt --edition 2024 > driver-previous.rs
                bootstrap-lower-codegen ${jsonExports pkgs}/tests/valid/meta-driver-keys.json ${jsonExports pkgs}/tests/valid/meta-driver-previous.json | rustfmt --edition 2024 > driver-previous-second.rs
                cmp driver-previous.rs driver-previous-second.rs
                diff -u ${../../bootstrap/generated}/meta-driver-previous.rs driver-previous.rs
                for machine in ${scannerNames}; do
                  name=$(basename "$machine")
                  bootstrap-scan-codegen ${jsonExports pkgs}/"$machine.json" | rustfmt --edition 2024 > first.rs
                  bootstrap-scan-codegen ${jsonExports pkgs}/"$machine.json" | rustfmt --edition 2024 > second.rs
                  cmp first.rs second.rs
                  diff -u ${../../bootstrap/generated}/"$name.rs" first.rs
                done
                bootstrap-scan-codegen ${jsonExports pkgs}/tests/valid/scanner-advance.json ${jsonExports pkgs}/tests/valid/scan-lowering-unicode.json | rustfmt --edition 2024 > scan-alternate.rs
                bootstrap-scan-codegen ${jsonExports pkgs}/tests/valid/scanner-advance.json ${jsonExports pkgs}/tests/valid/scan-lowering-unicode.json | rustfmt --edition 2024 > scan-alternate-second.rs
                cmp scan-alternate.rs scan-alternate-second.rs
                diff -u ${../../bootstrap/generated}/scan-unicode-advance.rs scan-alternate.rs
                for builder in ${builderNames}; do
                  name=$(basename "$builder")
                  bootstrap-ast-codegen ${jsonExports pkgs}/"$builder.json" | rustfmt --edition 2024 > first.rs
                  bootstrap-ast-codegen ${jsonExports pkgs}/"$builder.json" | rustfmt --edition 2024 > second.rs
                  cmp first.rs second.rs
                  diff -u ${../../bootstrap/generated}/"$name.rs" first.rs
                done
                bootstrap-ast-codegen ${jsonExports pkgs}/tests/valid/ast-literal.json ${jsonExports pkgs}/tests/valid/ast-lowering-forced.json | rustfmt --edition 2024 > ast-forced.rs
                bootstrap-ast-codegen ${jsonExports pkgs}/tests/valid/ast-literal.json ${jsonExports pkgs}/tests/valid/ast-lowering-forced.json | rustfmt --edition 2024 > ast-forced-second.rs
                cmp ast-forced.rs ast-forced-second.rs
                diff -u ${../../bootstrap/generated}/ast-forced-integer.rs ast-forced.rs
                for control in ${prattNames}; do
                  name=$(basename "$control")
                  bootstrap-pratt-codegen ${jsonExports pkgs}/"$control.json" | rustfmt --edition 2024 > first.rs
                  bootstrap-pratt-codegen ${jsonExports pkgs}/"$control.json" | rustfmt --edition 2024 > second.rs
                  cmp first.rs second.rs
                  diff -u ${../../bootstrap/generated}/"$name.rs" first.rs
                done
                for control in ${filePrattNames}; do
                  bootstrap-pratt-codegen ${jsonExports pkgs}/"$control.json" ${jsonExports pkgs}/file-pratt-lowering.json | rustfmt --edition 2024 > first.rs
                  bootstrap-pratt-codegen ${jsonExports pkgs}/"$control.json" ${jsonExports pkgs}/file-pratt-lowering.json | rustfmt --edition 2024 > second.rs
                  cmp first.rs second.rs
                  diff -u ${../../bootstrap/generated}/"$control.rs" first.rs
                done
                for control in ${vetPrattNames}; do
                  bootstrap-pratt-codegen ${jsonExports pkgs}/"$control.json" ${jsonExports pkgs}/vet-pratt-lowering.json | rustfmt --edition 2024 > first.rs
                  bootstrap-pratt-codegen ${jsonExports pkgs}/"$control.json" ${jsonExports pkgs}/vet-pratt-lowering.json | rustfmt --edition 2024 > second.rs
                  cmp first.rs second.rs
                  diff -u ${../../bootstrap/generated}/"$control.rs" first.rs
                done
                bootstrap-pratt-codegen ${jsonExports pkgs}/pratt.json ${jsonExports pkgs}/tests/valid/pratt-lowering-no-increment.json | rustfmt --edition 2024 > pratt-alternate.rs
                bootstrap-pratt-codegen ${jsonExports pkgs}/pratt.json ${jsonExports pkgs}/tests/valid/pratt-lowering-no-increment.json | rustfmt --edition 2024 > pratt-alternate-second.rs
                cmp pratt-alternate.rs pratt-alternate-second.rs
                diff -u ${../../bootstrap/generated}/pratt-no-increment.rs pratt-alternate.rs
                for control in ${unifyNames}; do
                  name=$(basename "$control")
                  bootstrap-unify-codegen ${jsonExports pkgs}/"$control.json" | rustfmt --edition 2024 > first.rs
                  bootstrap-unify-codegen ${jsonExports pkgs}/"$control.json" | rustfmt --edition 2024 > second.rs
                  cmp first.rs second.rs
                  diff -u ${../../bootstrap/generated}/"$name.rs" first.rs
                done
                bootstrap-unify-codegen ${jsonExports pkgs}/tests/valid/unify-equality-probe.json ${jsonExports pkgs}/tests/valid/unify-lowering-permissive.json | rustfmt --edition 2024 > unify-alternate.rs
                bootstrap-unify-codegen ${jsonExports pkgs}/tests/valid/unify-equality-probe.json ${jsonExports pkgs}/tests/valid/unify-lowering-permissive.json | rustfmt --edition 2024 > unify-alternate-second.rs
                cmp unify-alternate.rs unify-alternate-second.rs
                diff -u ${../../bootstrap/generated}/unify-permissive-bool.rs unify-alternate.rs
                bootstrap-unify-codegen ${jsonExports pkgs}/difference-control.json ${jsonExports pkgs}/tests/valid/integer-kernel-alternate.json | rustfmt --edition 2024 > integer-alternate.rs
                bootstrap-unify-codegen ${jsonExports pkgs}/difference-control.json ${jsonExports pkgs}/tests/valid/integer-kernel-alternate.json | rustfmt --edition 2024 > integer-alternate-second.rs
                cmp integer-alternate.rs integer-alternate-second.rs
                diff -u ${../../bootstrap/generated}/difference-as-product.rs integer-alternate.rs
                bootstrap-unify-codegen ${jsonExports pkgs}/divide-control.json ${jsonExports pkgs}/tests/valid/division-kernel-alternate.json | rustfmt --edition 2024 > division-alternate.rs
                bootstrap-unify-codegen ${jsonExports pkgs}/divide-control.json ${jsonExports pkgs}/tests/valid/division-kernel-alternate.json | rustfmt --edition 2024 > division-alternate-second.rs
                cmp division-alternate.rs division-alternate-second.rs
                diff -u ${../../bootstrap/generated}/divide-as-quotient.rs division-alternate.rs
                touch "$out"
              '';
          bootstrap-source =
            pkgs.runCommand "cuestacean-bootstrap-source"
              {
                nativeBuildInputs = [
                  (executor pkgs)
                  pkgs.cue
                  pkgs.jq
                ];
              }
              ''
                set -euo pipefail
                printf 'package probe\nimport "encoding/json"\nout: json.Marshal(value)\n' > compact.cue
                for source in ${../../bootstrap/source}/valid/*.cue; do
                  cue export "$source" --out json > expected
                  # CUE can spell integer zero as -0; i64 output is canonical 0.
                  # Normalize only that spelling, without rounding any integers.
                  IFS= read -r scalar < expected
                  if [ "$scalar" = "-0" ]; then printf '0\n' > expected; fi
                  bootstrap-source "$source" > actual
                  case "$scalar" in
                    '['*|'{'*)
                      # Reimport/marshal collections with CUE: exact integers,
                      # normalized whitespace/string escapes, never jq numbers.
                      # Record fixtures spell byte-ordered labels at every level;
                      # independent Rust tests pin ordering of arbitrary input.
                      for side in expected actual; do
                        cue import -p probe -l '"value"' --outfile - json: "$side" > value.cue
                        cue export value.cue compact.cue -e out --out text > normalized-"$side"
                      done
                      diff -u normalized-expected normalized-actual
                      ;;
                    \"*)
                      # String encoders may differ in JSON escape spelling.
                      jq -e 'type == "string"' expected > /dev/null
                      jq -e 'type == "string"' actual > /dev/null
                      jq -c . expected > normalized-expected
                      jq -c . actual > normalized-actual
                      diff -u normalized-expected normalized-actual
                      ;;
                    *) diff -u expected actual ;;
                  esac
                done
                for source in ${../../bootstrap/source}/conflicts/*.cue ${../../bootstrap/source}/incomplete/*.cue; do
                  if cue export "$source" --out json > expected 2> cue-error; then
                    echo "Expected upstream export failure: $source" >&2
                    exit 1
                  fi
                  if bootstrap-source "$source" > actual 2> error; then
                    echo "Expected bootstrap export failure: $source" >&2
                    exit 1
                  fi
                  test ! -s expected
                  test -s cue-error
                  test ! -s actual
                  test -s error
                done
                # These selected domain/syntax rejections must also fail upstream.
                for source in ${../../bootstrap/source}/rejected/ordering-{boolean,mixed}.cue ${../../bootstrap/source}/rejected/logic-{left,selected,eager,or-eager}.cue ${../../bootstrap/source}/rejected/call-{domain,arity,empty,name-newline}.cue ${../../bootstrap/source}/rejected/list-index-{range,negative,type,close}.cue ${../../bootstrap/source}/rejected/slice-{range,domain,stride}.cue ${../../bootstrap/source}/rejected/conjunction-{domain,close}.cue ${../../bootstrap/source}/rejected/bounds-exclusive-domain.cue ${../../bootstrap/source}/rejected/not-integer.cue ${../../bootstrap/source}/rejected/null-conflict.cue ${../../bootstrap/source}/rejected/radix-uppercase-{binary,octal}.cue; do
                  if cue export "$source" --out json > expected 2> cue-error; then exit 1; fi
                  test ! -s expected
                  test -s cue-error
                done
                for source in ${../../bootstrap/source}/rejected/*.cue; do
                  if bootstrap-source "$source" > actual 2> error; then
                    echo "Expected rejection: $source" >&2
                    exit 1
                  fi
                  test ! -s actual
                  test -s error
                done
                touch "$out"
              '';
          bootstrap-values =
            pkgs.runCommand "cuestacean-bootstrap-values"
              {
                nativeBuildInputs = [
                  (executor pkgs)
                  pkgs.cue
                  pkgs.jq
                ];
              }
              ''
                set -euo pipefail
                for fixture in lists list-expressions conjunction list-slicing optional-slices nested-lists records records-unify record-expressions nested-records nested-records-unify mixed-collections mixed-unify collection-index-record tests/valid/lists-unify; do
                  probe="''${fixture##*/}"
                  # Marshal in pinned CUE, not jq: keep every i64 exact.
                  printf '%s\n' "$(cue export ${../../bootstrap/tests/upstream}/"$probe.cue" --out text)" > expected
                  for binary in bootstrap-executor bootstrap-generated; do
                    if [ "$binary" = bootstrap-executor ]; then
                      "$binary" ${jsonExports pkgs}/"$fixture.json" ${jsonExports pkgs}/evaluation.json > actual
                    else
                      "$binary" ${jsonExports pkgs}/"$fixture.json" > actual
                    fi
                    diff -u expected actual
                  done
                done
                if cue export ${../../bootstrap/tests/upstream/conjunction-conflict.cue} --out json > expected 2> cue-error; then exit 1; fi
                test ! -s expected
                test -s cue-error
                for binary in bootstrap-executor bootstrap-generated; do
                  if [ "$binary" = bootstrap-executor ]; then
                    if "$binary" ${jsonExports pkgs}/conjunction-conflict.json ${jsonExports pkgs}/evaluation.json > actual 2> error; then exit 1; fi
                  else
                    if "$binary" ${jsonExports pkgs}/conjunction-conflict.json > actual 2> error; then exit 1; fi
                  fi
                  test ! -s actual
                  grep -Fx 'conflicting integer values 1 and 2' error
                done
                for pair in list-slicing:range list-slicing:domain optional-slices:range optional-slices:domain; do
                  mode="''${pair#*:}"
                  fixture="''${pair%:*}-$mode"
                  if cue export ${../../bootstrap/tests/upstream}/"$fixture.cue" --out json > expected 2> cue-error; then exit 1; fi
                  test ! -s expected
                  test -s cue-error
                  if [ "$mode" = range ]; then message='list slice out of range'; else message='list slicing requires a concrete closed list and integer endpoints'; fi
                  for binary in bootstrap-executor bootstrap-generated; do
                    if [ "$binary" = bootstrap-executor ]; then
                      if "$binary" ${jsonExports pkgs}/"$fixture.json" ${jsonExports pkgs}/evaluation.json > actual 2> error; then exit 1; fi
                    else
                      if "$binary" ${jsonExports pkgs}/"$fixture.json" > actual 2> error; then exit 1; fi
                    fi
                    test ! -s actual
                    grep -Fx "$message" error
                  done
                done
                for fixture in records-conflict records-fields-conflict nested-records-conflict nested-records-scalar-conflict mixed-conflict; do
                  if cue export ${../../bootstrap/tests/upstream}/"$fixture.cue" --out json > expected 2> cue-error; then exit 1; fi
                  test ! -s expected
                  test -s cue-error
                  grep -E 'conflicting values|field not allowed' cue-error
                  for binary in bootstrap-executor bootstrap-generated; do
                    if [ "$binary" = bootstrap-executor ]; then
                      if "$binary" ${jsonExports pkgs}/"$fixture.json" ${jsonExports pkgs}/evaluation.json > actual 2> error; then exit 1; fi
                    else
                      if "$binary" ${jsonExports pkgs}/"$fixture.json" > actual 2> error; then exit 1; fi
                    fi
                    test ! -s actual
                    grep -Fx 'conflicting closed record values' error
                  done
                done
                for fixture in list-length lists-equal list-indexing collection-index selectors exclusive-bounds records-index records-length records-equal records-logical; do
                  cue export ${../../bootstrap/tests/upstream}/"$fixture.cue" --out json > expected
                  if [ "$fixture" = lists-equal ]; then input=tests/valid/$fixture; else input=$fixture; fi
                  bootstrap-executor ${jsonExports pkgs}/"$input.json" ${jsonExports pkgs}/evaluation.json > actual
                  diff -u expected actual
                  bootstrap-generated ${jsonExports pkgs}/"$input.json" > actual
                  diff -u expected actual
                done
                cue export ${../../bootstrap/tests/upstream/string-length.cue} --out json > expected
                for binary in bootstrap-executor bootstrap-generated; do
                  if [ "$binary" = bootstrap-executor ]; then
                    "$binary" ${jsonExports pkgs}/string-length.json ${jsonExports pkgs}/evaluation.json > actual
                  else
                    "$binary" ${jsonExports pkgs}/string-length.json > actual
                  fi
                  diff -u expected actual
                done
                for pair in concrete:strings empty:tests/valid/strings-empty equal:tests/valid/strings-equal concatenated:concatenation; do
                  property="''${pair%%:*}"
                  fixture="''${pair#*:}"
                  cue export ${../../bootstrap/tests/upstream/strings.cue} -e "$property" --out json | jq -c . > expected
                  for binary in bootstrap-executor bootstrap-generated; do
                    if [ "$binary" = bootstrap-executor ]; then
                      "$binary" ${jsonExports pkgs}/"$fixture.json" ${jsonExports pkgs}/evaluation.json > actual
                    else
                      "$binary" ${jsonExports pkgs}/"$fixture.json" > actual
                    fi
                    # Normalize string spelling only; never round numeric scalars.
                    jq -e 'type == "string"' actual > /dev/null
                    jq -c . actual > normalized
                    diff -u expected normalized
                  done
                done
                for pair in equal:equality notEqual:inequality mixed:tests/valid/equality-mixed; do
                  property="''${pair%%:*}"
                  fixture="''${pair#*:}"
                  cue export ${../../bootstrap/tests/upstream/equality.cue} -e "$property" --out json > expected
                  for binary in bootstrap-executor bootstrap-generated; do
                    if [ "$binary" = bootstrap-executor ]; then
                      "$binary" ${jsonExports pkgs}/"$fixture.json" ${jsonExports pkgs}/evaluation.json > actual
                    else
                      "$binary" ${jsonExports pkgs}/"$fixture.json" > actual
                    fi
                    jq -e 'type == "boolean"' actual > /dev/null
                    diff -u expected actual
                  done
                done
                for pair in integer:ordering text:ordering-text; do
                  property="''${pair%%:*}"
                  fixture="''${pair#*:}"
                  cue export ${../../bootstrap/tests/upstream/ordering.cue} -e "$property" --out json > expected
                  for binary in bootstrap-executor bootstrap-generated; do
                    if [ "$binary" = bootstrap-executor ]; then
                      "$binary" ${jsonExports pkgs}/"$fixture.json" ${jsonExports pkgs}/evaluation.json > actual
                    else
                      "$binary" ${jsonExports pkgs}/"$fixture.json" > actual
                    fi
                    jq -e 'type == "boolean"' actual > /dev/null
                    diff -u expected actual
                  done
                done
                for pair in and:logic-and or:logic-or not:not; do
                  property="''${pair%%:*}"
                  fixture="''${pair#*:}"
                  cue export ${../../bootstrap/tests/upstream/logic.cue} -e "$property" --out json > expected
                  for binary in bootstrap-executor bootstrap-generated; do
                    if [ "$binary" = bootstrap-executor ]; then
                      "$binary" ${jsonExports pkgs}/"$fixture.json" ${jsonExports pkgs}/evaluation.json > actual
                    else
                      "$binary" ${jsonExports pkgs}/"$fixture.json" > actual
                    fi
                    jq -e 'type == "boolean"' actual > /dev/null
                    diff -u expected actual
                  done
                done
                for pair in nullValue:null combined:top-null; do
                  property="''${pair%%:*}"
                  fixture="''${pair#*:}"
                  cue export ${../../bootstrap/tests/upstream/lattice.cue} -e "$property" --out json > expected
                  for binary in bootstrap-executor bootstrap-generated; do
                    if [ "$binary" = bootstrap-executor ]; then
                      "$binary" ${jsonExports pkgs}/"$fixture.json" ${jsonExports pkgs}/evaluation.json > actual
                    else
                      "$binary" ${jsonExports pkgs}/"$fixture.json" > actual
                    fi
                    jq -e 'type == "null"' actual > /dev/null
                    diff -u expected actual
                  done
                done
                if cue export ${../../bootstrap/tests/upstream/lattice.cue} -e top --out json > expected 2> cue-error; then exit 1; fi
                test ! -s expected
                test -s cue-error
                for binary in bootstrap-executor bootstrap-generated; do
                  if [ "$binary" = bootstrap-executor ]; then
                    if "$binary" ${jsonExports pkgs}/top.json ${jsonExports pkgs}/evaluation.json > actual 2> error; then exit 1; fi
                  else
                    if "$binary" ${jsonExports pkgs}/top.json > actual 2> error; then exit 1; fi
                  fi
                  test ! -s actual
                  test -s error
                done
                for fixture in strings-incomplete strings-conflict strings-mixed; do
                  case "$fixture" in
                    strings-incomplete) probe=${../../bootstrap/tests/upstream/strings.cue}; field=abstract ;;
                    strings-conflict) probe=${../../bootstrap/tests/upstream/string-conflict.cue}; field=value ;;
                    strings-mixed) probe=${../../bootstrap/tests/upstream/string-mixed.cue}; field=value ;;
                  esac
                  if cue export "$probe" -e "$field" --out json > expected 2> cue-error; then exit 1; fi
                  test ! -s expected
                  test -s cue-error
                  for binary in bootstrap-executor bootstrap-generated; do
                    if [ "$binary" = bootstrap-executor ]; then
                      if "$binary" ${jsonExports pkgs}/tests/valid/"$fixture.json" ${jsonExports pkgs}/evaluation.json > actual 2> error; then exit 1; fi
                    else
                      if "$binary" ${jsonExports pkgs}/tests/valid/"$fixture.json" > actual 2> error; then exit 1; fi
                    fi
                    test ! -s actual
                    test -s error
                  done
                done
                touch "$out"
              '';
          bootstrap-export = jsonExports pkgs;
        }
      );

      formatter = kolohelios-nix.formatter;
    };
}
