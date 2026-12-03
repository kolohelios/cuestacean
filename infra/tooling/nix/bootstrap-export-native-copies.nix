# Copy canonical native DATA into the JSON bundle without invoking Go CUE.
{
  instructionPolicy,
  prattPolicy,
  unifyPolicy,
  scanPolicy,
  metaPolicy,
  astPolicy,
  builders,
  builderExportFixtures,
}:
''
  case "$fixture" in
    lowering)
      mkdir -p "$out"
      cp ${instructionPolicy}/lowering.json "$out/lowering.json"
      continue
      ;;
    pratt-lowering)
      mkdir -p "$out"
      cp ${prattPolicy}/pratt-lowering.json "$out/pratt-lowering.json"
      continue
      ;;
    unify-lowering)
      mkdir -p "$out"
      cp ${unifyPolicy}/unify-lowering.json "$out/unify-lowering.json"
      continue
      ;;
    scan-lowering)
      mkdir -p "$out"
      cp ${scanPolicy}/scan-lowering.json "$out/scan-lowering.json"
      continue
      ;;
    meta-lowering)
      mkdir -p "$out"
      cp ${metaPolicy}/meta-lowering.json "$out/meta-lowering.json"
      continue
      ;;
    ast-lowering)
      mkdir -p "$out"
      cp ${astPolicy}/ast-lowering.json "$out/ast-lowering.json"
      continue
      ;;
    ${builtins.concatStringsSep "|" builderExportFixtures})
      mkdir -p "$(dirname "$out/$fixture.json")"
      cp ${builders}/"$fixture.json" "$out/$fixture.json"
      continue
      ;;
  esac
''
