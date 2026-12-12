# #401: Opt-in candidate Go expectations

This profile implements the approved **candidate-Go-only** expectations in
[the disposition proposal](upstream-v0.18-exporter-disposition-proposal.md).
It does not approve instruction or Pratt adapters, a new required oracle,
a conformance baseline, or a private trace change.

The [build-only patch](../infra/tooling/exporter-v018-go-expectations.patch)
changes only `tests/container_readiness.rs` and `tests/scalar_defaults.rs` in
the opt-in Cargo lane's unpacked source. Both originals and results are
hash-checked; no patch fuzz is allowed. The required exporter source and
raw diagnostic census are untouched. The new lane still runs every target
in debug and release, without fallback, under the fixed candidate tool.

- **Readiness:** Select on the exact definitions and expression from the
  ten approved recipes, with both disjunct orders. Check the original
  expectation against the fixed reviewed Go executable and require that
  the reviewed result cannot satisfy the candidate expectation. Both named
  layouts and file orders run. A candidate incomplete result needs exit 1,
  empty stdout and the first `value: incomplete value …` heading, without
  conflict or field-admission diagnostics. Controls reject a setup status,
  masked diagnostic, conflict, partial stdout and a wrong whole value.
- **Lexical:** Both raw orders retain the original adjacent spelling. The
  reviewed tool must refuse `export` and `eval` with the lexical heading.
  The candidate must export exactly `{"v":1}` and separately evaluate to
  `v: 1`. Native typed refusals (including bare top), spaced selection,
  quoted/commented text, and the other scalar assertions remain in place.

Both changed test files bind the Go roles to explicit absolute executable
paths supplied by Nix, not a version probe or an observed error. Native
calls continue to use the original test expectations. The retained raw
reviewed lane independently covers the whole unpatched suite.

```sh
nix build --offline --no-link --no-substitute --max-jobs 1 --cores 2 \
  --option sandbox true --option sandbox-fallback false --option builders '' \
  --option timeout 1800 ./infra/tooling#cue-v018-candidate-exporter-go-expectations
```

The aggregate admits a report only if the four readiness test keys and
one lexical test key change from failure to success, with every other
candidate outcome and panic site unchanged from the
[raw census](upstream-v0.18-exporter-suite-survey.md). Both candidate profiles
must still exit 101. A successful diagnostic build is not a passing
candidate suite. Go CUE v0.16.1 remains required.
