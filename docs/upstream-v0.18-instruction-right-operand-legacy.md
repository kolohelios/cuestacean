# #401: Right Operand's historical comparator on CUE v0.18.0

**Host result:** a closed projection of the reconstructed old bridge clears
[the legacy export refusal](upstream-v0.18-instruction-operand-verifier-survey.md)
without replacing the historical owners. It preserves the complete policy bytes
compared by the Right Operand verifier for all three selectors in both operand
orders. The full rendered verifier also completes on the host. This qualifies
the bounded comparison, not the projection as a general replacement for the old
CUE composition: the first admission difference is an extra case that the
reviewed old bridge accepts and the closed projection rejects.

## What ran

Verified the physical workspace `/home/jone/code/cuestacean-rightlegacyv018`,
`PI_MODEL=gpt-6.2-sol` (`openai-codex`, high reasoning), both user and project
`AGENTS.md`, and the [bootstrap checkpoint](bootstrap-status.md) (#354 at
`d78d962301fd2a161d3c505e2f0267bbd4af2291`, an ancestor, not this work's
validation). The clean working copy started directly above
`6414f1ddc981139ad1b0bfe0a75f98ad241d5ec3` on `main`, x86-64 Linux.
Offline evaluation at that base returned the same Right Operand verification
`.drv` and byte-identical recipe as the earlier survey, `rqx2xqay0r78…`.

Replayed the historical inverse from that recipe: restore inline Module, then
Binary Runtime, then Group and `L`; restore the inline `R` wrapper and its
unresolved `*"right" | "left"` preference. The fresh intermediate files and
`old-bridge.cue` match the survey's reviewed, candidate and staged copies byte
for byte. Only in the **full legacy export**:

1. Replace the single embedded `#InstructionBinaryTables.aliases` with
   `for key, value in #InstructionBinaryTables.aliases {"\(key)": value}`.
2. Wrap the existing `aliases` and `cases` records in `close({...})`. Do not
   change the named slots, inline expressions, `#LoweringPolicy` meet or schema.
   The old bridge already defines the affected cases in place; there is no
   Group embedding to project and no new sum call/list to construct.

The same pinned CLIs regenerated Binary Tables and its placement live before
any comparison. The placed file matched across pins. The **legacy** full forward
tuple is `schema, old bridge, Core, placed Binary Tables, Unary, Text, First,
Step, selector`; reverse inverts all nine operands. The **accepted** route
keeps raw Right, R, Group and Runtime between Core and placed Binary Tables,
and the separate Module file first in both recipe orders. Its candidate full
exports use the already-reviewed *current* projection, not the historical one.
Core, Binary and Module gates run in legacy mode; accepted mode also runs the
four dependent provider gates. The Binary gate keeps the unstaged bridge for
its own lane. No gate output feeds composition. No expected JSON, current
bridge or selected policy/provider output replaced any historical source owner.

## Exact policy comparison

For each selector and order, four independent full exports agree byte for
byte after the recipe's pinned `jq -S .`: reviewed v0.16.1 accepted and legacy
with their original bridges, and fixed v0.18.0 accepted and legacy with their
respective projections. Accepted and legacy also match in **raw** export bytes
within each pin and across both orders. Across pins raw member order differs:
for natural, the first differing byte is 53 (one-based), in the first key of
`aliases`: `index` on reviewed versus `lowerExclusiveBound` on candidate.

| Selector | Sorted bytes | SHA-256, both orders and all four routes |
| --- | ---: | --- |
| `lowering.cue` | 15,553 | `d6f9f6cc2dc8d8108082c0c0c82f1351ae54059021e50c11f5000584c1d79f21` |
| `lowering-left-twice.cue` | 15,552 | `81b29cbbff20c10458dc560281e70709185204a63c5e226b9dd9386acfa241b1` |
| `lowering-reverse.cue` | 15,556 | `197c4d35e06203dbbb314fab378da1eb3929750f9c434a2468f7dafab461007b` |

Left-twice changes only the `cases.sum.args[1].value.value.field` use of R
from `"right"` to `"left"`; the other eight uses remain `"right"`. The reverse
selector changes only the two live Module cursors to `lastRule` / `previousRule`.
It is not the reverse operand order. With the **unprojected** old bridge on
v0.18.0 the original refusal remains for all six selector/order pairs: gates
pass, then full export exits 1 with empty stdout, first line
`#InstructionLowering.aliases.length: field not allowed:`, locating
`old-bridge.cue:35:27` and `schema.cue:111:12`.

## Targeted controls and limits

Full-export controls below use both recipe orders. Refusals exit 1 with empty
stdout. The CUE diagnostics in the table are witnesses, not necessarily the
first heading of a disjunction.

| Control | Result |
| --- | --- |
| Extra alias `unknown: "unaryRuntime"` | `aliases.unknown: field not allowed:` on both reviewed original and candidate closed legacy. |
| Extra case `unknown: {op: "text", value: "unused"}` | **First admission divergence:** reviewed original exits 0 and emits `cases.unknown`; the candidate closed legacy exits 1 at `cases.unknown: field not allowed:`. The same closure on v0.16.1 also refuses it. |
| Extra `unknown: true` in sum call | Both refuse at `cases.sum.unknown: field not allowed:`. |
| Omit live Core / omit Unary from the full tuple | Gates pass; full export refuses at incomplete `cases.null` / incomplete `aliases.length` and `cases.unaryRuntime`. The standalone Core gate still runs on its original inputs. |
| Omit Module Text from the legacy gate tuple | Both stop before full export at `#InstructionModuleText.footer: incomplete value string:`. |
| Integer `42` at `cases.int.value.value` | Both report the string/int mismatch at that field; candidate first reports `cases.int.op: field not allowed:`. |
| Extra in the nested sum R leaf | Reviewed first reports `cases.sum: 9 errors in empty disjunction:`; candidate first reports `cases.sum.args: field not allowed:`. This is not diagnostic parity. |
| Integer `42` at the sum RHS selector | Reviewed first reports `cases.sum: 3 errors in empty disjunction:` with mismatches at `cases.sum.args.1.value.value.field`. Candidate first reports `cases.sum: 2 errors in empty disjunction:` and masks the leaf with `cases.sum.args: field not allowed:` and a struct/string mismatch at `cases.sum.args.1.value`. |
| Set the actual R field owner to a 129-byte string | Go still exports all nine uses and identical sorted policy bytes on all four routes; the existing standalone lowering driver exits 2 with empty stdout and `lowering: selector must contain 1..=128 bytes`. The source mutation changes only inline R in legacy or raw Right in accepted; neither lane imports a selected R for this probe. |

