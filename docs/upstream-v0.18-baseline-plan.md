# #401 / #368: Candidate conformance adapter plan

Decision proposal for [#401](https://github.com/kolohelios/cuestacean/issues/401)
and [#368](https://github.com/kolohelios/cuestacean/issues/368), reviewed at
Cuestacean `150277a4341e9eb15620d76d1668d78fdfe3233c`. Keep the required v11
runner, reviewed v0.16.1 pin, manifest and baseline unchanged. Scope: the
three changed root absolute package operands, the two new nested assertions,
the four literal export/vet cases, and the resolve/023 conflict. This is not
adapter admission, new coverage, baseline generation, or pin approval. Apply
the separate [diagnostic guard review](upstream-v0.18-diagnostic-guard-review.md)
without changing its scope; other fixtures and harness-only remainders stay put.

## Absolute `cmd_filetypes` operands

In [`run.py`'s `filetype_package_cases`](../infra/tooling/conformance/run.py),
v11 guards a unique negated command on the correct side of the single copy,
plus layout. For the three absolute rows that produces a static `unsupported`,
not a process test; v11 does not validate their platform-specific stderr blocks.
Its launcher only binds the two allowlisted absolute **file** operands. Against
the candidate archive the two root directory guards lose their `!` commands
and fail setup; the extensionless guard still recognizes the negated command
but does not check the changed assertion. Neither outcome approves a candidate
contract. The fixed pilot instead pins both raw preambles and full archives,
checks the actual assertions, and runs role-specific contracts.

`WORK` below is the fresh physical `work/`, not a string to be shell-expanded.
Exact stderr lines end in LF; all rejections require exit 1 and empty stdout.
In the reviewed Linux control all three cases reject with
`cannot use absolute directory "PATH" as package path`, with `PATH` matched
against the actual argv element including any trailing slash.

| Reviewed v11 ID → candidate proposal ID | Archive lines (reviewed → candidate); stage | Candidate Go contract and proposed disposition |
| --- | --- | --- |
| `reject-absolute-package` → `absolute-package` | 31–33 → 30–31; `export WORK/somepkg`, pre-copy, cwd `work/` | Exit 0, empty stderr, exact `export.golden`. Two versions have opposite success contracts. Record behavior drift and the native operand-admission gap, not a rejection pass. Use an explicit mapping, not the old `reject-` ID for a success assertion. |
| `reject-absolute-package-slash` → `absolute-package-slash` | 34–36 → 32–33; `export WORK/somepkg/`, same stage | Same distinct behavior drift. Keep the slash in argv and the reviewed stderr comparison; do not collapse the two directory cases. |
| `reject-absolute-extensionless` → `absolute-extensionless` | 58–60 → 54–55; `export WORK/somefile`, post-copy, cwd `work/` | Exit 1, `./somefile is a file and not a package directory`. Record diagnostic/classification drift and the native operand-admission gap. Do not substitute the relative file-as-package, bare lookup, or `cue:` absolute-file case. |

The historical native result for all three is on **reviewed** members: exit 1,
empty stdout, `cuestacean: input must be an explicit .cue/.json file or - for stdin`.
For a candidate-only review, verify that exact refusal separately on the
candidate member tree; never copy the historical result into that role. Root Go
success requires the unchanged golden bytes (including final LF) and strict
JSON matching the independent value `{"a": 5}`. Reuse the reviewed archive
and exact Linux Go refusal as controls. Retain the existing `./somepkg`,
`./somepkg/`, absolute `.cue`, typed absolute extensionless, bare lookup and
relative file-as-package controls under their own contracts. Require an independently reviewed native
contract and a new paired observation before granting credit: directory exports
must actually load the package and return the value, and the extensionless row
must reach file-as-package classification rather than operand admission.

### Nested module: preserve both assertions, not two more passes

Candidate L59–64 is one ordered block after the copy, `cd nested`, two
rejections, then `cd ${WORK}`. The reviewed archive has no nested module or
assertions; mark that role `not-applicable`, not skipped success. Keep both
candidate-only observations. Stage the whole candidate archive and the
post-copy `somefile` in each role's own tree. The unmodified root module
`mod.test/test` and nested module `mod.test/nested` both declare `v0.9.0`;
retain `nested/x.cue` and the empty parent `cue.mod/` marker. Launch directly
from physical `work/nested/`, never execute `cd`. Require candidate Go
`absolute-package` at root to match its golden first, proving the same target
loads from its own module. A failed control blocks both nested runs and fails
the review; it is not evidence of an outside-root rejection.

| Candidate case | Fixed argv after executable | Candidate Go (both) | Native on candidate bytes; proposed disposition |
| --- | --- | --- | --- |
| `nested-module-relative` (L60–61) | `export`, `./../somepkg` | `cannot determine import path for "./../somepkg" (dir outside of root)` | `cuestacean: target outside module: WORK/somepkg`; retain the outside-module observation, with exact physical target matching. No parity credit from the pilot. |
| `nested-module-absolute` (L62–63) | `export`, physical `WORK/somepkg` (no slash) | Same diagnostic: Go reports the relative path from the nested cwd | Exact native absolute-operand refusal above. Record different stage, not module-boundary coverage. Same symbolic argv as the root case is not the same case. |

Any later native boundary admission needs independent expectations tying the
rejection to the actual module and target, plus a native in-module positive
control on that same candidate package. Test absolute admission separately
before crediting the nested absolute form; the relative observation cannot
stand in for it.

### Platform decision

Limit the proposed process contracts to the exact `x86_64-linux` inputs of
[#532](https://github.com/kolohelios/cuestacean/pull/532), with the documented
Go 1.26.10 builds. The reviewed script also has all three `[windows]`
`no encoding specified for file` branches. Check those as original source
assertions, not as measured output. The candidate removes those conditionals;
that does not supply Windows evidence for root success, file classification,
or the nested cases. Mark Windows and other unmeasured systems out of scope
for this review. A broader adapter requires explicit platform selection,
attested tools, staged path/separator and trailing-slash rules, independent
exact exit/stream expectations per role, and live platform controls (including
the reviewed Windows branches if Windows is included). Do not accept a
Linux-or-Windows regex or silently skip a required branch on a supported host.

## Evaluator archives: only the bounded CLI adaptations

- **`cue/testdata/export/{000,003}.txtar`: propose retaining both case IDs per
  archive**, `in.cue:export` and `in.cue:vet-concrete`. v11 checks a stripped
  empty preamble and the sole `.cue` member `in.cue`, then stages only `in.cue`.
  The candidate fails that preamble guard. Match *exactly* the candidate UTF-8
  line `#inlinetest:exclude skip — tests export format, not evaluator semantics`
  followed by one LF, for only these two hashes; the reviewed preamble is zero
  bytes. `in.cue` and `out/evalalpha` are unchanged; `out/compile` disappears
  and `out/eval/stats` changes `Disjuncts: 1` to `0`. Guard the complete per-role
  archive and member set and check unchanged `in.cue` bytes. Stage each intact
  archive, as in the [pilot](upstream-v0.18-conformance-pilot.md#changed-archives-literal-export-and-concrete-vet).
  Use `export in.cue` with strict typed JSON against the existing independent
  strings `hello` and `hello` + LF + `world`; the fixed pilot documented the
  JSON strings `"hello"` and `"hello\nworld"` plus a terminating LF. Keep exit
  0 and empty stderr, and `vet -c in.cue` with exit 0 and **both** streams
  empty. Native's historical pilot used reviewed members; run it on the
  candidate staging before claiming a candidate result. Neither a prefix match
  on the preamble nor comparison against Go output or dumps replaces any check.
  The preamble is metadata; no inline or dump semantics are under test.
- **`cue/testdata/resolve/023_correct_error_messages.txtar`: hold the conflict
  row on unchanged candidate bytes.** v11's `in.cue:vet-concrete` requires
  the stripped `#name: correct error messages` / `#evalPartial` preamble and
  the sole `.cue` member. It stages `in.cue` alone and checks the conflict,
  not the old evaluator harness. The candidate has zero preamble bytes,
  replaces `out/compile` and `out/evalalpha` with `out/errors.txt`, and changes
  stats. The original conflict `a: "a" & 1` now carries the multiline
  `@test(err, code=eval, contains="conflicting values", args=["a", 1], pos=[0:4, 0:10])`.
  The old guard stops before invocation. With the guarded intact archive and
  `vet -c in.cue`, both Go CLIs exit 1 with empty stdout and the exact
  [conflict at `./in.cue:1:4` and `1:10`](upstream-v0.18-conformance-pilot.md#changed-evaluator-archive-resolve023_correct_error_messages).
  Native exits 1 with empty stdout on both sources, but only on reviewed bytes
  reports `cuestacean: conflicting value types`; on candidate bytes it reports
  `cuestacean: source byte 13: expected LF between file fields` at the `@`.
  Keep the reviewed pass/control and an explicit unresolved candidate entry:
  Go CLI conflict, native parse refusal (`nativeOnCandidate: unsupported`),
  `evaluatorComparison: not-compared`. This is loss of candidate conflict
  coverage, not the same pass with a different diagnostic. Do not strip
  `@test`, rewrite the input, or use `out/errors.txt` as the CLI golden.

To recover resolve/023's candidate CLI conflict row, require native to reach
evaluation on the **original** annotated member and match an independently
reviewed exact conflict contract (not a generic error or Go's current output).
If that is out of scope, #368 must explicitly account for the lost row before
any baseline decision. A separately approved, Apache-2.0-attributed translation
could test the CLI conflict under a different identity, never as a replacement
pass on the unchanged candidate source. Comparing the inline evaluator
assertion itself is separate work: it needs an explicit harness/mode and
independently specified error code `[eval]`, message, structured arguments and
relative positions; Go CLI text neither tests these nor preserves the legacy
partial mode. Leave the inline assertion unadapted, explicitly accounted for.

## Handoff: a candidate-only harness, after separate review

1. Keep the existing v11 gate and the fixed #532 pilot/ledger immutable. In an
   opt-in review entry point, bind both source revisions/NARs, both Go CLI
   derivations/binary hashes and the exact native package to their roles. Check
   inventory and per-role archive hashes, raw preambles/blocks, member names and
   bytes before launching anything. Use a closed set of case descriptors
   (path, case, source role, tool role, platform, argv, cwd, copy and control),
   not commands extracted from txtar. Preserve original license and attribution.
2. Reuse the bounded staging pattern: fresh physical cwd per role/case, private
   home/cache, empty PATH, no registry or stdin, no shell or upstream harness,
   original files, and only the single byte copy at its documented stage.
   Reject missing, extra, symlinked or escaping stage members and directory/file
   mismatches. Bind literal absolute arguments only inside the staged tree;
   preserve the deliberate slash. Compare complete streams with the actual
   physical path before substituting its symbolic name in any receipt. Use the
   five-second timeout with process-group cleanup and 1 MiB per stream inside
   a real offline Nix sandbox; a temporary directory is not that sandbox.
3. Check reviewed and setup controls first, then candidate Go against its own
   independently fixed contract, then native on candidate bytes. Preserve
   historical source roles; distinguish setup/provenance failure, timeout,
   abnormal exit, wrong oracle, semantic mismatch, exact unsupported boundary,
   and unadapted assertion. For the opt-in report, unsupported/observed is not
   pass even when the refusal is expected. Add focused negative controls for
   swapped sources/tools, altered or duplicate blocks, wrong copy/cwd/module,
   lost trailing slash, wrong target, malformed/duplicate-key JSON, stdout on
   rejection, noisy vet and parse refusal masquerading as the conflict. Fail
   closed on missing, duplicate, or unexpected case IDs or outcomes; also
   check that repeat runs from different physical roots yield identical receipts.
4. Compare by path and case with the fixed ledger, explaining every retained,
   renamed, candidate-only, or held assertion. Keep original unsupported and
   harness-only boundaries explicit; do not adopt the coverage report as a test
   input. This proposal ends at a review receipt, not a baseline. Any subsequent
   baseline/pin decision needs independent expectation approval and the
   [remaining #401 gates](upstream-v0.18-review.md#staged-upgrade-gates-not-run),
   including paired inventory/conformance sandbox checks and full preflight.
   Never derive expected results from live output or retag a failure as a pass.

## Evidence read at this revision

Reviewed Go CUE source `6d609d768f1686f9a3a2a20197cacdbb70e5c79d`, candidate
`81b90d2963ed1d60b99306e45507fe6d73f37bb5`: compared the pinned txtar bytes
against `run.py`, `candidate_pilot.py`, the v11 baseline and the fixed ledger.
Both source NARs and all three executable hashes match `pilot-v11.json.inputs`;
its native input is the historical `0e627ec493966e56fc57420a5b7bbc0f4ae4a9e9`
package, not native built at this review's base.

| Original archive | Reviewed SHA-256 | Candidate SHA-256 |
| --- | --- | --- |
| `cmd/cue/cmd/testdata/script/cmd_filetypes.txtar` | `bfbf9f04c95c0c8e9fd0b2f35c8344bdc5b448d86a5a8ccaf893e54bf5dc8046` | `ea8015255b35eb22e22349f06c7592201e8edbf53968d38ff7f4f047d27efe2b` |
| `cue/testdata/export/000.txtar` | `4f195886888dc4c5e5bc860b2dfe750b613e9cc2002876a8e413303ed98f6cdd` | `d65247000b152e3508221835f58b244c01fc578ac520cff02f0fd8dc783c0d7b` |
| `cue/testdata/export/003.txtar` | `5bac57c6b371c1196544e677ac3f3dd7eebf4dbddacec8c175ead29193b804e1` | `e8b3cb7b32b19be6adf9959d085a5f8feb239ae5a97430f1432c79920c7a5f17` |
| `cue/testdata/resolve/023_correct_error_messages.txtar` | `7ee5c69f9b9ae877b117f67193f2096f014998d87b6edded999b09d1a8c4cb51` | `4885e8da97fbe90573c222a255a42bdc4b43dd61c86b58256524b6596687bfff` |

| Existing receipt | SHA-256 |
| --- | --- |
| Required `baseline.json` (v11) | `c95edf72a6be735589fd54066ad092dbd3d4dde7999a5fb0a7dbbf84f3e2f900` |
| #532 `candidate-inventory.json` | `7ffafe0a0a31711ed819dc5f2d9537e375f9ad7afcda1704ca74324b00fcedf6` |
| #532 `pilot-v11.json` | `d4fd78df7587d0d3ec6ebba5a154f1b2cafebe8e82fa460c00a037da04db1c6d` |
| #532 `reconciliation-v10.json` | `70b83a928cf712b0d7810154c4489e4b45b83e3ade18172ff27a9d89dcc19bf9` |
| #532 `reconciliation-v11.json` | `48df1c47c53a28346bf7e3a1364cfe54dfddb04d91570e9bfd7694de23b1967f` |
| Existing `candidate-coverage.json` | `9b5b280f02255ecf4b79b43fbf422e7172ab368a69e8b1d9b5be48ae78e44c67` |

The [#532 verifier](upstream-v0.18-sandbox-pilot.md#validation-at-introduction)
replayed pinned CLI contracts in an offline Linux sandbox and verified exact
receipt bytes. The [coverage report](upstream-v0.18-candidate-coverage.md)
uses those receipts and binds the original paths; these four paths are all
changed and selected, not whole-archive coverage. Its 36 selected CLI rows
across ten paths, two separate candidate-only observations, and two harness-only
remainders do not measure parity over 3,446 candidate paths. In particular,
selection of resolve/023 does not turn its different-stage finding into a
candidate conflict pass. This review read and hashed existing evidence only;
no pilot, coverage generator, fixture, build, or upstream harness was run.
