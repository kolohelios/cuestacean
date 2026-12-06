# #401: public demand and preference CLI replay

At Cuestacean base `f3a1237dd8b1676d0da5d683c4384bd1860a5952` (`x86_64-linux`),
both realized Go CLIs satisfied the public CLI assertions for the two targets
listed in the [executor oracle survey](upstream-v0.18-executor-oracle-survey.md).
Of **15 paired behavioral calls** (12 exports and 3 evals per CLI), **11** had
byte-identical status/stdout/stderr and **4** differed only by an added source
position on an incomplete export. There was no change of value, success/refusal,
or incomplete-vs-conflict phase. The separate `version` call per CLI is not in
those counts.

## Pinned inputs and method

Offline `nix eval` on `path:$(pwd -P)?dir=infra/tooling` (no IFD, lock updates
or lock writes) and `nix derivation show --offline` identified these paths:

- `checks.x86_64-linux.bootstrap-research` is
  `/nix/store/gf66ahcda4la9i3g9ll07hyk5zpcqzl4-bootstrap-research-0.1.0.drv`.
  Its `src` is `/nix/store/g9j4ykafnisb6yr5r507gfrw14nzmcw8-source`. The two
  target files and the three demand CUE operands matched the checkout byte for
  byte. CLI cwd was `executor/` in that realized source.
- The check inherits reviewed `pkgs.cue` from
  [`executor-base.nix`](../infra/tooling/nix/executor-base.nix). Its direct
  input is `cxgwbvkhgrz3jzy702jhqwm2ysxidi5b-cue-0.16.1.drv`. The candidate
  is the opt-in [`cue-v018-candidate`](upstream-v0.18-candidate-cli.md) output
  of `7kcdn1rza8zrapmbq6n07yijcg37fja1-cue-v018-candidate-0.18.0.drv`, not
  a change to the research check's input.
- The same check binds `CUESTACEAN_DEMAND_POLICIES` to
  `/nix/store/628268j3dxjvl7jki59mw99v52nzvamy-cuestacean-native-demand-policies`,
  output of `n8gq5fsg75izqsrg9p6cadivvy2rkpzj-cuestacean-native-demand-policies.drv`.
  The [producer](../infra/tooling/nix/demand-policies.nix) uses the native
  spec exporter, not Go. Only the two existing dispatch DATA files were read;
  missing DATA would have been a setup failure, not a reason to use a Go export.

| CLI source revision | Executable under `/nix/store` | Executable SHA-256 |
| --- | --- | --- |
| Reviewed v0.16.1, `6d609d768f1686f9a3a2a20197cacdbb70e5c79d` | `nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue` | `e67cd476bb3e54cab81b60a3a041fdc969377d659001984368bfe28a77ec294a` |
| Candidate v0.18.0, `81b90d2963ed1d60b99306e45507fe6d73f37bb5` | `23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue` | `9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb` |

Both `version` calls exited 0 with empty stderr. Reviewed printed
`cue version (devel)` and `CUE language version v0.16.1`; candidate printed
`cue version v0.18.0` and `CUE language version v0.18.0`. Both reported
`Go version go1.26.10`. Neither target makes a `version` call; these are
identity controls, not behavioral results or source attestations. The source
and vendor pins come from the derivations, not the version display.

Each subprocess used the absolute CLI path, closed stdin, and an empty
inherited environment with only `HOME` and `TMPDIR` (a scratch home per CLI),
`PATH=/nonexistent`, `CUE_REGISTRY=none`, and `LC_ALL=C`. It had a 10-second
Python subprocess timeout. Exit status and raw stdout/stderr were captured
separately for each CLI, case and command with no diagnostic normalization.
No timeout, launch failure or missing-input error counted as a refusal.

## Raw dispatch DATA exports (2 pairs)

These reproduce `native_artifacts_match_separate_fresh_raw_cue_exports` in
[`demand_policy.rs`](../bootstrap/executor/tests/demand_policy.rs), using
`export "$src/spikes/demand-policy-schema.cue" "$src/spikes/$name.cue" --out json`
with `name` in the order below. No selector or staging rewrite was used.

