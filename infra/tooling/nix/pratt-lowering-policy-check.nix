# Independent Pratt lowering policy verification.
{
  pkgs,
  bootstrapRoot,
  nativePolicy,
  specExporter,
  exporterSources,
  prattTables,
  tableSources,
  prattNames,
  jsonExports,
  executor,
  legacyCodegenSeed,
  codegenSeed,
  defaultObserver,
  nativeInstructionCodegen,
  defaultTrace,
  candidateCue ? null,
}:
let
  inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
  candidate = candidateCue != null;
  name =
    if candidate then
      "cue-v018-candidate-pratt-lowering-policy"
    else
      "cuestacean-native-pratt-lowering-policy-verification";
  policyRoutes =
    if candidate then
      import ./pratt-verifier-oracle.nix {
        inherit pkgs;
        stage = ../pratt-verifier-stage.py;
      }
      + ''
        raw() { candidate_pratt export "''${1:-$selector}" raw "''${owners[@]}"; }
        complete() { candidate_pratt export "''${2:-$selector}" policy "''${@:1:1}"; }
      ''
    else
      ''
        raw() { cue export "$schema" "$bridge" "$selector" "''${owners[@]}" "$@"; }
        complete() { cue export "$schema" "$bridge" "$selector" "$@"; }
      '';