Both closures are necessary **if both extra-slot guards are wanted**, not for
matching the positive bytes alone. On the candidate, alias projection with
neither closure admits both extras; closing only cases admits the extra alias;
closing only aliases admits the extra case, as the reviewed original does.
Alias-only also matches the complete positive bytes for all three selectors in
both orders. Thus rejecting the extra case is a deliberate scope restriction,
not a recovered historical refusal. Do not claim exact negative-diagnostic
parity or use this stage for arbitrary legacy selectors.

## Replay and receipts

The supplied survey lives under `/tmp/cuestacean-v018-full-right.gP9rNlUE/survey`.
The new private host receipts are under `/tmp/cuestacean-right-legacy.Kk3zJQM8`:
`base.drv`, `rendered.sh`, the targeted `probe.py`, and `checked/` with the
original source digests, staged sources and per-call `.argv`, `.rc`, `.out`,
`.err` and `.sorted.json` files. For example, compare the two `checked/candidate/`
`natural-reverse-legacy-{original,projected}` receipts to see the refusal and
recovery without a changed tuple. `checked/reviewed/extra-case-forward.out`
and `checked/candidate/extra-case-forward.err` show the admission difference.
A new scratch run can reproduce the targeted receipts with:

```sh
r=/tmp/cuestacean-right-legacy.Kk3zJQM8
python=/nix/store/kp6p38x6zb21n7gdlnp9nsm2aagq7sg2-python3-3.13.17/bin/python3
unshare -Urn env -i PATH=/nonexistent "$python" -I -B -u "$r/probe.py" repeat
```

For the full host replay, `replay-host.sh` uses the survey's `right-staged.sh`:
check that the recipe freshly reconstructs the same `old-bridge.cue`, then
substitute the verified projection in its place in only the two legacy full
export branches. Keep the existing gates, comparison commands and all later
controls. Use the [realized-input host procedure](upstream-v0.18-instruction-verifier-survey.md#reproduction-with-realized-inputs)
with pinned Bash/stdenv, a private environment and no network. `full-host/trace`
records all three successful `cmp current.json original.json` calls and the
later typed assertion. The recipe exited 0 with empty stderr; 101 of the 114
reviewed output files are byte-identical (including all Rust), two more JSON
exports match after sorting, and 11 CUE diagnostic receipts differ. The staged
current bridge is the one additional evidence file. No Nix build, upstream
script, pin change, sandbox qualification or publication was performed in that survey.

## Opt-in sandbox verifier

`packages.x86_64-linux.cue-v018-candidate-instruction-right-operand` locks
both the fresh historical reconstruction and its projection. The original
provider gates still see the original bridge. Only full exports use the
checked projections, with separate staging for the current and historical
routes. The natural, left-twice, and reverse selectors give the same complete
policy in both orders, including against the three reviewed policy digests.
The original verifier is unchanged.

The gate also exercises the admission difference in both orders: reviewed
Go with the original historical bridge accepts `cases.unknown`, while the
candidate's closed bridge rejects that exact field at full export, with
exit 1 and empty stdout. An unqualified selector in ordinary legacy mode
fails setup (125), not evaluation. Neither staging file is retained in the
output. Of the 114 reviewed files, 112 match byte-for-byte, including all
Rust and native closure receipts. The other two differ only in JSON member
order; 15 additional files record the bounded comparisons and controls.
This is not an admission-equivalent replacement for the historical bridge.

| Receipt | SHA-256 |
| --- | --- |
| `rendered.sh` (required) | `d7d7895110a462b4b6430b751a30f6ed5b71907fc1b5f04da1ae0ced5b0f0bf4` |
| `checked/old-bridge.cue` | `614eeb08cb376d374b0c70054cf6cb35d779713303e23dd5d4a2c6715afd0afd` |
| `checked/old-closed.cue` | `9bfdeb395b3e5f09c956c544422567220180fa4d16b7710baffc3a3b14f98b58` |
| `checked/old-alias-closed.cue` (ablation) | `b2f66e60f39e78e7623045f9890a56cfd9c6b03e20409266945cc765c6739573` |
| `checked/candidate/binary-placed.cue` (same on reviewed) | `35922c2b5180947e90abab639599c6dd802746a8b1e24e2f1dc4d5063f30d5ea` |
| `checked/candidate/natural-reverse-legacy-original.err` | `2088fda3bcd48a455d6e87ce5a8faf67b079ea13b76a925bb38cb094d9627c72` |
| `checked/candidate/long-legacy-forward.sorted.json` | `fc54430855d4f7eba4f1c5f6a2c1de259e46c095203781ee7b047662dd7414ec` |
| `probe.py` | `7fc803a9687f1379322ee1aaa9a00327e63201c8cc861d1d24c280f7205ebfbd` |
| `right-host-closed.sh` | `fed76e3788f67d4cf1ec17b408718b6dc105f8509804c815251240f337bca0fa` |
