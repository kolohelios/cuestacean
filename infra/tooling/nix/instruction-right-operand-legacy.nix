# Bounded verifier projection, not a replacement for historical CUE composition.
{ pkgs, bootstrapRoot }:
let
  natural = bootstrapRoot + "/lowering.cue";
  leftTwice = bootstrapRoot + "/tests/valid/lowering-left-twice.cue";
  reverse = bootstrapRoot + "/tests/valid/lowering-reverse.cue";
in
''
  ${pkgs.lib.removeSuffix "\n" (import ./instruction-verifier-oracle.nix { inherit pkgs; })}
  require_digest() { printf '%s  %s\n' "$1" "$2" | sha256sum --check --status; }

  stage_instruction_bridge
  if ! require_digest 74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27 "$staged_bridge"; then
    echo 'unexpected current instruction bridge projection' >&2; exit 125
  fi
  # Start with the byte-exact inverse (inline R and its unresolved preference).
  # See docs/upstream-v0.18-instruction-right-operand-legacy.md.
  if ! require_digest 614eeb08cb376d374b0c70054cf6cb35d779713303e23dd5d4a2c6715afd0afd old-bridge.cue; then
    echo 'unexpected reconstructed right-operand bridge' >&2; exit 125
  fi
  substitute old-bridge.cue old-closed.cue \
    --replace-fail $'\t\t#InstructionBinaryTables.aliases\n' $'\t\tfor key, value in #InstructionBinaryTables.aliases {"\\(key)": value}\n' \
    --replace-fail $'\taliases: {\n' $'\taliases: close({\n' \
    --replace-fail $'\n\t}\n\tmodule: [{' $'\n\t})\n\tmodule: [{' \
    --replace-fail $'\tcases: {\n\t\t"null": _' $'\tcases: close({\n\t\t"null": _' \
    --replace-fail $'\t\tlistSlice: _\n\t}\n}' $'\t\tlistSlice: _\n\t})\n}'
  if ! require_digest 9bfdeb395b3e5f09c956c544422567220180fa4d16b7710baffc3a3b14f98b58 old-closed.cue; then
    echo 'unexpected legacy instruction bridge projection' >&2; exit 125
  fi

  legacy_positive_digest() {
    case "$1" in
      ${natural}) printf '%s\n' d6f9f6cc2dc8d8108082c0c0c82f1351ae54059021e50c11f5000584c1d79f21 ;;
      ${leftTwice}) printf '%s\n' 81b29cbbff20c10458dc560281e70709185204a63c5e226b9dd9386acfa241b1 ;;
      ${reverse}) printf '%s\n' 197c4d35e06203dbbb314fab378da1eb3929750f9c434a2468f7dafab461007b ;;
      *) echo 'selector outside the qualified legacy right-operand scope' >&2; return 125 ;;
    esac
  }

  # Called only by policy's full export, after every gate. In legacy mode the
  # Binary gate still receives old-bridge.cue, not either staged bridge.
  full_right_operand() {
    test "$1" = export || exit 125
    case "$mode" in
      accepted|backfill|missing-right)
        test "$bridge" = "$originalBridge" || exit 125
        full_instruction "$@"
        return
        ;;
      legacy) legacy_positive_digest "$context" >/dev/null || exit 125 ;;
      legacy-extra-case|legacy-reviewed-extra-case)
        test "$context" = legacy-extra-case.cue &&
          require_digest 3d9a42bf7dc602919bc0d2ed1ae31354e2d60f3d20db9f21512622df250bc8c3 "$context" || exit 125
        ;;
      *) exit 125 ;;
    esac
    test "$bridge" = old-bridge.cue || exit 125
    local staged_bridge=old-closed.cue
    # The reviewed control is explicitly unprojected, not a fallback.
    if test "$mode" = legacy-reviewed-extra-case; then staged_bridge=old-bridge.cue; fi
    full_instruction "$@"
  }

  check_legacy_positive() (
    # The original comparison covers accepted forward / legacy reverse.
    # Exercise their other orders against the same fixed complete policy.
    caseSelector=$1
    digest=$(legacy_positive_digest "$caseSelector")
    require_digest "$digest" current.json
    policy accepted "$caseSelector" reverse | json > accepted-reverse.json
    bridge=old-bridge.cue
    policy legacy "$caseSelector" forward | json > legacy-forward.json
    cmp current.json accepted-reverse.json
    cmp current.json legacy-forward.json
  )

  check_legacy_extra_case() (
    # Closing cases deliberately changes admission: don't claim parity here.
    printf '%s\n' 'package bootstrap' "" \
      '#InstructionLowering & {cases: unknown: {op: "text", value: "unused"}}' > legacy-extra-case.cue
    reviewed=${pkgs.cue}/bin/cue
    test -f "$reviewed" && test -r "$reviewed" && test -x "$reviewed" || exit 125
    bridge=old-bridge.cue
    # The probe is not one of the three qualified selectors in ordinary legacy mode.
    status=0
    (policy legacy legacy-extra-case.cue forward) > legacy-scope.out 2> legacy-scope.err || status=$?
    test "$status" -eq 125 && test ! -s legacy-scope.out || exit 1
    IFS= read -r heading < legacy-scope.err
    test "$heading" = 'selector outside the qualified legacy right-operand scope'

    for direction in forward reverse; do
      receipt=legacy-extra-case-$direction
      oracle="$reviewed" policy legacy-reviewed-extra-case legacy-extra-case.cue "$direction" \
        > "$receipt-reviewed.json" 2> "$receipt-reviewed.err"
      test ! -s "$receipt-reviewed.err"
      query -e '.cases.unknown == {op: "text", value: "unused"}' "$receipt-reviewed.json" > /dev/null
      query -S 'del(.cases.unknown)' "$receipt-reviewed.json" > "$receipt-reviewed-base.json"
      cmp canonical/raw-policy.json "$receipt-reviewed-base.json"

      rm -f full-export-started
      status=0
      (policy legacy-extra-case legacy-extra-case.cue "$direction") \
        > "$receipt.json" 2> "$receipt.err" || status=$?
      test "$status" -eq 1 && test -f full-export-started && test ! -s "$receipt.json" || exit 1
      IFS= read -r heading < "$receipt.err"
      test "$heading" = 'cases.unknown: field not allowed:'
    done
  )
''