| Program | Both CLI results | SHA-256 of independent native DATA (`$name.json`) |
| --- | --- | --- |
| `demand-policy` | Exit 0, 986 stdout bytes, empty stderr | `d37e6537492c9ab43fdcc4631e564783951b9ff44dc0cd316000822629f62276` |
| `demand-policy-defer` | Exit 0, 98 stdout bytes, empty stderr | `873ab27094b14372adcce54685d13b0c2cf85d60aa6f86755cda68b0e419511a` |

For each file both Go outputs matched the full native JSON value, with exact
integers, no float conversion, and duplicate keys rejected. The independent
shape also matched: `formatVersion: 1` and a `body` of `if`/`return` nodes.
Canonical dispatch returns `constraints` for `empty`, then `forced`, then
when `recipe` is false; with `recipe` true it returns `defer` for `nested`
and `flat` otherwise. The alternate has only `return defer`. The Go outputs
also matched each other byte for byte; matching native DATA is a JSON-value
comparison, not a serialization comparison.

## Inline `value` exports (10 pairs) and demand evals (3 pairs)

Rows retain source order within
`counterexample_and_coverage_cost_remain_evidence_in_both_operand_orders` in
[`demand_policy.rs`](../bootstrap/executor/tests/demand_policy.rs) and
`both_operand_orders_preserve_flat_support_and_native_semantic_oracle` in
[`preference_projection.rs`](../bootstrap/executor/tests/preference_projection.rs).
For each row, materialize `schema.cue` as `package probe\n` and `program.cue`
as `package probe\nvalue: <expression>\n`. Pass their absolute paths in
that order: `export "$schema" "$program" -e value`. There is no `--out json`
on the inline argv. Run `eval "$schema" "$program" -e value` after export
only for the three demand rows with a checked-in incomplete expectation;
projection has no eval calls. The table separates those written expectations
from the observed eval values (the target asserts eval success, not its text).

| Target / case | Expression | Independent export expectation | Both eval outputs | Paired export comparison |
| --- | --- | --- | --- | --- |
| Demand / nested forward | `((*1\|2)\|*3)&(*2\|1)` | Incomplete | `1 \| 2` | Added position |
| Demand / nested reverse | `(*2\|1)&((*1\|2)\|*3)` | Incomplete | `2 \| 1` | Added position |
| Demand / coverage forward | `(*2\|3)&((*1\|2)\|3)` | `2` | — | Identical |
| Demand / coverage reverse | `((*1\|2)\|3)&(*2\|3)` | `2` | — | Identical |
| Demand / flat retain | `(*1\|2)&(1\|2\|*3)` | `1` | — | Identical |
| Demand / flat opposed | `(*1\|2)&(1\|*2)` | Incomplete | `1 \| 2` | Added position |
| Projection / flat forward | `(*1\|2)&(1\|3)` | `1` | — | Identical |
| Projection / flat reverse | `(1\|3)&(*1\|2)` | `1` | — | Identical |
| Projection / flat opposed | `(*1\|2)&(*2\|1)` | Incomplete | — | Added position |
| Projection / abstract default | `*int\|1` | Incomplete | — | Identical |

On both CLIs all five concrete exports exited 0, emitted exactly the listed
integer plus newline, and had empty stderr. All five incomplete exports exited
1 with empty stdout. The three demand evals exited 0 with empty stderr and
byte-identical stdout including the trailing newline. The abstract-default
export was identical even in stderr: `value: incomplete value int:` followed
by the relative path to `program.cue:2:9`.

On the four changed exports, reviewed stderr was one line: `value: incomplete
value 1 | 2` for three rows and `value: incomplete value 2 | 1` for demand
nested reverse. Candidate stderr adds a colon to the same line and a second
line with the relative path to `program.cue:2:8`. The branch order in the
value text and the export/eval distinction therefore stay intact.

| Target | Export pairs | Eval pairs | Byte-identical pairs | Diagnostic-only differences |
| --- | ---: | ---: | ---: | ---: |
| `demand_policy` | 8 | 3 | 8 | 3 |
| `preference_projection` | 4 | 0 | 3 | 1 |
| Total | 12 | 3 | 11 | 4 |

This is host replay evidence for only these public subprocesses, not the two
Rust integration targets or either Cargo feature profile. No build, research
integration executable, observer, private trace, or sealed holdout ran. It
neither tests native demand/projection execution nor qualifies a pin change.
