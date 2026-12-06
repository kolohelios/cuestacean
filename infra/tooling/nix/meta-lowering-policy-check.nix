# Independent meta policy verification and closure receipts.
{
  pkgs,
  bootstrapRoot,
  nativePolicy,
  specExporter,
  jsonExports,
  executor,
  defaultObserver,
  defaultTrace,
  candidateCue ? null,
}:
let
  inherit (import ./verifier-cue.nix { inherit pkgs candidateCue; }) goCue extraForbidden;
  name =
    if candidateCue == null then
      "cuestacean-native-meta-lowering-policy-verification"
    else
      "cue-v018-candidate-meta-lowering-policy";
in
pkgs.runCommand name { } ''
  set -euo pipefail
  # Schema/oracle/compiler are verifiers, never constructor inputs.
  for forbidden in ${pkgs.cue} ${pkgs.cue.drvPath} ${pkgs.cue.src}${extraForbidden} \
    ${jsonExports} ${jsonExports.drvPath} \
    ${executor} ${executor.drvPath} \
    ${defaultObserver} ${defaultObserver.drvPath} \
    ${defaultTrace} ${defaultTrace.drvPath}; do
    if grep -Fx "$forbidden" ${nativePolicy.buildClosure}/store-paths; then
      echo "forbidden meta construction dependency: $forbidden" >&2
      exit 1
    fi
  done
  mkdir -p "$out" "$PWD/probe/home"
  cd probe
  exporter=${specExporter}/bin/cuestacean-spec-export
  oracle=${goCue}/bin/cue
  codegen=${executor}/bin/bootstrap-lower-codegen
  jq=${pkgs.jq}/bin/jq
  rustfmt=${pkgs.rustfmt}/bin/rustfmt
  for binary in "$exporter" "$oracle" "$codegen" "$jq" "$rustfmt"; do
    test -r "$binary" && test -x "$binary"
    case "$binary" in /*) ;; *) exit 1 ;; esac
  done
  native() { env -i HOME="$PWD/home" PATH=/nonexistent "$exporter" "$@"; }
  cue() { env -i HOME="$PWD/home" PATH=/nonexistent "$oracle" "$@"; }
  json() { env -i HOME="$PWD/home" PATH=/nonexistent "$jq" -S .; }
  format() { env -i HOME="$PWD/home" PATH=/nonexistent "$rustfmt" --edition 2024; }
  generate() { env -i HOME="$PWD/home" PATH=/nonexistent "$codegen" "$@" | format; }
  compose() {
    test "$(wc -c < "$1")" -le 65536
    test "$(wc -c < "$2")" -le 65536
    env -i HOME="$PWD/home" PATH=/nonexistent "$jq" -s -S \
      -f ${bootstrapRoot + "/compose-policy.jq"} "$1" "$2" > "$3"
    test "$(wc -c < "$3")" -le 65536
  }
  assemble() {
    compose "$1" "$2" part.json
    compose part.json "$3" "$4"
  }
  no_export() {
    if cue export "$@" > failed.json 2> failed.err; then exit 1; fi
    test ! -s failed.json && test -s failed.err
  }
  ${pkgs.lib.removeSuffix "\n" (
    import ./meta-policy-oracle.nix {
      inherit bootstrapRoot nativePolicy jsonExports;
    }
  )}

  # Source-to-emitted-source control, with a wholly hand-authored driver.
  substitute body.cue variant-body.cue --replace-fail \
    '// Generated lowering driver.' '// Native body control.\n// Generated lowering driver.'
  native package.cue variant-body.cue > variant-body.json
  assemble variant-body.json text.json next.json variant.json
  cue export "$schema" "$bridge" "$selector" variant-body.cue text.cue next.cue | json > raw-variant.json
  cmp variant.json raw-variant.json
  printf '%s\n' '{"formatVersion":1,"cases":{"tiny":{"op":"text","value":"tiny"}}}' > tiny.json
  generate tiny.json variant.json > tiny.rs
  format > expected-tiny.rs <<'RUST'
  // Native body control.
  // Generated lowering driver. Do not edit.
  use bootstrap_executor::lowering::{self, Context, Driver, Error};
  use serde_json::Value;

  pub struct Compiled;

  impl Driver for Compiled {
      fn render(&self, ctx: &mut Context, _node: &Value, _depth: usize) -> Result<String, Error> {
          match lowering::instruction_op(_node)? {
              "tiny" => ctx.text("tiny"),
              op => Err(lowering::missing_case(op)),
          }
      }
  }

  pub fn lower(node: &Value) -> Result<String, Error> {
      Context::run(node, &Compiled)
  }
  RUST
  cmp tiny.rs expected-tiny.rs

  # Ordinary root context supplies the new typed target BEFORE decoding.
  # Native inputs contain no #MetaLowering reference and retain both arms.
  printf '%s\n' 'package bootstrap' \
    '{aliases:{text:"emitForced"},cases:{emitForced:{op:"text",value:"ctx.text(\"forced\")"}}}' > text-context.cue
  printf '%s\n' 'package bootstrap' \
    '{aliases:{nextRule:"emitStepBack"},cases:{emitStepBack:{op:"text",value:"frame.step()?; frame.previous_rule()?;\n"}}}' > next-context.cue
  for which in text next; do
    native "$which.cue" "$which-context.cue" > forced-alias.json
    if test "$which" = text; then
      assemble body.json forced-alias.json next.json forced.json
      fixture=meta-lowering-forced
      input=lowering-numbers
      golden=lowering-meta-forced
    else
      assemble body.json text.json forced-alias.json forced.json
      fixture=meta-driver-previous
      input=meta-driver-keys
      golden=meta-driver-previous
    fi
    cmp forced.json ${jsonExports}/tests/valid/"$fixture.json"
    cue export "$schema" "$bridge" "$selector" body.cue text.cue next.cue \
      "$which-context.cue" | json > raw-forced.json
    cmp forced.json raw-forced.json
    generate ${jsonExports}/tests/valid/"$input.json" forced.json > forced.rs
    cmp forced.rs ${bootstrapRoot + "/generated"}/"$golden.rs"
    no_export "$schema" "$bridge" "$selector" policy.json "$which-context.cue"
    cp failed.err "$which-late-override.err"
  done

  for invalid in opcode shape; do
    if test "$invalid" = opcode; then
      substitute body.cue invalid.cue --replace-fail 'op: "concat"' 'op: "unknownNativeControl"'
    else
      substitute body.cue invalid.cue --replace-fail 'formatVersion: 1' 'formatVersion: "wrong"'
    fi
    native package.cue invalid.cue > invalid-body.json
    assemble invalid-body.json text.json next.json invalid.json
    no_export "$schema" "$bridge" "$selector" invalid.cue text.cue next.cue
    if env -i HOME="$PWD/home" PATH=/nonexistent "$codegen" \
      tiny.json invalid.json > invalid.rs 2> invalid.err; then exit 1; fi
    test ! -s invalid.rs && test -s invalid.err
    cp failed.err "$invalid-schema.err"
    cp invalid.err "$invalid-typed.err"
  done
  cp policy.json tiny.rs expected-tiny.rs *-missing.err *-late-override.err *-schema.err *-typed.err "$out/"
  cp ${nativePolicy.buildClosure}/store-paths "$out/native-build-paths"
  cp ${nativePolicy.buildClosure}/registration "$out/native-build-registration"
  printf '%s\n' ${specExporter.drvPath} ${nativePolicy.artifact.drvPath} > "$out/native-build-roots"
''
