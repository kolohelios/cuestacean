# Assemble the mixed bootstrap JSON bundle using the existing provider routes.
{
  pkgs,
  goCue,
  bootstrapRoot,
  toolingRoot,
  exportFixtures,
  instructionCoreConsumer,
  instructionModuleConsumer,
  canonicalConsumer,
  binaryTables,
  moduleText,
  fixtureNames,
  builderExportFixtures,
  instructionPolicy,
  prattPolicy,
  unifyPolicy,
  scanPolicy,
  metaPolicy,
  astPolicy,
  builders,
  delimiterPrograms,
  scannerFixtures,
  fileProfile,
  vetProfile,
  sliceLower,
  primaryMinimum,
  unaryTables,
  coreCases,
  prattMeetReference ? null,
  decimalMeet ? false,
  stringMeet ? false,
  instructionMeet ? false,
}:
assert !decimalMeet || prattMeetReference != null;
assert !stringMeet || decimalMeet;
assert !instructionMeet || stringMeet;
let
  cueSources = import ./bootstrap-export-sources.nix {
    inherit (pkgs) lib;
    inherit exportFixtures;
    inherit bootstrapRoot;
  };
  # Empty by default, including whitespace, to preserve the reviewed recipe.
  meetHook =
    enabled: script:
    pkgs.lib.optionalString enabled (
      "\n  " + pkgs.lib.replaceStrings [ "\n" ] [ "\n  " ] (pkgs.lib.removeSuffix "\n" script)
    );
in
pkgs.runCommand "cuestacean-bootstrap-json"
  {
    nativeBuildInputs = [
      goCue
      pkgs.jq
    ];
  }
  ''
    ${pkgs.lib.removeSuffix "\n" (
      import ./bootstrap-export-setup.nix {
        inherit
          pkgs
          goCue
          instructionCoreConsumer
          instructionModuleConsumer
          ;
        inherit toolingRoot;
        inherit binaryTables;
        inherit moduleText;
        canonicalConsumer = canonicalConsumer cueSources;
      }
    )}
    for fixture in ${fixtureNames}; do
      echo "exporting $fixture"
      ${
        # Preserve the loop body's indentation in the derivation script.
        pkgs.lib.replaceStrings [ "\n" ] [ "\n  " ] (
          pkgs.lib.removeSuffix "\n" (
            import ./bootstrap-export-native-copies.nix {
              inherit builderExportFixtures;
              inherit instructionPolicy;
              inherit prattPolicy;
              inherit unifyPolicy;
              inherit scanPolicy;
              inherit metaPolicy;
              inherit astPolicy;
              inherit builders delimiterPrograms;
            }
          )
        )
      }
      ${
        # Preserve the loop body's indentation in the derivation script.
        pkgs.lib.replaceStrings [ "\n" ] [ "\n  " ] (
          pkgs.lib.removeSuffix "\n" (
            import ./bootstrap-export-fixture-selection.nix {
              inherit scannerFixtures;
              inherit fileProfile;
              inherit vetProfile;
            }
          )
        )
      }
      ${
        # Preserve the loop body's indentation in the derivation script.
        pkgs.lib.replaceStrings [ "\n" ] [ "\n  " ] (
          pkgs.lib.removeSuffix "\n" (
            import ./bootstrap-export-inputs.nix {
              inherit cueSources;
              inherit sliceLower;
              inherit primaryMinimum;
              inherit unaryTables;
              inherit coreCases;
            }
          )
        )
      }${
        meetHook (prattMeetReference != null) ''
          if [ "$fixture" = tests/valid/pratt-lowering-no-increment ]; then
            ${pkgs.python3}/bin/python3 ${toolingRoot + "/pratt-raw-probe.py"} \
              --stage-no-increment "$PWD/pratt-meet.cue" ${toolingRoot + "/pratt-raw-probe/slots.cue"} \
              "''${inputs[@]}"
            inputs=("''${inputs[0]}" "$PWD/pratt-meet.cue")
          fi
        ''
      }${meetHook decimalMeet ''
        case "$fixture" in
          decimal|integer-literal)
            staged="$PWD/$fixture-meet.cue"
            ${pkgs.python3}/bin/python3 -I -B ${toolingRoot + "/decimal-closedness-probe.py"} \
              --stage-decimal-meet "$staged" ${cueSources} "$fixture" "''${inputs[@]}"
            inputs[1]="$staged"
            ;;
        esac
      ''}${meetHook stringMeet ''
        string_meet_staged=false
        case "$fixture" in
          string-literal|tests/valid/string-no-unicode|tests/valid/string-no-wide|tests/valid/string-nested|tests/valid/string-unrolled)
            staged="$PWD/''${fixture##*/}-meet.cue"
            ${pkgs.python3}/bin/python3 -I -B ${toolingRoot + "/string-literal-closedness-probe.py"} \
              --stage-string-meet "$staged" ${cueSources} "$fixture" "''${inputs[@]}"
            inputs[1]="$staged"
            string_meet_staged=true
            ;;
        esac
      ''}${meetHook instructionMeet ''
        instruction_meet_staged=false
        case "$fixture" in
          tests/valid/lowering-left-twice|tests/valid/lowering-reverse)
            staged="$PWD/''${fixture##*/}-meet.cue"
            ${pkgs.python3}/bin/python3 -I -B ${toolingRoot + "/instruction-closedness-probe.py"} \
              --stage-instruction-meet "$staged" ${cueSources} "$PWD" \
              ${unaryTables}/instruction-unary-tables.json "$fixture.cue" "''${inputs[@]}"
            # Only full exports receive the staged bridge; policy_gates keeps the original.
            inputs[1]="$staged"
            instruction_meet_staged=true
            ;;
        esac
      ''}
      export_policy "''${inputs[@]}" --out json | jq -S . > first.json
      export_policy "''${inputs[@]}" --out json | jq -S . > second.json
      cmp first.json second.json${
        meetHook (prattMeetReference != null) ''
          if [ "$fixture" = tests/valid/pratt-lowering-no-increment ]; then
            # The reviewed JSON is a byte oracle only, never a CUE operand.
            cmp first.json ${prattMeetReference}/tests/valid/pratt-lowering-no-increment.json
            echo "Pratt override matches reviewed bundle bytes"
          fi
        ''
      }${meetHook decimalMeet ''
        case "$fixture" in
          decimal|integer-literal)
            # Comparison only: keep the PROGRAM inputs as source.
            cmp first.json "${prattMeetReference}/$fixture.json"
            echo "$fixture matches reviewed bundle bytes"
            ;;
        esac
      ''}${meetHook stringMeet ''
        if [ "$string_meet_staged" = true ]; then
          cmp first.json "${prattMeetReference}/$fixture.json"
          echo "$fixture matches reviewed bundle bytes"
        fi
      ''}${meetHook instructionMeet ''
        if [ "$instruction_meet_staged" = true ]; then
          cmp first.json "${prattMeetReference}/$fixture.json"
          echo "$fixture matches reviewed bundle bytes"
        fi
      ''}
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
  ''
