# Opt-in proof of the raw Pratt schema meet

[#505](https://github.com/kolohelios/cuestacean/pull/505) / [#401](https://github.com/kolohelios/cuestacean/issues/401), base
`a895b5b1456e13ce8d18d17b85c8fd0ec7c1ae32`. **The explicit closed meet
works for both real Pratt policy selections in scratch.** The unchanged
candidate route still rejects both. A [separate opt-in bundle follow-up](upstream-v0.18-candidate-build.md#opt-in-pratt-meet-follow-up)
uses the same source stager for no-increment only. This is not a production migration.

## What was staged

The [opt-in helper](../infra/tooling/pratt-raw-probe.py) byte-compares the
reviewed moduleless source snapshot to the live checkout before staging. It
uses the real `schema.cue`, [body](../bootstrap/pratt-lowering-body.cue),
[add](../bootstrap/pratt-add-policy.cue), [tables](../bootstrap/pratt-lowering-tables.cue),
[canonical selector](../bootstrap/pratt-lowering.cue) and
[no-increment context](../bootstrap/tests/valid/pratt-lowering-no-increment.cue).
The source projection is deliberately bounded to those spellings and shapes:

- Keep `#PrattLoweringBody` private and unchanged, including the `L`/`R`
  let scope. Replace its bare root embedding with a literal projection of
  `formatVersion` and its 37 owned case values, selected individually. Do not
  copy the enclosing partial `cases` struct or open any nested definitions.
- Rebind the original add and table root literals as `RawAdd` and `RawTables`,
  without extracting their selected DATA. The marked concat/lower disjunction,
  table-local lets and all three table comprehensions stay as source.
- Use one root meet, `#ProbeBridge & RawBody & RawAdd & RawTables`, followed in
  the override by the original `& {cases: add: {op: "lower"}}`. The
  [probe bridge](../infra/tooling/pratt-raw-probe/slots.cue) meets the unchanged
  `#LoweringPolicy` with separate finite namespaces of 40 case names and seven
  alias names, checked against the original bridge. The slots are `_`, not
  provider defaults. `formatVersion: 1` is also supplied by the generic schema
  and is not counted as a provider slot. The probe does not replace the generic
  types, including the keyed maps inside `select` expressions.

There is no spread, language-version flag, late refinement of selected DATA,
retry, or fallback. Policy JSON is output-only for CUE. Fresh exports feed the
separate compiler replay, never another provider. Only fixed hashes of the
reviewed published outputs are retained; no bundle/native/cached JSON is read
by the helper. The production canonical native DATA route and raw override
route remain unchanged; see the [ownership contract](native-pratt-lowering-policy.md).

## Byte and diagnostic evidence

Linux x86-64; reviewed CUE language v0.16.1 and the fixed v0.18.0 candidate
from the [closedness receipt](upstream-v0.18-pratt-closedness.md#pinned-receipt).
The untouched six-file review export independently supplies each reference;
the staged reviewed and candidate invocations each repeat and must match that
selection's *raw bytes*, including order. The reviewed export is also checked
against a separate `jq -S .` digest taken from the reviewed published native
canonical DATA or published raw override, respectively (the pinned bundle
receipt records `h42ijq275fl447i8h7aml2fpz3rhcnw6-cuestacean-bootstrap-json`).
Sorted bytes are not used to hide raw-output differences.

| Selection | Raw JSON bytes / SHA-256 (both pins, each replay) | Published `jq -S` SHA-256 |
| --- | --- | --- |
| Canonical | 15651 / `560b39a02306496e5713efeb15a19e1df7d55f9d75776408a1daf75d165fad92` | `39f72b603872cd912340738540edddaea7af240077fef8f0433a45907d22adf4` |
| No-increment | 15093 / `9a5340ea9a8a6fc2604a71d10f82aa60b54bbf344ae48450d8da8f45886ad3ae` | `38ce0aa58e2293a956e00d5a5c666900aea820cfff41dc3635ef132941aa3c55` |

The staged source SHA-256 is
`5b57368b5fd80635d50fdc6cec1bdf11aa9de93555f1afb0ff8bbe63626f9876` for canonical and
`88e45eef803532a6d77fde2bbd92293f816e18cb363473fa398b8ea8f4695ca3` for no-increment.
Both exports have version 1, 40 cases and seven aliases;
`aliases.parseIndex` remains `parseMinimum`. Canonical selects concat;
no-increment selects exactly `{op: "lower", field: "left"}`. The untouched
candidate invocations exit 1 with zero stdout and report both `aliases: field
not allowed:` and `cases.add.field: field not allowed:`.

The following controls are required, not observations the helper can skip:

- **Live precedence and owner values.** Force nondefault lower; move only the
  preference mark to lower; force concat with the marks swapped. The complete
  bytes must match the appropriate original selection in all three tests.
  Mutate a body emitter, the concat emitter, and a table method in independent
  controls. Each full result must differ from canonical and exactly match a
  fresh reviewed export using the unprojected owner layout with that mutation.
- **Missing providers.** Remove each of the 47 contributions individually,
  leaving its schema slot intact, then omit each whole owner separately. All
  exports exit 1 with no bytes and the intended slot's `incomplete value`;
  whole-document `cue eval` must exit 0 with empty stderr. An alias omission
  filters only the alias comprehension output, not the shared minimum dispatch
  table. Removing `selectorAction` also removes its now-unused private table
  let, so an unused-declaration error cannot stand in for a missing slot.
- **Closure at the meet.** Unknown root fields, new case and alias labels
  (with otherwise admissible values), and extra body/add/table expression
  fields fail with exit 1 and empty stdout under both selectors on both pins.
  Two deeper pairs verify that the same paths still accept supported refinements:
  an unknown case key under `cases.return.cases` and an unknown field on the
  `parseGroup` text expression inside `cases.parseMinimum.parts[1]` reject.
  For those pairs the old pin reports `cases.return: 9 errors in empty
  disjunction:` and `cases.parseMinimum: 9 errors in empty disjunction:`;
  the candidate reports `cases.return.cases: field not allowed:` and
  `cases.parseMinimum.parts.1.cases: field not allowed:`. The supported
  counterparts must preserve the full policy value (the explicit table-key
  refinement can reorder fields in that control only).
- **Independent compiler gate.** A changed body opcode, wrong text value type,
  or extra text field is rejected by both CUE schema and native typed CLI.
  For typed negatives the CLI sees the malformed wire value rather than the
  CUE failure. A schema-accepted `get` of `missingNativeBinding` still fails
  typed validation with `lowering: unknown binding`. Typed failures must exit
  2 with zero Rust stdout, not fail opening a file or decoding the PROGRAM.

Each CLI independently exports the unchanged real Pratt PROGRAM from raw
sources including both minima owners (6523 bytes,
`54bce8cdbc940a0f0e71a001420525898e8307b1d91654d7fda08739e1b8311b`). The existing
standalone native `bootstrap-pratt-codegen` consumes that PROGRAM and each
fresh policy. Formatted output matches the complete committed
[canonical](../bootstrap/generated/pratt.rs) and
[alternate](../bootstrap/generated/pratt-no-increment.rs) driver for each pin:
`1d851dfe2a0c3eaef6efd2a38bd0a800e9df5aab9bd4267749959f51f55fe9b4` and
`5d1a35df36be7f923cc6d0803f7a018837c60482b44765ee9df4a1936d506253` respectively.
This is emitted-source evidence for these two drivers, not execution of their
runtime controls or regeneration of all driver families.

## Replay

From the repository root on Linux x86-64, with the already-realized pinned
store paths named in the helper. No Nix build, devshell, or preflight is needed.

```sh
/nix/store/zic9zaiv4ni9s7a94fs3sgq44yc8lb32-python3-3.13.17/bin/python3 \
  infra/tooling/pratt-raw-probe.py
```

The helper owns one temporary directory and tool homes, disables registry
access, clears inherited tool environments, and fails if a prerequisite is
missing or unexpected. Each invocation has an eight-second cap within a
120-second replay budget. Staged source, export, and compiler files are bounded
at 64 KiB; whole-document `eval` output has a separate 8 MiB scratch cap because
it prints recursive incomplete schemas. This does not change evaluator or
provider bounds. Two fresh scratch invocations produced identical receipt
stdout, SHA-256 `a0873e1e84916fc379a6d9f50d61f94dbb749b86af2f0c00e124764742ef8078`.
The replay uses no build or sandbox invocation and does not exercise later
candidate bundle, runtime, conformance, or trace gates. For CUE-only work,
`--cue-only` runs the same source, selection, precedence, completeness and
schema controls but explicitly does not run the compiler, formatter or typed
controls. The no-argument replay still requires all gates.
