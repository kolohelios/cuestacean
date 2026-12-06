# #401: public CLI replay of context and transparent preferences

At Cuestacean base `2348dffe2a3a9f2b165bb04186a1de89e9a21b22` on
`x86_64-linux`, both realized Go CUE binaries met all the checked-in
**behavioral** CLI expectations for these two targets. Of **196 paired calls**
(124 exports and 72 evals per binary), **126** matched byte for byte in
status, stdout and stderr. The other **70** were incomplete exports: the
candidate added a source position without changing the value text or the
incomplete-vs-conflict distinction. Neither target's version guard passes
with the candidate; the version calls are counted separately.

## Inputs and replay method

The allowlist is the `context_preferences` and `transparent_preferences`
entry in the [executor oracle survey](upstream-v0.18-executor-oracle-survey.md).
Offline, read-only Nix evaluation with IFD, substitution and lock updates/writes
disabled identified `checks.x86_64-linux.bootstrap-research` as
`gf66ahcda4la9i3g9ll07hyk5zpcqzl4-bootstrap-research-0.1.0.drv`. Its direct
reviewed CLI input is `cxgwbvkhgrz3jzy702jhqwm2ysxidi5b-cue-0.16.1.drv`.
The opt-in [`cue-v018-candidate`](upstream-v0.18-candidate-cli.md) is
`7kcdn1rza8zrapmbq6n07yijcg37fja1-cue-v018-candidate-0.18.0.drv`, not an
input replacement. Both target sources in the realized `src` matched the
committed files byte for byte. CLI cwd was
`/nix/store/g9j4ykafnisb6yr5r507gfrw14nzmcw8-source/executor`.

| CLI source revision | Executable under `/nix/store` | Executable SHA-256 |
| --- | --- | --- |
| Reviewed `6d609d768f1686f9a3a2a20197cacdbb70e5c79d` | `nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue` | `e67cd476bb3e54cab81b60a3a041fdc969377d659001984368bfe28a77ec294a` |
| Candidate `81b90d2963ed1d60b99306e45507fe6d73f37bb5` | `23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue` | `9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb` |

Run the direct subprocesses once per pin, not once per Cargo profile. Each row
has two files at the same absolute paths for both pins: `schema.cue` contains
`package probe\n`; `program.cue` contains `package probe\nvalue: <source>\n`.
Use these argv, with `$cue` an absolute path. Export precedes eval; eval is
called only on rows whose written expectation is incomplete or conflict.

```sh
"$cue" export "$schema" "$program" -e value             # context
"$cue" export "$schema" "$program" -e value --out json  # transparent
"$cue" eval "$schema" "$program" -e value                # both, conditional
```

The runner and all CLI children ran inside a new Linux network namespace
(`unshare --user --map-current-user --net`), verified distinct from the host and
with only loopback. Every invocation used closed stdin, a 10-second timeout,
and a cleared environment containing only per-pin scratch `HOME` and `TMPDIR`,
`PATH=/nonexistent`, `CUE_REGISTRY=none` and `LC_ALL=C`. The runner captured
status and raw stdout/stderr separately by target, test/case, renaming, order,
command, selector and pin. The assertions came from the committed `Oracle`
branches, not either CLI's output, native spike reports or generated DATA.

## Exact bounded rows

The two matrices below use each target's `Case::sources`. Substitute the
listed integers for `{a}` through `{e}` as applicable, without rewriting any
parentheses or marks. The renaming loop is outermost; for each tuple take the
cases in table order, with forward `left&right` before reverse `right&left`
(no inserted spaces). Do not deduplicate even if the source or result is
repeated. The expectation column lists forward, then reverse; `I` is
incomplete and `C` is conflict, not a JSON value. A letter denotes the exact
integer from the tuple.

### `context_preferences`: 54 matrix exports, then 9 extras

In [`independent_matrix_keeps_new_falsifications_old_results_and_asymmetries_separate`](../bootstrap/executor/tests/context_preferences.rs),
use `[1, 2, 3, 4, 5]`, `[-9, -2, 0, 5, 12]`, `[5, 4, 3, 2, 1]` in that order.
Expectations are from `Case::cue`, not `Case::expected`.

| Case | Left | Right | Forward, reverse |
| --- | --- | --- | --- |
| `ContextUnionGap` | `(((*{a}\|{b})&(*{b}\|{a}))\|{a})` | `(*{a}\|{b})` | I, I |
| `MarkedAncestorGap` | `(*((*{a}\|{b})\|{c})\|(*{d}\|{e}))` | `({a}\|{d})` | a, a |
| `Transparent` | `((*{c}\|{a})\|{c})` | `((*{a}\|{b})\|(*{c}\|{b}))` | I, I |
| `OldMarked` | `((*{a}\|{b})\|*{c})` | `(*{b}\|{a})` | I, I |
| `AsymValues` | `((*{a}\|{b})\|(*{b}\|{a}))` | `(*{a}\|{b})` | a, I |
| `AsymBottom` | `(((*{a}\|{b})&(*{a}\|{c}))\|{c})` | `(*{c}\|{a})` | c, I |
| `Agreement` | `(*{b}\|{c})` | `((*{a}\|{b})\|{c})` | b, b |
| `Flat` | `(*{a}\|{b})` | `(*{b}\|{a})` | I, I |
| `Dead` | `(*{a}\|{b})` | `({a}\|{b}\|*{c})` | a, a |

