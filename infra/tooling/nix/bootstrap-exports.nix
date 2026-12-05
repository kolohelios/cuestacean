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
}:
let
  cueSources = import ./bootstrap-export-sources.nix {
    inherit (pkgs) lib;
    inherit exportFixtures;
    inherit bootstrapRoot;
  };
  # Empty by default, including whitespace, to preserve the reviewed recipe.
  prattHook =
    script:
    pkgs.lib.optionalString (prattMeetReference != null) (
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
      }${prattHook ''
        if [ "$fixture" = tests/valid/pratt-lowering-no-increment ]; then
          ${pkgs.python3}/bin/python3 ${toolingRoot + "/pratt-raw-probe.py"} \
            --stage-no-increment "$PWD/pratt-meet.cue" ${toolingRoot + "/pratt-raw-probe/slots.cue"} \
            "''${inputs[@]}"
          inputs=("''${inputs[0]}" "$PWD/pratt-meet.cue")
        fi
      ''}
      export_policy "''${inputs[@]}" --out json | jq -S . > first.json
      export_policy "''${inputs[@]}" --out json | jq -S . > second.json
      cmp first.json second.json${prattHook ''
        if [ "$fixture" = tests/valid/pratt-lowering-no-increment ]; then
          # The reviewed JSON is a byte oracle only, never a CUE operand.
          cmp first.json ${prattMeetReference}/tests/valid/pratt-lowering-no-increment.json
          echo "Pratt override matches reviewed bundle bytes"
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
