# Select providers and assemble the ordered Go export arguments.
{
  cueSources,
  sliceLower,
  primaryMinimum,
  unaryTables,
  coreCases,
}:
''
  # Every open/context path chooses RAW Module and the complete provider
  # tuple BEFORE constructing any array, never by patching it afterwards.
  module=${cueSources}/instruction-module.cue
  moduleProviders=("$PWD/instruction-module-text.cue" ${cueSources}/instruction-module-first.cue ${cueSources}/instruction-module-step.cue)
  slice_lower_provider "$fixture" ${sliceLower}/slice-lower.json \
    ${cueSources}/slice-lower-default.cue
  primary_minimum_provider "$fixture" \
    ${primaryMinimum "record"}/record-minimum.json \
    ${primaryMinimum "conjunction"}/conjunction-minimum.json \
    ${cueSources}/record-minimum-input.cue ${cueSources}/conjunction-minimum-input.cue
  primary_control_minima_provider "$fixture" \
    ${primaryMinimum "primary-bound"}/primary-bound-minimum.json \
    ${primaryMinimum "primary-call"}/primary-call-minimum.json \
    ${primaryMinimum "primary-list"}/primary-list-minimum.json \
    ${cueSources}/primary-bound-minimum-input.cue \
    ${cueSources}/primary-call-minimum-input.cue \
    ${cueSources}/primary-list-minimum-input.cue
  pratt_minima_provider "$fixture" \
    ${primaryMinimum "pratt-index"}/pratt-index-minimum.json \
    ${primaryMinimum "pratt-slice"}/pratt-slice-minimum.json \
    ${cueSources}/pratt-index-minimum-input.cue \
    ${cueSources}/pratt-slice-minimum-input.cue
  inputs=("${cueSources}/$schema.cue" "''${primary_control_providers[@]}" "''${pratt_minimum_providers[@]}")
  if [ -n "$slice_provider" ]; then inputs+=("$slice_provider"); fi
  if [ -n "$min_provider" ]; then inputs+=("$min_provider"); fi
  for fragment in "''${fragments[@]}"; do inputs+=("${cueSources}/$fragment.cue"); done
  case "$fixture" in
    lowering|tests/valid/lowering-left-twice|tests/valid/lowering-reverse)
      inputs+=("${unaryTables}/instruction-unary-tables.json"
        "$module" "''${moduleProviders[@]}" "$PWD/instruction-binary-tables.cue")
      core=${coreCases}/instruction-core-cases.json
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
''
