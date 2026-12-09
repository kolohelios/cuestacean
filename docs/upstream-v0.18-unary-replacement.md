# #401: Unary replacement bridge and required slots

`cue-v018-candidate-instruction-unary-replacement-replay` covers
[`replacement_bridge_retains_live_go_policy_contexts_and_requires_all_eleven_slots`](../bootstrap/spec-export/tests/instruction_unary_tables.rs)
(exporter ledger row 36). The existing native API produces the complete
Unary aliases and case. The original live Unary source and the actual
2,107-byte native `data.json` enter full composition directly, without a
Go import of Unary. Neither route adds the old Unary owner as a fallback.

The natural, left-twice, and reverse contexts match complete policies in
both operand orders. The independent Unary tree and aliases remain fixed
while the live `sum` and cursor sites take their expected values. Restoring
only those sites matches the canonical whole-policy digest. Each invocation
uses fresh Binary JSON and its import from the same Go pin.

The original omission controls pass no Unary operand, or supply the exact
Rust-serialized partial JSON with one of ten alias slots or the whole
`unaryRuntime` case removed. For both operand orders, `eval` skips only
the four Module gates and succeeds with an inspectable value; `export`
retains all ten gates and fails without JSON. The reviewed and staged
candidate exports report all eleven incomplete paths when the provider is
absent, or one exact path for a single omission. The native CLI checks the
complete Unary value again after the omission loop.

All 60 unstaged v0.18.0 full calls refuse at alias closedness, including
`eval`. Substituting only the candidate's full bridge recovers the expected
positive and omission phases. This is not a raw candidate Cargo pass or a
generated Rust check.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-unary-replacement-replay
```

The [driver](../infra/tooling/replay-instruction-unary-replacement.py)
records 684 reviewed and 744 candidate Go calls, one native API call, and
one native CLI call. Report SHA-256:
`ef3ff2b06d3ebbec6d00f3099d8215c5a6c61029e6f8b1f5358d072a7d34bd45`.
The production pin, required exporter suite, conformance baseline, and
private trace are unchanged.