in
pkgs.runCommand name { } ''
  set -euo pipefail
  for forbidden in ${pkgs.cue} ${pkgs.cue.drvPath} ${pkgs.cue.src}${extraForbidden} \
    ${jsonExports} ${jsonExports.drvPath} \
    ${executor} ${executor.drvPath} \
    ${legacyCodegenSeed} ${legacyCodegenSeed.drvPath} \
    ${codegenSeed} ${codegenSeed.drvPath} \
    ${defaultObserver} ${defaultObserver.drvPath} \
    ${nativeInstructionCodegen} ${nativeInstructionCodegen.drvPath} \
    ${defaultTrace} ${defaultTrace.drvPath}; do
    if grep -Fx "$forbidden" ${nativePolicy.buildClosure}/store-paths; then
      echo "forbidden Pratt policy construction dependency: $forbidden" >&2; exit 1
    fi
  done
  test "$(find ${nativePolicy.sources} -type f | wc -l)" -eq 3
  test "$(find ${tableSources} -type f | wc -l)" -eq 2
  test "$(find ${exporterSources} -type f | wc -l)" -eq 11
  mkdir -p "$out" "$PWD/probe/home"
  cd probe
  exporter=${specExporter}/bin/cuestacean-spec-export
  oracle=${goCue}/bin/cue
  codegen=${executor}/bin/bootstrap-pratt-codegen
  jq=${pkgs.jq}/bin/jq
  rustfmt=${pkgs.rustfmt}/bin/rustfmt
  for binary in "$exporter" "$oracle" "$codegen" "$jq" "$rustfmt"; do
    test -r "$binary" && test -x "$binary"
    case "$binary" in /*) ;; *) exit 1 ;; esac
  done
  native() { env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" native-policy-package.cue "$1"; }
  cue() { env -i HOME="$PWD/home" PATH=/nonexistent "$oracle" "$@"; }
  json() { env -i HOME="$PWD/home" PATH=/nonexistent "$jq" -S .; }
  format() { env -i HOME="$PWD/home" PATH=/nonexistent "$rustfmt" --edition 2024; }
  generate() { env -i HOME="$PWD/home" PATH=/nonexistent "$codegen" "$@" | format; }
  ${nativePolicy.composition}
  schema=${bootstrapRoot + "/schema.cue"}
  bridge=${bootstrapRoot + "/pratt-lowering-fragments.cue"}
  selector=${bootstrapRoot + "/pratt-lowering.cue"}
  cp ${nativePolicy.sources}/*.cue .
  cp ${tableSources}/pratt-lowering-tables.cue .
  owners=(pratt-lowering-body.cue pratt-add-policy.cue pratt-lowering-tables.cue)
  ${pkgs.lib.removeSuffix "\n" policyRoutes}
  native pratt-lowering-body.cue > body.json
  native pratt-add-policy.cue > add.json
  cp ${prattTables}/pratt-lowering-tables.json tables.json
  assemble body.json add.json tables.json policy.json
  cmp policy.json ${nativePolicy.artifact}/pratt-lowering.json
  cmp policy.json ${jsonExports}/pratt-lowering.json
  test "$(wc -c < policy.json)" -eq 11423
  raw | json > raw.json
  complete policy.json | json > validated.json
  cmp policy.json raw.json; cmp policy.json validated.json
  for control in ${prattNames}; do
    generate ${jsonExports}/"$control.json" policy.json > control.rs
    cmp control.rs ${bootstrapRoot + "/generated"}/"$(basename "$control").rs"
  done
  override=${bootstrapRoot + "/tests/valid/pratt-lowering-no-increment.cue"}
  raw "$override" | json > override.json
  cmp override.json ${jsonExports}/tests/valid/pratt-lowering-no-increment.json
  generate ${jsonExports}/pratt.json override.json > override.rs
  cmp override.rs ${bootstrapRoot + "/generated/pratt-no-increment.rs"}
  if complete policy.json "$override" > failed.json 2> failed.err; then exit 1; fi
  test ! -s failed.json; grep -F 'conflicting values' failed.err
  no_export() {
    if complete "$@" > failed.json 2> failed.err; then exit 1; fi
    test ! -s failed.json; grep -F 'incomplete value' failed.err
    ${
      if candidate then
        ''candidate_pratt eval "$selector" policy "$@"''
      else
        ''cue eval "$schema" "$bridge" "$selector" "$@"''
    } > /dev/null
  }
  no_export
  env -i HOME="$PWD/home" PATH=/nonexistent "$jq" -c \
    '([.aliases | keys[] | ["aliases", .]] + [.cases | keys[] | ["cases", .]])[]' policy.json > slots
  test "$(wc -l < slots)" -eq 47
  while read -r slot; do
    env -i HOME="$PWD/home" PATH=/nonexistent "$jq" --argjson slot "$slot" 'delpaths([$slot])' policy.json > missing.json
    no_export missing.json
  done < slots
  for other in pratt-add-policy.cue pratt-lowering-tables.cue; do
    if env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" pratt-lowering-body.cue "$other" > failed.json 2> failed.err; then exit 1; fi
    test ! -s failed.json; grep -F 'unsupported:' failed.err
  done
  printf '%s\n' '{"formatVersion":1,"body":[{"op":"setBindingPower","value":{"op":"add","left":{"op":"integer","value":1},"right":{"op":"integer","value":2}}},{"op":"scanSelector"},{"op":"parseGroup","minimum":{"op":"integer","value":0}}]}' > tiny.json
  # Independent COMPLETE predicted source, one authoritative owner at a time.
  for variant in body add tables; do
    power=set_binding_power; addition=binding_add; group=parse_group
    case "$variant" in
      body) substitute pratt-lowering-body.cue variant.cue --replace-fail '_frame.set_binding_power(' '_frame.set_binding_power_changed('; power=set_binding_power_changed ;;
      add) substitute pratt-add-policy.cue variant.cue --replace-fail '_frame.binding_add(' '_frame.binding_changed('; addition=binding_changed ;;
      tables) substitute pratt-lowering-tables.cue variant.cue --replace-fail '"parse_group"' '"parse_group_changed"'; group=parse_group_changed ;;
    esac
    native variant.cue > variant.json
    b=body.json; a=add.json; t=tables.json
    changed=("''${owners[@]}")
    case "$variant" in body) b=variant.json; changed[0]=variant.cue ;; add) a=variant.json; changed[1]=variant.cue ;; tables) t=variant.json; changed[2]=variant.cue ;; esac
    assemble "$b" "$a" "$t" variant-policy.json
    cp variant-policy.json "$out/owner-$variant-policy.json"
    if cmp -s variant-policy.json policy.json; then exit 1; fi
    ${
      if candidate then
        ''candidate_pratt export "$selector" raw "''${changed[@]}"''
      else
        ''cue export "$schema" "$bridge" "$selector" "''${changed[@]}"''
    } | json > variant-raw.json
    cmp variant-policy.json variant-raw.json
    generate tiny.json variant-policy.json > "$variant.rs"
    format > "$variant-expected.rs" <<RUST
  // Generated by bootstrap-pratt-codegen. Do not edit by hand.
  use crate::parser::{Error, Frame};
  pub fn execute(_frame: &mut Frame<'_, '_>) -> Result<(), Error> {
      _frame.step()?;
      _frame.$power(_frame.$addition(1u8, 2u8)?)?;
      _frame.step()?;
      _frame.scan_selector()?;
      _frame.step()?;
      _frame.$group(0u8)?;
      Ok(())
  }
  RUST
    cmp "$variant.rs" "$variant-expected.rs"
  done
  for invalid in opcode shape unbound; do
    case "$invalid" in
      opcode) replacement='{op: "unknownNativePrattOp"}' ;;
      shape) replacement='{op: "text", value: true}' ;;
      unbound) replacement='{op: "get", name: "missingNativeBinding"}' ;;
    esac
    substitute pratt-lowering-body.cue invalid.cue --replace-fail '{op: "text", value: "_frame.minimum()"}' "$replacement"
    native invalid.cue > invalid.json
    assemble invalid.json add.json tables.json malformed.json
    cp malformed.json "$out/malformed-$invalid-policy.json"
    if test "$invalid" = unbound; then complete malformed.json > schema-valid.json
    else
      if complete malformed.json > invalid-schema.json 2> invalid-schema.err; then exit 1; fi
      test ! -s invalid-schema.json && test -s invalid-schema.err${pkgs.lib.optionalString candidate "\n    grep -q '^cases\\.minimum[:.]' invalid-schema.err"}
      cp invalid-schema.err "$out/$invalid-schema.err"
    fi
    if env -i HOME="$PWD/home" PATH=/nonexistent "$codegen" tiny.json malformed.json > invalid.rs 2> invalid.err; then exit 1; fi
    test ! -s invalid.rs && test -s invalid.err
    case "$invalid" in
      opcode) grep -F 'unknown variant `unknownNativePrattOp`' invalid.err ;;
      shape) grep -F 'invalid type: boolean `true`, expected a string' invalid.err ;;
      unbound) grep -F 'unknown binding' invalid.err ;;
    esac
    cp invalid.err "$out/$invalid-typed.err"
  done
  cp tiny.json policy.json override.json body.rs add.rs tables.rs *-expected.rs "$out/"
  cp ${nativePolicy.buildClosure}/store-paths "$out/native-build-paths"
  cp ${nativePolicy.buildClosure}/registration "$out/native-build-registration"
  printf '%s\n' ${specExporter.drvPath} ${nativePolicy.artifact.drvPath} > "$out/native-build-roots"
''
