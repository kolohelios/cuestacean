# #401: Public observer test's separate CLI replay

At `2348dffe2a3a9f2b165bb04186a1de89e9a21b22` on Linux x86-64, both fixed Go
CUE executables preserved all direct CLI assertions in
[`handwritten_public_api_observations_and_separate_inline_exports`](../bootstrap/executor/tests/default_observer.rs).
This replay runs only `cue export` and `cue eval`. It does not run the Rust
test or any observer, trace, or native default solver. It is separate from the
[public observer provider replay](upstream-v0.18-candidate-observer.md).

## Typed operations and source

Read the 24 `case!` entries in that test, keeping each literal operand and the
last two-string `exports` array. Do not use the API observations or default
flags as CLI expectations. For each case, write `probe.cue` with the four
fields below, substituting the literal left and right strings. Keep the final
newline, no package declaration, and the inline conjunctions rather than
references to the `left` and `right` fields:

```text
left: (LEFT)
right: (RIGHT)
sourceExpr: (LEFT) & (RIGHT)
sourceReverse: (RIGHT) & (LEFT)
```

Use a fresh physical cwd and private HOME per role and case. With the fixed
[reviewed and candidate paths](upstream-v0.18-executor-oracle-survey.md#normal-executor-all-direct-public-cli-cases-replayed),
network isolation, empty inherited environment, `PATH=/nonexistent`,
`CUE_REGISTRY=none`, and a ten-second subprocess deadline, call:

```sh
"$cue" export probe.cue -e sourceExpr
"$cue" export probe.cue -e sourceReverse
```

For each expected incomplete or conflict export, first require exit 1, empty
stdout, and a non-setup diagnostic; then run `eval` with the same operands and
selector. Eval must succeed for incomplete, and fail with empty stdout for
conflict. For concrete export require success and the exact handwritten scalar
after stripping ASCII whitespace. In particular, do not parse i64 extrema
through floating point. This is the same case and argv shape as the test, with
stronger subprocess and stream isolation for the standalone replay.

The [checked replay](replay-public-observer-cli.py) verifies the exact Rust
source and executable hashes. With the three store inputs already realized
(two Go executables and Python), pass a new output directory in a caller-owned
scratch root:

```sh
python=/nix/store/9qkpw9669q6w9nl6bmh2k35nq76i52nf-python3-3.13.18/bin/python3
env -i /run/current-system/sw/bin/unshare -Urn \
  "$python" -IB docs/replay-public-observer-cli.py "$scratch/observer"
```

Do not retry without network isolation if namespace setup fails.

## Paired results

| Operation and written expectation | Pairs | Byte-identical | Drift |
| --- | ---: | ---: | ---: |
| Concrete export | 23 | 23 | 0 |
| Incomplete export | 23 | 0 | 23 |
| Conflict export | 2 | 2 | 0 |
| Eval after incomplete export | 23 | 23 | 0 |
| Eval after conflict export | 2 | 2 | 0 |

The 73 paired calls preserve every success, value, refusal, and eval phase.
A second replay in fresh roots reproduces the same source, status, stdout,
stderr and classification files byte for byte.
All 23 changed receipts are incomplete-export stderr: the same diagnostic
heading, allowing its trailing colon, with changed source locations in
`probe.cue`. Status and stdout match. The two distinct conflict exports and
evals remain refusals; their stderr is also byte-identical.

The seven asymmetric cases stay asymmetric. `176-asymmetric`,
`186-asymmetric-one`, `186-asymmetric-two`, and `188-asymmetric` export a
concrete value only in their forward selector; `176-abstract-asymmetric`,
`176-nested-asymmetric`, and `188-m2-asymmetric` export a concrete value only
in reverse. This does not suggest an order-invariant selection rule.

Source test SHA-256: `2649577bbf6d5a9f1766ce96b5d1079a71e0db727bf7720642adc9a1dd0d1662`.
The tab-separated receipt classification (case, selector, operation, written
expectation, comparison in case order) hashes to
`a11443c80f128bf76a3edd2d72279485ac4ccfac9f9beef10ff867a049e4dcb8`.
These observations neither replace an API/trace assertion nor qualify a
research suite, native semantic change, or required pin upgrade.