The extra calls are in source order: rows 55–57 from
`context_facts_explain_new_gaps_and_motivating_correction_without_repair`,
58–62 from `flat_bottom_lone_mark_and_syntactic_m2_are_not_rewritten`, and
63 from `equal_valued_occurrences_and_refinements_keep_exact_contexts`.

| Export row | Exact source | Expected |
| ---: | --- | --- |
| 55 | `(*((*1\|2)\|3)\|(*4\|5))` | `1` |
| 56 | `(*((*1\|2)\|3)\|(*4\|5))&(1\|2\|3\|4\|5)` | `1` |
| 57 | `(1\|2\|3\|4\|5)&(*((*1\|2)\|3)\|(*4\|5))` | I |
| 58 | `((*1\|2)\|*3)` | `3` |
| 59 | `(*(*3\|1)\|2)&(1\|2)` | I |
| 60 | `(1\|2)&(*(*3\|1)\|2)` | `1` |
| 61 | `((*1\|2)\|*3)&(1\|2)` | I |
| 62 | `(1\|2)&((*1\|2)\|*3)` | I |
| 63 | `((*1\|2)\|1)&3` | C |

### `transparent_preferences`: 60 matrix exports, then 1 extra

In [`bounded_renaming_matrix_preserves_three_distinct_evidence_classes`](../bootstrap/executor/tests/transparent_preferences.rs),
use `[1, 2, 3]`, `[1, 3, 2]`, `[2, 1, 3]`, `[2, 3, 1]`, `[3, 1, 2]`,
`[3, 2, 1]` in that order. Expectations are from `Case::oracle`, not
`Case::expected`.

| Case | Left | Right | Forward, reverse |
| --- | --- | --- | --- |
| `AsymmetricValues` | `((*{a}\|{b})\|(*{b}\|{a}))` | `(*{a}\|{b})` | a, I |
| `AsymmetricBottom` | `(((*{a}\|{b})&(*{a}\|{c}))\|{c})` | `(*{c}\|{a})` | c, I |
| `BothOrderFailure` | `((*{c}\|{a})\|{c})` | `((*{a}\|{b})\|(*{c}\|{b}))` | I, I |
| `NestedAgreement` | `(*{b}\|{c})` | `((*{a}\|{b})\|{c})` | b, b |
| `FlatBottom` | `(*{a}\|{b})` | `(*{b}\|{a})` | I, I |

Row 61 is the one conflict in
`refinements_force_or_conflict_then_restore_dormant_occurrence_facts`:
`(((*3|1)|3)&((*1|2)|(*3|2)))&2`.

## Behavioral results

| Target | Exports: concrete / incomplete / conflict | Eval: success / refusal | Exact pairs | Stderr-only pairs |
| --- | ---: | ---: | ---: | ---: |
| `context_preferences` | 28 / 34 / 1 (63) | 34 / 1 (35) | 64 | 34 |
| `transparent_preferences` | 24 / 36 / 1 (61) | 36 / 1 (37) | 62 | 36 |
| Total | 52 / 70 / 2 (124) | 70 / 2 (72) | 126 | 70 |

- Concrete exports exited 0 with exactly the expected integer plus newline
  and empty stderr. No float normalization was used.
- All 70 incomplete exports exited 1 with empty stdout and `incomplete value`.
  In every one, the only change was a colon appended to the reviewed first
  line and a second line with the relative `program.cue:2:8` position. For
  example, context row 1 retained `value: incomplete value 1 | 2` before the
  added colon and location. No ordering in the diagnostic's value text changed.
  The 70 corresponding evals succeeded with byte-identical stdout and empty
  stderr; eval text is an observation, not an independent test expectation.
- Both conflict exports exited 1 with empty stdout and `conflicting values`
  diagnostics. Both corresponding evals also exited 1 with empty stdout.
  For each of those four pairs, all diagnostic bytes matched between pins.

There were no status or stdout differences, missing-input errors, launch
failures or timeouts among the behavioral calls. The candidate preserved all
of the written operand-order asymmetries.

## Separate version guards and limits

Each target calls `cue version` once before its matrix, for two identity pairs
outside the 196 behavioral pairs. Both binaries exited 0 with empty stderr.
Reviewed printed `cue version (devel)` and `CUE language version v0.16.1`;
candidate printed `cue version v0.18.0` and `CUE language version v0.18.0`.
Both reported Go 1.26.10. The `v0.16.1` substring guard passes in both targets
for reviewed and fails in both for candidate. The standalone behavioral calls
do not bypass a test guard or establish that either Rust target would pass
under the candidate. Source identity comes from the pinned derivations, not
from the version display.

This is a replay of only the bounded direct public CLI calls. No builds,
research tests, observer/provider programs, private trace or sealed holdout ran.
It is not evidence for native preference semantics, a research feature profile,
or a production CUE pin change.
