# #401: Complete Policy source effects

`cue-v018-candidate-instruction-policy-effects-replay` covers
[`every_original_owner_rebuilds_whole_affected_native_chain_with_independent_siblings`](../bootstrap/spec-export/tests/instruction_policy.rs)
(exporter ledger row 28). It uses the same native chain and unmodified
composer as the [canonical cohort](upstream-v0.18-policy-cohort.md), but
restarts from the original owners for each of the fifteen mutations.

- Core and Unary change their own cases. The Binary method edit and actual
  key swap rebuild Binary, Runtime, and the Shell view.
- Right and R reach the same nine wrapped operands through different
  sources. The Group edit changes its eight left arguments and Runtime's
  left wrapper. The Runtime punctuation edit only changes its own tree
  and the Shell view.
- Text header/footer and First/Step changes rebuild Module. The three
  Module-owner edits change the separator, terminator, and body order
  without mutating the upstream Text or cursor sources.

All thirteen native API stages are checked against independent trees on
every rebuild. Four actual `compose-policy.jq` calls per variant verify
each intermediate. All fifteen whole results match the compiled Rust
expectations and have 512 nodes. A separate receipt audit matches the exact
Rust source bytes and verifies that only the predicted native stage outputs
change from the canonical cohort.

Each pin exports its own live Binary source before each full call and
serializes that actual output into the Go Binary definition. All ten gates
retain their original argv and providers. Both operand orders produce the
complete expected policies on reviewed Go and the staged candidate. All 30
unstaged v0.18.0 full exports still refuse at alias closedness; the staged
call changes only the full bridge.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-policy-effects-replay
```

The [driver](../infra/tooling/replay-instruction-policy-effects.py) records
360 reviewed and 390 candidate Go calls, 195 native API calls, and 60 jq
calls. Report SHA-256:
`674254d5c86f309487b6492afef97a234648bfea7866c5ec2777d4a259a10aff`.
This is focused evidence, not a candidate Cargo pass. The production pin,
required exporter suite, conformance baseline, and private trace are unchanged.
