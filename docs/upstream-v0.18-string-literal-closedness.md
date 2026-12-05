# String scanner closedness on Go CUE v0.18.0

[#515](https://github.com/kolohelios/cuestacean/pull/515) / [#401](https://github.com/kolohelios/cuestacean/issues/401), base
`c25dfd9d2e59ff1e46c0f0671cc9270492ea1e3c`. **Two projected wide-Unicode `if`
statements do not admit the regular `else` field from `#ScanIf`.** The
seven opcode conflicts in the bundle log are the nonmatching outer branches,
not evidence that the scanner's opening `if` has the wrong opcode. A two-site
scratch meet restores exact export bytes for the production PROGRAM and all
four string override fixtures without freezing either `else`.

## Exact route and unchanged replay

The [#513 decimal-meet route](upstream-v0.18-candidate-build.md#opt-in-decimal-meet-follow-up)
(`cue-v018-candidate-exports-decimal-meet`) stops here. Its archived Nix log,
read with `nix log --offline /nix/store/nb1c3rnya5227w1habh0nifl5zn3b9n7-cuestacean-bootstrap-json.drv`,
records the reviewed Pratt, decimal and integer-literal byte comparisons,
then `exporting identifier`, then `exporting string-literal`. The latter is the
first export of that fixture, before the second export, `cmp`, or publication.

[Fixture selection](../infra/tooling/nix/bootstrap-export-fixture-selection.nix)
and [input assembly](../infra/tooling/nix/bootstrap-export-inputs.nix) produce
this exact ordered tuple under `/nix/store/88cwgh5vsv8flyfwlps6bl3ks8b68l08-source`:

1. [`scanner-schema.cue`](../bootstrap/scanner-schema.cue)
2. [`string-literal-fragments.cue`](../bootstrap/string-literal-fragments.cue)
3. [`string-literal.cue`](../bootstrap/string-literal.cue), or the exact
   `tests/valid/string-{no-unicode,no-wide,nested,unrolled}.cue` selector

No native copy, other provider, Pratt/decimal meet or instruction gate applies
to these five tuples. [`export_policy`](../infra/tooling/nix/bootstrap-export-setup.nix)
invokes Go `cue export` with those operands and `--out json`; the
[bundle loop](../infra/tooling/nix/bootstrap-exports.nix) runs it twice through
`jq -S .` and compares the results before copying. The independent replay
checks the seven checkout files against that store source, then invokes the
two fixed CUE executables in a moduleless scratch directory, with empty homes
and registry disabled. No selector expression (`-e`), imported DATA or prepared
JSON participates. The fixed v0.16.1 CLI prints `cue version (devel)` and
language v0.16.1; the [fixed candidate](upstream-v0.18-candidate-cli.md) reports
v0.18.0 for both. Both use Go 1.26.10 on Linux x86-64.

The pinned CLI exits 0 with empty stderr for all five, and its sorted output
matches each corresponding file in the reviewed `h42ijq275fl447i8h7aml2fpz3rhcnw6-cuestacean-bootstrap-json`
bundle (NAR `sha256-cxWmj/eAQieiTvGkfVpL2CFYrnzvYlcqgUiCKAzjnRE=`).
The candidate exits 1 with zero stdout for all five, beginning with:

```text
#StringLiteralScanner.body.0: 7 errors in empty disjunction:
#StringLiteralScanner.body.0.op: conflicting values "advance" and "if":
```

The other reported clashes are `advanceChar`, `break`, `reject`, `repeat`,
`setFlag` and `while`. The canonical selector also gets a second group at
`body.0`; the four suite overrides report only the definition-level group.
For each original tuple, `eval` and `vet -c=false` fail with identical stderr
and no stdout, so the blocker is CUE evaluation, not missing definitions,
concreteness, JSON sorting or scanner execution. Selecting no wide Unicode
in the override does not bypass the failure of the loaded template definition.

## Isolating the missing branch diagnostic

The [scanner statement contract](../bootstrap/scanner.md#statement-contract)
has eight closed alternatives; `#ScanIf` has **regular** field
`else: *[] | [...#ScanStatement]`, not `else?`. In the
[string template](../bootstrap/strings.md#cue-control-and-native-boundary),
the preferred `_wide` arm projects `#WideUnicodeEscape` steps into a nested
branch of the outer quote test. Two `if` literals inside that definition omit
`else`. Referencing a definition closes its structs recursively. On the
candidate the whole-step projection retains that closure in the meet: the
schema cannot supply a regular `else` absent from the closed source statement.
It is the nested failure of the matching outer `if` arm that leaves the union
empty. The candidate's outer report surfaces just the seven incompatible
opcode alternatives, not an eighth opcode conflict or a direct `.else` error.

A minimal nested control uses the same scanner schema but none of the string
or decimal sources:

```cue
#F: [{op: "if", condition: {op: "hasByte"}, then: []}]
out: [...#ScanStatement] & [{
    op: "if", condition: {op: "hasByte"}
    then: [for step in #F {step}]
}]
```

- The old pin exports two `if` statements with empty `else` lists. The candidate
  reports seven errors at `out.0`. Change **only** the outer element type to
  `#ScanIf`: the candidate now reports eight at `out.0.then.0`, including
  `out.0.then.0.else: field not allowed:`. Drop the outer wrapper and meet
  `[...#ScanIf]` with the projection directly: the candidate reports just
  `out.0.else: field not allowed:`.
- Use a bare leaf literal in `then`, or meet `#ScanIf` with the leaf at its
  owner in `#F` before projecting it: both pins accept the same decoded shape.
  Direct indexing with `[#F[0]]` rather than projecting fails on **both** pins
  in the flat control. `[{else: [1]}] & [for step in #F {step}]` with
  `#F: [{op: "if"}]` still separates the pins without defaults, recursion,
  opcodes in the receiving shape, or an outer embedding.
- The default candidate and explicit language v0.16.1, v0.17.0 and v0.18.0
  show the same blocker in the real tuples and these failing projection shapes.
  As a contrast, `#Body: {a: 1}` embedded alongside `{b: 2}` passes on the
  candidate at v0.16.1/v0.17.0 and rejects `b` at v0.18.0, as in the
  [Pratt language gate](upstream-v0.18-pratt-closedness.md). No language setting
  is part of the scratch repair. The projection result resembles the
  [decimal finding](upstream-v0.18-decimal-closedness.md), but was isolated
  independently; it is not an upstream commit bisect.

An additional definition appended to the **full** original canonical tuple
exposes both real statement sites without removing any branch or selector:

```cue
#WideProbe: [#ScanAdvance, #ScanIf, #ScanRepeat, #ScanIf] &
    [for step in #WideUnicodeEscape {step}]
```

The candidate reports `#WideProbe.1.then.0.else: field not allowed:` and
`#WideProbe.3.else: field not allowed:` alongside the original failure. The
probe has no public output, and both pins with the scratch meets export the
same canonical bytes with or without it. It is diagnostic only, never an
operand in the repair replay.

## Bounded two-site scratch repair

In a copy of `string-literal-fragments.cue`, prefix the literal at each of these
original sites with `#ScanIf &`:

- Line 82, `#WideUnicodeEscape[1].then[0]`, the `#WideSurrogate` check inside
  the range-prefix arm.
- Line 85, `#WideUnicodeEscape[3]`, the `flagIs: true` test that rejects an
  invalid scalar after the eight-digit repeat.

The two meets admit `else` from the existing schema **before** the literals
are closed and projected. Either meet alone still fails at the same outer
union, as does typing only the opening quote test. Both meets keep the authored
wide range `else`, repeat, predicates and rejection, the narrow Unicode
alternatives, the shared scanner body, `#ScanProgram` and its recursive schema.
There is no opening, literal `else` added, frozen PROGRAM, language forcing,
source slicing or substitute provider. See the [wide](../bootstrap/wide-unicode.md)
and [narrow Unicode](../bootstrap/unicode-escapes.md) contracts for the authored
checks being preserved.

Each scratch tuple exports twice on each pin at default settings; the candidate
also passes the explicit language controls. The unsorted bytes equal the fresh
**unchanged** v0.16.1 export, and `jq -S .` bytes equal that fixture's own bundle
file. The overrides select the original reject-both, narrow-only, nested
narrow, and composed unrolled narrow arms, respectively; none uses the
canonical PROGRAM as an operand. Byte counts (raw / normalized) and SHA-256:

| Selector | Bytes | Raw SHA-256 | Normalized SHA-256 |
| --- | ---: | --- | --- |
| `string-literal` | 47222 / 26012 | `e24ee01c5768bca1eb11e0564dc402956306816bd839593aa92b901544fba4bd` | `854f97abd16e20ce2178163595aa3d84707ec37fefc9881851da7c8d0a73b4b2` |
| `string-no-unicode` | 9123 / 5283 | `034115cddcae6714da3f982865c22a82eef1bfb3c7959e8aea36b36e7ffefd4d` | `2c91e491ade4d0e1bc4608e590d9a6b839b24e240b7ff690c915c37ebd7951e9` |
| `string-no-wide` | 28484 / 15834 | `8cacd6b362d58361daf5d33c7efc55f398cb196a694d9a50ffa548486e125ab6` | `9e0977776a7ab51ee0ecc03f1955ca702767cdfb88b6fb4476c4ec096d5689b6` |
| `string-nested` | 49937 / 27379 | `a23894f358811804dc362b1ddbad45f703e2b7d1ed37e29b120b2510cdbf8b3f` | `5b6bb7b6155d0501288f2dab25bf354c1d4cf2b10f3b07c25bc0e6f622ef6272` |
| `string-unrolled` | 46512 / 25566 | `fec6982c49334ed1bf74744b72424421be1583d3803fbb487be4fb1e5e640408` | `d64d4346bc695b08579a8a5b5959b4f70ee0a75224f2c0a8afa555b974ef68a0` |

**Live and closed:** In separate selector meets on the real PROGRAM, refine
one defaulted `else` at a time to `[{op: "advance"}]`. Both scratch exports
match the unchanged old pin with the same overlay, unsorted (47563 and 47531
bytes); decoded comparison confirms that only that list changed. Hardcoding
`else: []` at either site in the scratch copy preserves the unrefined bytes
but loses the corresponding refinement. That is a counterexample, not a fix.
Both the unchanged old and repaired candidate inputs reject an extra root
field in an explicit meet, an extra field on `advance` and an unknown opcode
in the repaired branch positions, a non-boolean value in the authored wide
range `else`, repeat count 65, and an empty rejection reason on the selected
nested narrow path. These controls fail in evaluation with no stdout. The
candidate reports the extra child field and opcode conflicts at the targeted
`#WideUnicodeEscape` paths. They exercise the original recursive schema and
actual source owners, not validation of regenerated JSON.

## Replay and scope

From the workspace root, with the referenced Linux store paths already realized:

```sh
/nix/store/1dhnkvvsw398m8haq18mjx6i95yid3dr-python3-minimal-3.13.17/bin/python3 \
  -I -B infra/tooling/string-literal-closedness-probe.py
```

The [replay helper](../infra/tooling/string-literal-closedness-probe.py)
uses the same guarded stager as the [opt-in string-meet bundle route](upstream-v0.18-candidate-build.md#opt-in-string-meet-follow-up).
It compares fresh raw bytes before normalization and uses the reviewed bundle
only as a normalized byte oracle. It runs no build. The earlier decimal-meet
route still stops at the unchanged string tuple; only the new route stages the
two string meets. This proof does not establish complete bundle parity,
generated Rust parity, scanner runtime behavior or the other
[#401 gates](upstream-v0.18-review.md#staged-upgrade-gates-not-run). No production
CUE source changed.
