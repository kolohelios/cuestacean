# CUE v0.18.0: raw instruction lowering closedness

[#401](https://github.com/kolohelios/cuestacean/issues/401), at
`77e20c91ef24590d591020068ee6f392927464a6`. The
[#517 string-meet bundle](upstream-v0.18-candidate-build.md#opt-in-string-meet-follow-up)
gets through all eight prior byte comparisons and fails on the **first full
export** of `tests/valid/lowering-left-twice`. The first diagnostic, at
`#InstructionLowering.aliases.length`, is a closed embedding conflict. A
scratch edit confined to `aliases` clears that conflict, but the whole
candidate export still fails at `#InstructionLowering.cases.binaryRuntime`.
The cases side also rejects `cases.unaryRuntime.parts.0.cases` in the matching
`concat`/`select` shape. No whole-policy repair is proposed here.

## Unchanged route and phase

Read the rendered builder and offline log for
`/nix/store/6krfa30mn8avskzqw08jlgyiybxxwn4d-cuestacean-bootstrap-json.drv`.
For this fixture none of the Pratt, decimal or string staging branches applies.
The [ordered argument assembly](../infra/tooling/nix/bootstrap-export-inputs.nix)
selects the raw contexts before building the array; no slice, primary or
Pratt minimum provider contributes an operand. The [lowering contract](../bootstrap/lowering.md)
and [raw provider boundary](native-instruction-lowering-policy.md#actual-canonical-publication-and-conserved-go-verification)
keep canonical `lowering.json` native and materialized, while this override is
composed by Go CUE. The actual `cue export … --out json` operands are:

| # | Operand | Owner or origin |
| --- | --- | --- |
| 1 | `schema.cue` | Bootstrap source |
| 2 | `lowering-fragments.cue` | Bootstrap source |
| 3 | `instruction-unary-tables.json` | Native Unary DATA, passed directly |
| 4 | `instruction-module.cue` | Raw Module source |
| 5 | `instruction-module-text.cue` | `cue import` of native Module Text DATA |
| 6 | `instruction-module-first.cue` | Unresolved First source |
| 7 | `instruction-module-step.cue` | Unresolved Step source |
| 8 | `instruction-binary-tables.cue` | `cue import` of native Binary Tables DATA |
| 9 | `instruction-core-cases.cue` | Raw Core source, not the native Core artifact |
| 10 | `instruction-operand-cases.cue` | Raw Group source |
| 11 | `instruction-binary-runtime.cue` | Raw Runtime source |
| 12 | `instruction-right-operand.cue` | Raw R source |
| 13 | `instruction-right-field.cue` | Unresolved Right source |
| 14 | `tests/valid/lowering-left-twice.cue` | Original live selector |

The source operands are from `/nix/store/88cwgh5vsv8flyfwlps6bl3ks8b68l08-source`
and match this checkout byte for byte. Native Unary, Module Text and Binary
Tables use the exact realized #517 outputs named in the
[replay helper](../infra/tooling/instruction-closedness-probe.py). Both CLIs
run the same setup imports, Binary first and then Text, under the original
`#InstructionBinaryTables` and `#InstructionModuleText` labels. The resulting
files match across CLIs, without sorting or editing:

| Imported operand | SHA-256 of CUE bytes |
| --- | --- |
| Binary Tables | `b9f386f49a1c1ad1070adc9d6f0f2f9de6d6713106ebecdd826236e1177f1993` |
| Module Text | `830ae4e41277291889d516266bb86bd05f1692e442b7772ed0978ef7d83014cc` |

Both pins pass all ten exports in `policy_gates`: four Module selections
in Text/First/Step/Module order, the standalone schema/oracle Core gate, then
Right, R, Group, Binary Tables and Binary Runtime. The gate's Core oracle is
not the raw Core operand in the full export. The replay records the
`full-export-started` phase **after** the gates and captures the unsorted CUE
stdout and stderr separately. It uses the realized v0.16.1 and
[fixed v0.18.0](upstream-v0.18-candidate-cli.md) executables in separate
moduleless scratch directories and never retries a failed export with the
other CLI or another provider.

- **v0.16.1:** both passes exit 0 with empty stderr. The 22,254 raw bytes
  repeat exactly, SHA-256
  `19c04edf9f2c82a1502d4662dbeefa2f6ead52e01f24e2919c0354c4af140668`.
  The two `jq -S .` results match the reviewed bundle's own left-twice
  fixture: 15,552 bytes, SHA-256
  `81b29cbbff20c10458dc560281e70709185204a63c5e226b9dd9386acfa241b1`.
  The reviewed JSON is a byte oracle only.
- **v0.18.0:** exit 1 at full CUE evaluation, **zero stdout bytes**, before
  any repeat or publication. The first diagnostic cites
  `lowering-fragments.cue:60:27` and `schema.cue:111:12`. Field-not-allowed,
  empty-disjunction and conflicting-value headings match the order and text
  in the #517 log (excluding indentation, source-location and sandbox lines;
  SHA-256 `3beaa56104bc5f672151a71a9d2f99d7f050954ef5c5ad93c99cc214506eddc2`).
  Neither a missing reference, a gate failure, nor JSON sorting accounts for
  the result. #517 did not register a bundle output or reach the invalid loop.

## Why these failures are separate

**Aliases.** In `#InstructionLowering.aliases`, ten unary labels sit beside
an embedding of `#InstructionBinaryTables.aliases`, a closed record with
exactly eleven binary labels. `#LoweringPolicy.aliases` accepts nonempty
string keys and values; `length` is not rejected by that scalar pattern.
Selecting `-e aliases` over the unchanged full tuple still reports
`aliases.length: field not allowed:` on the candidate. In a reduced CUE
fixture, a closed one-field provider (`index`) embedded beside `length: _`
under the optional patterned alias map reproduces the same failure. Removing
the map schema altogether still fails. Projecting the one provider entry as
a field rather than embedding the closed record succeeds. No lists, defaults,
recursive cases, native JSON or sum override are required for this reduction.

**Cases.** The log already contains a separate family of diagnostics under
`#InstructionLowering.cases` and `cases`. The first after the alias-only edit
is `#InstructionLowering.cases.binaryRuntime: field not allowed:`. The cases
bridge embeds `#InstructionOperandCases.cases` beside its own siblings; the
standalone `#InstructionBinaryRuntime` gate passing does not validate that
composition. `-e 'cases.unaryRuntime.parts[0]'` on the alias-edited tuple still
reports the `unaryRuntime` empty disjunction, including
`cases.unaryRuntime.parts.0.cases: field not allowed:` at line 19 of the native
Unary JSON. The `op` conflicts comparing `concat` against `bind`, `call`, etc.
are rejected alternatives; they do not explain the nested rejection in the
matching shape. The **same native JSON** select element directly met with
`#LoweringExpression` exports the same 1,141 bytes on both pins. An alias-free
control with the original schema, original Unary DATA, and just
`#LoweringPolicy & {cases: {#Group.cases, unaryRuntime: _}}` (where the only
Group case is a literal `sum` text expression) reproduces the nested error.
Replacing that control's embedding with `sum: #Group.cases.sum` clears it.
This isolates the role of the sibling embedding; it is neither a second
scratch edit to the real bridge nor evidence that all cases would pass it.

**Language vs shape.** On moduleless inputs, v0.16.1 accepts the reduced
alias and case forms; the default candidate rejects the embedding forms.
With the candidate held fixed, fresh scratch modules declaring language
v0.16.1 or v0.17.0 accept those same forms; v0.18.0 rejects them. A plain
closed `#Body` embedding beside new field `b` shows the same boundary. The
entry projection and the explicit-case control pass across the matrix.
Thus these reductions require both the strict-embedding language gate and
the relevant shape; neither a general inability to export maps or `select`
nor the earlier scanner projection result is an explanation. No language
flag or module declaration is used on any real tuple. The small modules
diagnose the gate, not a version workaround or a bisect of the evaluator.

## Closed, alias-only scratch probe

In a scratch copy of `lowering-fragments.cue`, change only the `aliases`
record in `#InstructionLowering`: replace the bare embedding with
`for key, value in #InstructionBinaryTables.aliases {"\(key)": value}` and
wrap the whole record (including the original unary slots) in `close({...})`.
The provider still supplies every binary value; Unary still supplies the
unary values. The `close` is deliberate: a bare projection on the candidate
would admit a same-typed `unknown` alias in an explicit source selector
meet. The closed edit rejects that source meet at `aliases.unknown` on both
pins with empty stdout. This negative is a CUE source operand, not a meet
appended to the `-e` expression. The scratch edit is only a scoped proof;
it does not claim parity for arbitrary extra-alias contexts.

Only operand **2** changes. With the original selector in place, both pins
pass the provider gates again. The candidate's selective `-e aliases`
returns all 21 alias pairs; its `jq -S .` bytes match the unchanged old-pin
selection (676 bytes, SHA-256
`6e0da48135166cfd843349281731e9e95501004a363ade22d21c784543ffec27`).
The raw alias outputs are 718 bytes each but differ in field order. Likewise
the old-pin scratch **whole** export matches the unchanged normalized bundle
fixture, not the unchanged raw bytes. The candidate scratch **whole** export
still exits 1 with zero stdout, no alias field errors, and the cases errors
above. There are **no candidate full-policy bytes** to compare.

The old-pin full raw tuple with `lowering.cue` instead of the override changes
only `cases.sum.args[1].value.value.field` from `"left"` back to `"right"`.
Separately, both CLIs export the unresolved Right → R → Group owners with
and without that same meet on `#InstructionOperandCases`. Their raw bytes
agree across pins (6,821 preferred / 6,820 refined), with only the sum RHS
selection changed. Meeting the realized canonical native policy's selected
sum RHS with `"left"` conflicts on both pins with no stdout; that DATA is
used only in the counterexample. The original `lowering-operation`,
`lowering-path`, `lowering-identifier-styles` and
`lowering-identifier-style-type` schema fixtures still reject under the
bundle's schema argument order, with exit 1, empty stdout and their respective
opcode, path, flag and type diagnostics. These are focused source/gate
controls, not a rerun of the bundle's final invalid loop or a claim that the
candidate executes the override.

## Replay

With the listed store operands and tools already realized, from the workspace root:

```sh
nix log --offline /nix/store/6krfa30mn8avskzqw08jlgyiybxxwn4d-cuestacean-bootstrap-json.drv
/nix/store/1dhnkvvsw398m8haq18mjx6i95yid3dr-python3-minimal-3.13.17/bin/python3 \
  -I -B infra/tooling/instruction-closedness-probe.py
```

The helper prints its scratch receipt directory and keeps exact argv,
operand hashes, phase markers, exit status, stdout and stderr there. The
selective alias export does not replace the unchanged 14-operand proof.
No build or upstream script ran, and production, flake, trace and conformance
are unchanged. This baseline stops at the cases issue. A separate
[closed cases replay](upstream-v0.18-instruction-cases.md) tests the real bridge
with both adjustments without changing the baseline or bundle route.
