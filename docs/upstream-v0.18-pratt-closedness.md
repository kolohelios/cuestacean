# Raw Pratt closedness at CUE language v0.18

[#503](https://github.com/kolohelios/cuestacean/issues/503) / [#401](https://github.com/kolohelios/cuestacean/issues/401),
parent `658e1f5e737d9b916ff0cdc7c01461869d0b054c`.
The [mixed construction probe](upstream-v0.18-candidate-build.md) stops on
`pratt-lowering-no-increment`. **The blocking rule is strict embedding:** at
language v0.18, embedding a closed value preserves its closedness at every
level where it is closed. The [body owner](../bootstrap/pratt-lowering-body.cue)
embeds `#PrattLoweringBody` at the root, so its partial shape constrains the
unified root, including fields contributed by sibling files. The body does not
declare `aliases`, or the `add`, `parseMinimum` and `selectorAction` case keys.
The [schema](../bootstrap/schema.cue) and
[bridge](../bootstrap/pratt-lowering-fragments.cue) admitting those slots does
not cancel a second closure constraint. See the fixed candidate spec's
[embedding section](https://github.com/cue-lang/cue/blob/81b90d2963ed1d60b99306e45507fe6d73f37bb5/doc/ref/spec.md#embedding).

## Pinned receipt

On `x86_64-linux`, both packaged executables use Go 1.26.10. The v0.16.1
package prints `cue version (devel)` and `CUE language version v0.16.1`;
the [fixed candidate](upstream-v0.18-candidate-cli.md) prints `cue version
v0.18.0` and `CUE language version v0.18.0`. Their Nix derivations are
`cxgwbvkhgrz3jzy702jhqwm2ysxidi5b-cue-0.16.1.drv` and
`7kcdn1rza8zrapmbq6n07yijcg37fja1-cue-v018-candidate-0.18.0.drv`.
The six files below were byte-compared with the checkout and exported in
bundle argument order directly from the unchanged moduleless store source.
No bundle output, native DATA, or cached JSON was read.

| Executable / language | Status | Stdout bytes | Result |
| --- | ---: | ---: | --- |
| v0.16.1 / default | 0 | 15093 | No stderr; version 1, 40 cases, 7 aliases, `cases.add = {op: "lower", field: "left"}`, `aliases.parseIndex = "parseMinimum"` |
| v0.18.0 / default or explicit v0.18.0 | 1 | 0 | First diagnostic `aliases: field not allowed:`; then `cases.add: 12 errors in empty disjunction:` including `cases.add.field: field not allowed:` |
| v0.18.0 / explicit fallback v0.16.1 or v0.17.0 | 0 | 15093 | No stderr; same fresh JSON bytes as v0.16.1 |

As a separate control, omitting only the body file makes both pins exit 1
with zero stdout and `cases.action: incomplete value`, with no closedness
or empty-disjunction diagnostic. Removing the body is not a repair: it
removes required case values as well as the offending embedding.

## Independent reductions

The smallest root repro here is `root.cue` below: the definition contributes
`a`, and a sibling contributes `b`. It requires no schema, patterns,
comprehensions, aliases, default, local lets or package loading. In the table,
`0` means exact JSON as shown and empty stderr; `1` means exit 1 with **zero
stdout bytes**, not an argument, reference or parse failure.

| Fixture | v0.16.1 | v0.18.0 | What it isolates |
| --- | --- | --- | --- |
| `root.cue` | 0 `{"a":1,"b":2}` | 1 `b: field not allowed:` | Closed root embedding + a new sibling field |
| `embed.cue` | 0 `{"a":1,"b":2}` | 1 `b: field not allowed:` | Same rule inside explicit braces |
| `conjunct.cue` | 1 `b: field not allowed:` | 1 same | Ordinary `&` already enforced closure on both pins |
| `allowed.cue` / `literals.cue` | 0 `{"a":1}` / `{"a":1,"b":2}` | 0 same | An admitted field still works; two literal embeddings do not fail merely for being siblings |
| `nested.cue` | 0 `{"cases":{"add":{"op":"lower","field":"left"}}}` | 1 `cases.add.field: field not allowed:` | The same closure propagates below a shared `cases.add` key, without any disjunction |
| `nested-allowed.cue` | 0 same as old `nested.cue` | 0 same | Declaring the nested field with its type suffices |

Two closer reductions were also run independently. A bridge
`#Bridge: #Schema & {aliases: parseIndex: _}` with
`#Schema: {aliases?: [string & !=""]: string}` and a root `#Bridge` plus
`{aliases: parseIndex: "parseMinimum"}` exports that alias on both pins.
A bridge with `cases: add: _` against a nonempty-string-keyed case map, with
`#Bridge & {cases: add: op: "lower"}` at the root and a separate literal
provider `cases: add: *{op: "text", value: "default"} | {op: "lower", field: "left"}`,
exports the `lower/left` case on both pins. In each reduction, adding a separate
bare `#Body` embedding where `#Body: cases: other: {op: "text", value: "other"}`
leaves v0.16.1 successful but makes v0.18.0 exit 1 with no stdout. The former
then reports `aliases: field not allowed:`, the latter `cases.add.field: field
not allowed:` within an empty disjunction. The keyed schema, the alias
comprehension in the full input, and default elimination are not needed to
trigger the failure. In particular, the full disjunction diagnostic includes
ordinary opcode conflicts from the discarded branches; it is not evidence
that the `lower` arm itself was removed or that defaults changed.

For the small root repro, the candidate fallback at v0.16.1/v0.17.0 succeeds;
explicitly opting into `@experiment(explicitopen)` reproduces the rejection
on v0.16.1 and on the candidate with a v0.17.0 fallback. Splitting `root.cue`
into two `package probe` files in a scratch module gives the same boundary:
with `cue export .`, the candidate exports `{"a":1,"b":2}` at declared
v0.16.1/v0.17.0 and rejects `b` at v0.18.0. A conflicting fallback flag did
not override the module declaration. The old pin succeeds at declared
v0.16.1 and rejects the two newer module versions as too new (exit 1, empty
stdout); those version errors are not closedness controls. These experiments
identify the language gate, not a production version workaround.

## Replay the exact export and the small fixtures

Run from the workspace root in Bash with the store paths already realized
and `jq` available. This only invokes the existing executables and writes
scratch files. It never calls Nix or reads an earlier export.

```bash
(
  set -euo pipefail
  src=/nix/store/88cwgh5vsv8flyfwlps6bl3ks8b68l08-source
  old=/nix/store/nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue
  new=/nix/store/23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue
  files=(schema.cue pratt-lowering-fragments.cue tests/valid/pratt-lowering-no-increment.cue
         pratt-lowering-body.cue pratt-add-policy.cue pratt-lowering-tables.cue)
  for f in "${files[@]}"; do cmp "bootstrap/$f" "$src/$f"; done
  work=$(mktemp -d /tmp/pratt-closedness.XXXXXXXX)
  trap 'rm -rf -- "$work"' EXIT
  cd "$work"
  mkdir old-home new-home
  run() {
    rc=0
    timeout -k 2s 15s env -i HOME="$PWD/$pin-home" PATH=/nonexistent \
      CUE_REGISTRY=none LC_ALL=C TZ=UTC "${!pin}" export "$@" --out json \
      > stdout 2> stderr || rc=$?
    printf '%s %s: exit=%s stdout=%s stderr=%s bytes\n' \
      "$pin" "$*" "$rc" "$(wc -c < stdout)" "$(wc -c < stderr)"
  }
  good() { test "$rc" -eq 0 && test ! -s stderr; }
  bad() {
    test "$rc" -eq 1 && test ! -s stdout && grep -Fx -- "$1" stderr
  }
  json() { good && jq -ceS . stdout | cmp - <(jq -ceS . <<< "$1"); }
  full_json() {
    good
    jq -e '.formatVersion == 1 and (.cases | length) == 40 and
      (.aliases | length) == 7 and .cases.add == {op:"lower",field:"left"} and
      .aliases.parseIndex == "parseMinimum"' stdout > /dev/null
    printf '%s  stdout\n' 9a5340ea9a8a6fc2604a71d10f82aa60b54bbf344ae48450d8da8f45886ad3ae | sha256sum -c
  }
  full_error() {
    bad 'aliases: field not allowed:'
    test "$(head -n 1 stderr)" = 'aliases: field not allowed:'
    grep -Fx 'cases.add: 12 errors in empty disjunction:' stderr
    grep -Fx 'cases.add.field: field not allowed:' stderr
  }
  pin=old; run "${files[@]/#/$src/}"; full_json
  pin=new; run "${files[@]/#/$src/}"; full_error
  run --language-version v0.18.0 "${files[@]/#/$src/}"; full_error
  for v in v0.16.1 v0.17.0; do
    run --language-version "$v" "${files[@]/#/$src/}"; full_json
  done
  without_body=("${files[@]:0:3}" "${files[@]:4}")
  for pin in old new; do
    run "${without_body[@]/#/$src/}"
    test "$rc" -eq 1
    test ! -s stdout
    grep -q '^cases.action: incomplete value ' stderr
    if grep -Eq 'field not allowed:|empty disjunction:' stderr; then exit 1; fi
  done

  printf '%s\n' '#Body: {a: 1}' '#Body' '{b: 2}' > root.cue
  printf '%s\n' '#Body: {a: 1}' '{#Body, b: 2}' > embed.cue
  printf '%s\n' '#Body: {a: 1}' '#Body & {b: 2}' > conjunct.cue
  printf '%s\n' '#Body: {a: 1}' '#Body' 'a: 1' > allowed.cue
  printf '%s\n' '{a: 1}' '{b: 2}' > literals.cue
  printf '%s\n' '#Body: {cases: add: op: "lower"}' '#Body' '{cases: add: field: "left"}' > nested.cue
  printf '%s\n' '#Body: {cases: add: {op: "lower", field: string}}' '#Body' \
    '{cases: add: field: "left"}' > nested-allowed.cue
  { printf '%s\n' '@experiment(explicitopen)'; head -n 3 root.cue; } > strict.cue
  both='{"a":1,"b":2}'
  nested='{"cases":{"add":{"op":"lower","field":"left"}}}'
  for pin in old new; do
    run allowed.cue; json '{"a":1}'
    run literals.cue; json "$both"
    run nested-allowed.cue; json "$nested"
    run conjunct.cue; bad 'b: field not allowed:'
    run strict.cue; bad 'b: field not allowed:'
  done
  pin=old
  run root.cue; json "$both"
  run embed.cue; json "$both"
  run nested.cue; json "$nested"
  pin=new
  run root.cue; bad 'b: field not allowed:'
  run embed.cue; bad 'b: field not allowed:'
  run nested.cue; bad 'cases.add.field: field not allowed:'
  for v in v0.16.1 v0.17.0; do
    run --language-version "$v" root.cue; json "$both"
  done
  run --language-version v0.17.0 strict.cue; bad 'b: field not allowed:'
  run --language-version v0.18.0 root.cue; bad 'b: field not allowed:'
)
```

## Repair candidates and limits

Prefer a **single explicit raw conjunction at the closed schema boundary**.
Keep the closed body private and project only its owned case slots into an
ordinary struct, rather than embedding the entire partial definition at
policy root. Pass that projection, the live add disjunction, the table values
and the context as operands of the schema meet. Keep finite slot definitions
separate from the generic keyed schema; declare each slot without providing a
value. A standalone synthetic example:

```cue
#Body: cases: other: {op: "text", value: "body"}
#Cases: {other: _, add: _}
#Aliases: {parseIndex: _}
#Expr: {op: "text", value: string} | {op: "lower", field: string}
#Policy: {cases: [string & !=""]: #Expr, aliases?: [string & !=""]: string}
#Bridge: #Policy & {cases: #Cases, aliases: #Aliases}
let Body = {cases: other: #Body.cases.other}
let Tables = {aliases: parseIndex: "parseMinimum"}
let Add = {cases: add: *{op: "text", value: "default"} | {op: "lower", field: "left"}}
#Bridge & Body & Tables & Add & {cases: add: op: "lower"}
```

Both pins exit 0 with empty stderr: `cases.add` is `lower/left` as written
and `text/default` without the trailing override conjunct. As separate
conjuncts, `{extra: true}`, `{aliases: typo: "ok"}`,
`{cases: typo: {op: "text", value: "valid shape"}}`, `{cases: other: typo: true}`
and `{cases: add: typo: true}` each exit 1 with empty stdout and a `field not
allowed` diagnostic on both pins. Omitting any one provider (both its `let`
and its operand; no override) exits 1 with `incomplete value`, zero stdout
and `cue eval` still exits 0. Merely projecting the body and leaving the other
inputs as sibling root embeddings was not equivalent: the v0.16.1 toy export
accepted several of the typo controls. The explicit meet matters for the
cross-pin check.

A second option is to keep `#Body` as an operand of the explicit meet but
make its permitted external slots finite and optional. In the toy, remove
`let Body`, change the operand to `#Body` and declare only `cases.add?: _`
and `aliases?: parseIndex?: _` alongside `cases.other` in `#Body`. Both
pins still accept default and override and reject the same extra-field
controls. This couples the body to sibling slot names, so it needs a clear
owner for the slot inventory and proof that it does not affect the native
body export. Neither option needs bare `...` or recursive postfix spread;
spread would discard the very nested closure that needs preserving.

These are scratch shapes, not changes to the six files or evidence that the
actual 47-slot policy can be migrated unchanged. A follow-up must preserve
the [raw ownership and native construction split](native-pratt-lowering-policy.md):
both add arms stay live until refinement, every missing provider slot remains
incomplete rather than synthesized, and the schema and typed gates retain
independent negatives. Verify the actual canonical and no-increment outputs,
all missing-slot and malformed-shape controls, and compiler/driver equivalence
before rerunning the opt-in bundle. Do not substitute materialized policy or
retry a failed native route. This probe did not run a build or preflight,
exercise later bundle fixtures, change the production language/pin, or clear
any other #401 gate. The [opt-in real-policy follow-up](upstream-v0.18-pratt-raw-proof.md)
replays the first repair option against both actual selections without changing
those production inputs.
