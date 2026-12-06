# #401: public default provenance and readiness CLI replay

At Cuestacean base `2348dffe2a3a9f2b165bb04186a1de89e9a21b22`
(`x86_64-linux`), both realized Go CLIs satisfied every independently written
behavioral assertion in the [executor oracle survey's allowlist](upstream-v0.18-executor-oracle-survey.md)
for `default_provenance` and `default_readiness`. There were **95 paired
behavioral calls**: 74 exports and 21 evals. Of these, **76** matched exactly
in status, stdout and stderr; **19** differed only by a source position on
an incomplete export. Neither CLI changed an expected value, refusal category,
or the distinction between successful eval and incomplete export. The
separate `version` guards did not pass on the candidate.

## Pinned inputs and invocation boundary

Offline `nix eval` on `path:$(pwd -P)?dir=infra/tooling` with IFD and lock
updates/writes disabled, followed by `nix derivation show --offline`, resolved
`checks.x86_64-linux.bootstrap-research` to
`/nix/store/gf66ahcda4la9i3g9ll07hyk5zpcqzl4-bootstrap-research-0.1.0.drv`.
Both Rust target files were byte-identical in the committed base, the checkout
and the realized research source `g9j4ykafnisb6yr5r507gfrw14nzmcw8-source`.
The cwd for every command was `executor/` in that store source. The check
inherits reviewed `pkgs.cue` from [its executor base](../infra/tooling/nix/executor-base.nix);
the candidate is the separate opt-in [CLI package](upstream-v0.18-candidate-cli.md),
not a change to that input.

| CLI source revision | Executable under `/nix/store` | Executable SHA-256 |
| --- | --- | --- |
| Reviewed v0.16.1, `6d609d768f1686f9a3a2a20197cacdbb70e5c79d` | `nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue` | `e67cd476bb3e54cab81b60a3a041fdc969377d659001984368bfe28a77ec294a` |
| Candidate v0.18.0, `81b90d2963ed1d60b99306e45507fe6d73f37bb5` | `23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue` | `9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb` |

The checked executable paths are the realized outputs of
`cxgwbvkhgrz3jzy702jhqwm2ysxidi5b-cue-0.16.1.drv` (a direct research check
input) and `7kcdn1rza8zrapmbq6n07yijcg37fja1-cue-v018-candidate-0.18.0.drv`.
The locked derivations supply source and vendor identities, not `cue version`.

The Rust helpers resolve `cue` on `PATH` and inherit cwd and environment;
they set no command-local variables. The host replay retained that invocation
shape in a controlled environment: only `HOME` (scratch, separate per pin),
`TMPDIR` (shared scratch), `PATH` (only the selected store `bin`),
`CUE_REGISTRY=none` and `LC_ALL=C`. It did not inherit the host login
or attempt to recreate the whole Nix build environment. Stdin was closed.
Every child had a 10-second timeout; no launch failure, timeout, signal or
missing input counted as a refusal.

For each row, stage fresh files in a private, absolute temp directory, using
identical operand paths for the two pins so path text can be compared raw.
Keep `schema.cue` exactly `package probe\n` and `program.cue` exactly
`package probe\nvalue: <expression>\n`. Commands (from the cwd and environment
above) are:

```sh
cue export "$schema" "$program" -e value --out json
cue eval "$schema" "$program" -e value
```

Export runs first. Eval runs immediately afterward on the same two files
**only** for a checked-in incomplete row whose export met the refusal guard.
There is no eval for concrete or conflict rows. Replay in the source order
below within each target, without deduplicating shared cases or swapping
operand order. This does not simulate Rust's test scheduler or repeat the
same public calls for different Cargo feature profiles. Capture status,
stdout and stderr separately, without rewriting diagnostic paths.

### Separate version guards

Each target's separate `cue version` was run once per CLI. All four calls
exited 0 with empty stderr and reported Go `go1.26.10`. Reviewed printed
`cue version (devel)` and `CUE language version v0.16.1`, satisfying both
unchanged exact-line guards. Candidate printed `cue version v0.18.0` and
`CUE language version v0.18.0`, failing both guards. This is the expected pin
mismatch, not a behavioral failure or a passing replay of the full Rust tests.
Behavioral rows were evaluated independently of this mismatch.

## Ordered behavioral rows

Integers below are the authored `Concrete(i64)` expectations, not values
learned from either executable. `I` means a refused export with empty stdout
and `incomplete value` on stderr, followed by successful eval. `C` means a
refused export with empty stdout and `conflicting values` on stderr. Every
concrete export on both pins exited 0 and emitted the exact listed decimal
integer plus newline with empty stderr. Both endpoints of i64 were compared
as integers, never via floating point. All `I` and `C` exports exited 1.

For two-ID rows, run `left&right` then `right&left` without added spaces or
parentheses. The two expected outcomes follow that order.

### `default_provenance` (P01–P40)

From [`default_provenance.rs`](../bootstrap/executor/tests/default_provenance.rs),
including the independent `Oracle` expectations in its `both_orders` callers:

| IDs | Case | Left | Right | Expected |
| --- | --- | --- | --- | --- |
| P01, P02 | Flat support elimination | `(*1\|2)` | `(1\|2\|*3)` | `1`, `1` |
| P03, P04 | Nested coverage | `(*2\|3)` | `((*1\|2)\|3)` | `2`, `2` |
| P05, P06 | Present bottom | `(*1\|2)` | `(1\|*2)` | I, I |
| P07, P08 | Asymmetry 1 | `(*1\|2)` | `((*1\|2)\|*3)` | `1`, I |
| P09, P10 | Asymmetry 2 | `(*int\|1)` | `((*1\|2)\|3)` | I, `1` |
| P11, P12 | Asymmetry 3 | `(*((*1\|2)&(1\|*2))\|3)` | `(*3\|1\|2)` | I, `2` |
| P13, P14 | Both-order falsification | `((*1\|2)\|*3)` | `(*2\|1)` | I, I |

| IDs | Case | Expression | Expected |
| --- | --- | --- | --- |
| P15 | Marks 1 | `*1\|2` | `1` |
| P16 | Marks 2 | `1\|*2` | `2` |
| P17 | Marks 3 | `*1\|*1` | `1` |
| P18 | Marks 4 | `*1\|*2` | I |
| P19 | Marks 5 | `*(*1\|2)\|3` | `1` |
| P20 | Marks 6 | `(*1\|2)\|*3` | `3` |
| P21 | Marks 7 | `(*1\|2)\|3` | `1` |
| P22 | Marks 8 | `(*1\|2)\|(*3\|4)` | I |
| P23 | Marks 9 | `*((*1\|2)&(1\|*2))\|3` | I |
| P24 | Abstract int | `*int\|1` | I |
| P25 | Top refinement | `(*_ \|1)&2` | `2` |
| P26 | Mark refinement | `(*1\|2)&2` | `2` |
| P27 | Ordinary conflict | `1&2` | C |
| P28 | Sibling visibility | `(((*1\|2)&2)\|1)` | I |

P29–P40 are the provenance permutation pairs below.

### `default_readiness` (R01–R34)

From [`default_readiness.rs`](../bootstrap/executor/tests/default_readiness.rs),
including its `both_oracles` callers. The first five expressions are, in order:

| ID | Case | Expression | Expected |
| --- | --- | --- | --- |
| R01 | Both-order falsification, forward | `((*1\|2)\|*3)&(*2\|1)` | I |
| R02 | Both-order falsification, reverse | `(*2\|1)&((*1\|2)\|*3)` | I |
| R03 | Refine to 1 | `(((*1\|2)\|*3)&(*2\|1))&1` | `1` |
| R04 | Refine to 2 | `(((*1\|2)\|*3)&(*2\|1))&2` | `2` |
| R05 | Refine to 3 | `(((*1\|2)\|*3)&(*2\|1))&3` | C |

| IDs | Case | Left | Right | Expected |
| --- | --- | --- | --- | --- |
| R06, R07 | Flat support elimination | `(*1\|2)` | `(1\|2\|*3)` | `1`, `1` |
| R08, R09 | Present bottom | `(*1\|2)` | `(1\|*2)` | I, I |
| R10, R11 | Nested coverage | `(*2\|3)` | `((*1\|2)\|3)` | `2`, `2` |
| R12, R13 | Asymmetry 1 | `(*1\|2)` | `((*1\|2)\|*3)` | `1`, I |
| R14, R15 | Asymmetry 2 | `(*int\|1)` | `((*1\|2)\|3)` | I, `1` |
| R16, R17 | Asymmetry 3 | `(*((*1\|2)&(1\|*2))\|3)` | `(*3\|1\|2)` | I, `2` |

| ID | Case | Expression | Expected |
| --- | --- | --- | --- |
| R18 | Abstract int | `*int\|1` | I |
| R19 | Abstract top | `*_ \|1` | I |
| R20 | Forced scalar | `*(*1\|1)\|1` | `1` |
| R21 | i64 minimum | `int&-9223372036854775808` | `-9223372036854775808` |
| R22 | i64 maximum | `int&9223372036854775807` | `9223372036854775807` |

R23–R34 are the readiness permutation pairs below.

### Written permutations, both orders

Each P pair uses the displayed left operand and right operand `1`. Each R
pair uses the same left operand and right operand `int` (only the flat public
oracle; the nested native matrix makes no other CLI calls). In every pair,
forward precedes reverse, and both independently expect `1`.

| Permutation | Left | Provenance IDs | Readiness IDs |
| --- | --- | --- | --- |
| `012` | `(*1\|2\|3)` | P29, P30 | R23, R24 |
| `021` | `(*1\|3\|2)` | P31, P32 | R25, R26 |
| `102` | `(2\|*1\|3)` | P33, P34 | R27, R28 |
| `120` | `(2\|3\|*1)` | P35, P36 | R29, R30 |
| `201` | `(3\|*1\|2)` | P37, P38 | R31, R32 |
| `210` | `(3\|2\|*1)` | P39, P40 | R33, R34 |

## Behavior and diagnostic comparisons

| Target | Export pairs (concrete / incomplete / conflict) | Eval pairs | Exact pairs (export + eval) | Diagnostic-only pairs |
| --- | --- | ---: | ---: | ---: |
| `default_provenance` | 40 (27 / 12 / 1) | 12 | 41 (29 + 12) | 11 |
| `default_readiness` | 34 (24 / 9 / 1) | 9 | 35 (26 + 9) | 8 |
| Total | 74 (51 / 21 / 2) | 21 | 76 (55 + 21) | 19 |

**No behavior drift on these rows.** The counterexample is still incomplete
in both orders, and the three asymmetries still yield `(1, I)`, `(I, 1)` and
`(I, 2)`. Refinements R03–R05 still yield `1`, `2` and conflict. Both conflict
receipts were identical even on stderr: P27 reports `conflicting values 2 and 1`;
R05 reports two conflicts in an empty disjunction. All 21 evals exited 0 with
empty stderr and byte-identical stdout. The assertions require eval success;
the observed text below (each with trailing newline) is additional evidence,
not a new expected result.

| Rows | Both eval outputs |
| --- | --- |
| P05, P06, P08, P13, P18; R01, R08, R09, R13 | `1 \| 2` |
| P14, P28; R02 | `2 \| 1` |
| P09, P22; R14 | `1 \| 3` |
| P11, P23; R16 | `1 \| 2 \| 3` |
| P24; R18 | `int` |
| R19 | `_` |

**Diagnostic-only drift.** In 19 cases the reviewed export gave one line
`value: incomplete value <text>` (the text is the same as that row's eval
output). The candidate adds a colon and one indented line with the relative
path to `program.cue`, changing no value text, alternative order, stdout, or
status. The new location is `:2:8` except at P28 and R19, where it is `:2:9`.
These are all `I` rows except P24 and R18: their `incomplete value int:`
receipts already point to `program.cue:2:9` and match byte for byte.

This preserves the public evidence behind the
[provenance falsification](default-provenance-spike.md) and the
[conservative readiness boundary](default-readiness.md). It does not evaluate
native predictions, graph identity, or `Suspended` decisions; `Suspended` is not
a CUE result category. No build, Rust research test, observer, private trace,
or sealed holdout ran. This host replay neither qualifies a pin change nor
changes the held production default-export boundary.
