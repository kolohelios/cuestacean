# Decimal scanner closedness on the v0.18.0 candidate

[#401](https://github.com/kolohelios/cuestacean/issues/401), parent
`fdb035b5d5192e4345919c358c93e2a14765c5b7`. The
[opt-in Pratt bundle](upstream-v0.18-candidate-build.md#opt-in-pratt-meet-follow-up)
stops at `decimal`. **A statement projected from a closed definition blocks
`#ScanIf` from adding its regular `else` field.** This is observable on the
candidate even with its v0.16.1/v0.17.0 language fallback. It is not the
language-v0.18 gate isolated for [Pratt](upstream-v0.18-pratt-closedness.md).
The [separate opt-in decimal meet bundle](upstream-v0.18-candidate-build.md#opt-in-decimal-meet-follow-up)
now stages the two source meets below; the Pratt-only route still stops at
unchanged `decimal`.

## Unchanged sources, exact bytes and phase

The replay checks the four checkout files against the reviewed store source.
In a moduleless scratch directory, it uses bundle argument order:
[`scanner-schema.cue`](../bootstrap/scanner-schema.cue),
[`decimal-fragments.cue`](../bootstrap/decimal-fragments.cue), then either
[`decimal.cue`](../bootstrap/decimal.cue) or
[`integer-literal.cue`](../bootstrap/integer-literal.cue). It uses no `-e` or
pre-exported input. On Linux x86-64, both executables report Go 1.26.10. The
pinned CLI reports `cue version (devel)` and language v0.16.1; the
[fixed candidate](upstream-v0.18-candidate-cli.md) reports executable and
language v0.18.0. Its `--language-version` flag is not available on the old CLI.

| Whole-input export | v0.16.1, default | v0.18.0, default or explicit v0.16.1/v0.17.0/v0.18.0 |
| --- | --- | --- |
| `decimal` | Exit 0, 4154 raw stdout bytes, empty stderr | Exit 1, zero stdout bytes |
| `integer-literal` | Exit 0, 15864 raw stdout bytes, empty stderr | Exit 1, zero stdout bytes |

Raw SHA-256 (before sorting):

- `decimal`: `26d340945eb07a739f7abc0d94546ee14e7960cbe72f141424a864b93298a4a4`
- `integer-literal`: `3258c5666bb6d87cbdf4eb0a420d40202ab249371fa381f036a80a7a72a1418e`

The v0.16.1 outputs also match the reviewed `decimal.json` and
`integer-literal.json` **byte for byte** after `jq -S .` (SHA-256
`3845c15129bc22b6c73be40518f519b21d0a957c1550e8732c08bf35561fefc6` and
`4db9984a1b544c82df2c36b980e616902a4c9b8b4592b306ba94e416977ce7fa`,
respectively). The bundle is only a comparison oracle.

Both candidate exports start with these exact lines:

```text
#DecimalSpellingScanner.body.0: 8 errors in empty disjunction:
#DecimalSpellingScanner.body.0.else: field not allowed:
```

The `else` diagnostic points to `scanner-schema.cue:31:2`; the remaining
alternatives include ordinary opcode conflicts. For each tuple and candidate
language setting, `eval` and `vet -c=false` also exit 1 with zero stdout and
stderr **identical to that tuple's export**. The failure is in evaluation
(closedness during unification), not parsing, missing references, requiring a
concrete result, JSON emission, or a scanner returning a runtime rejection.
The old CLI passes both non-export commands as well.

The integer row is not just a duplicate of the decimal error: both tuples
load both definitions, so both also report
`#IntegerSpellingScanner.body.0.else: field not allowed:`. In scratch, deleting
only the unused `#DecimalSpellingScanner` declaration preserves the old integer
export bytes; the candidate now starts at `#IntegerSpellingScanner.body.0`
with eight disjunction errors and the `else` rejection. The same evaluation
failure occurs with a neutral `control: 1` root instead of the integer selector.

## Small source controls

Two lines suffice, without recursion, an opcode union, or a root embedding:

```cue
#Fragment: [{op: "if"}]
out: [{else: *[] | [...int]}] & [for step in #Fragment {step}]
```

The old CLI exports `{"out":[{"else":[],"op":"if"}]}`. The candidate
rejects `out.0.else: field not allowed:` in `export`, `eval` and `vet -c=false`
with zero stdout, at all four tested candidate settings. The table shows
single-shape controls at each CLI's default language. Success checks compare
exact pretty-printed JSON bytes and require empty stderr; each rejection is
exit 1 with no stdout.

| Variation | v0.16.1 | v0.18.0 |
| --- | --- | --- |
| Replace whole-step projection with direct `[#Fragment[0]]` | Same `else` rejection | Same `else` rejection |
| Use a literal `[{op: "if"}]`, a `let` list instead of `#Fragment`, or rebuild `{op: step.op}` in the comprehension | `else: []` | Exact same bytes |
| Change schema label to `else?: [...int]` with no source `else` | No `else` emitted | Exact same bytes |
| Supply `else: [1]` in the closed source statement | `else: [1]` | Exact same bytes |
| Keep source `else` absent, require plain `else: [1]` on the left | `else: [1]` | Same `else` rejection |
| Restore recursion via `#If: {op: "if", then: [...#If], else: *[] \| [...#If]}` and an empty source `then` | `then: []`, `else: []` | Same `else` rejection |

Referencing a [definition recursively closes its structs](https://github.com/cue-lang/cue/blob/81b90d2963ed1d60b99306e45507fe6d73f37bb5/doc/ref/spec.md#definitions-and-hidden-fields).
The direct index enforces that closure on both pins; the whole-step list
comprehension retains it where the old pin did not enforce it in this meet.
A regular field must be admitted by the contributing closed shapes, whether it
is defaulted or not. Neither recursion nor default selection is needed to
trigger the conflict. Rebuilding fields in the toy is evidence about shape,
not a generic projection to apply to statements (it could drop owned fields).

Adding `@experiment(explicitopen)` to the two-line case still succeeds on the
old binary and still fails on the candidate with v0.17.0 fallback. In the
same replay, a contrasting Pratt-style `#Body: {a: 1}` with root `#Body` and
`{b: 2}` succeeds on the candidate with v0.16.1/v0.17.0 fallback and rejects
`b` at v0.18.0. These are CLI observations, not a bisect to a specific upstream
internal change or evidence for a version workaround.

## Scratch repair at two statement owners

Keep `#ScanProgram`, its recursive statement union, both fragment definitions,
and their projections. In the scratch copy of `decimal-fragments.cue`, add
`#ScanIf &` before the literal at exactly two sites: the sole `#DecimalSign`
step and the inner zero-run check in `#UnsignedDecimal.then` (after the
`advance`). Apply the existing schema **before** those literals are closed
and projected. No `...`, new schema fields, replacement PROGRAM, or literal
`else` is introduced. The sign-only change moves the first candidate error
from `body.0` to `body.1`; the inner-only change leaves the `body.0` failure.
Both changes are needed for this repair. The unsigned outer `else` and its
nested rejection remain explicit as authored.

- With both sites typed, the real decimal and integer-literal PROGRAMs match
  their respective fresh unchanged v0.16.1 exports **byte for byte, unsorted**,
  on both pins and all tested candidate language settings. Nonconcrete vet
  succeeds on both pins at default language.
- Refine `body[0].else` (sign) and `body[1].then[1].else` (zero-run check)
  separately with `[{op: "advance"}]`. Each scratch output exactly matches
  the same raw refinement of the original on v0.16.1 (4239 and 4271 bytes,
  respectively); decoding confirms no other field changes. Thus both
  defaults remain live. As a counterexample, hardcoding `else: []` at both
  sites produces the same decoded decimal DATA but rejects the sign
  refinement with an incompatible list length on both pins.
- Both pins still reject an extra root field, a misspelled statement field,
  an unknown opcode in a refined `else`, an extra field on `advance` in the
  nested refined `else`, and an attempt to erase the explicit unsigned
  fallback with `[]`. Replacing that actual authored rejection with an
  unsupported opcode also fails; the schema default does not mask it.
  All are evaluation failures with zero stdout and phase-identical stderr
  per pin and input. The replay checks exact first lines per pin, not
  identical diagnostic formatting across pins.
- Deleting the sign predicate from the staged source instead leaves
  `body.0.condition: incomplete value …` on concrete export (exit 1, zero
  stdout), while `eval` and `vet -c=false` pass on both pins. No missing
  predicate is synthesized. That is a different phase from the blocker.

## Replay and remaining gates

From the workspace root on Linux, with the referenced Nix store paths
already realized:

```sh
/nix/store/1dhnkvvsw398m8haq18mjx6i95yid3dr-python3-minimal-3.13.17/bin/python3 \
  -I -B infra/tooling/decimal-closedness-probe.py
```

The [helper](../infra/tooling/decimal-closedness-probe.py) uses fixed CLIs,
clean homes, a disabled registry, timeouts and temporary CUE files for this
independent replay. It now runs the same stager as the new opt-in route for
both selectors. The stager checks order, membership and each original source
hash before writing, and replay negatives verify that changed tuples write no
staged file. Fresh unsorted exports are compared independently for the two
selectors, whether or not the bundle reaches either fixture. The live `else`,
schema rejection and missing-predicate controls continue to use staged source.

The bundle follow-up passes both comparisons and first fails at `string-literal`.
This changes neither production source nor the [scanner contract](../bootstrap/scanner.md#statement-contract).
Later fixtures, the final invalid-schema loop, and a complete bundle comparison
remain open. Decoder/compiler checks, generated Rust, scanner runtime/diagnostics,
full preflight, and the other [#401 upgrade gates](upstream-v0.18-review.md#staged-upgrade-gates-not-run)
were not exercised or cleared here.
