# #401: Canonical Complete Policy cohort

`cue-v018-candidate-instruction-policy-cohort-replay` covers
[`whole_independent_policy_native_stages_cli_orders_repeats_go_and_renames`](../bootstrap/spec-export/tests/instruction_policy.rs)
(exporter ledger row 29). It is separate from the verifier's own canonical
recipe and from the source-effect matrix in row 28.

Thirteen calls to the existing native API build the nine upstream stages,
Core, Unary, and the Group and Shell views. Each adapter embeds the complete
actual output of its dependencies, including their final newline. Four
calls to the unchanged `compose-policy.jq` combine the five parts in their
original order. The five independent part trees match the compiled Rust
expectations, and every intermediate and the final policy match their
independent values. The expected trees never enter construction.

The Group and Shell views each repeat in both operand orders. The native
API and CLI return identical bytes for the unrenamed repetitions. The
standalone renames preserve complete values in the API, native CLI, and
both Go lanes. Renamed API calls remain owner-first, as in the test; the
standalone Go and CLI calls reverse their file operands on the reverse leg.

Each full Go call uses its own fresh default-free Binary export, serialized
into a CUE definition just as in the test. No Go import or native Binary
DATA substitutes for that step. The ten original gates retain the same
providers and file order. Natural, left-twice, and reverse contexts match
the complete expected policies in both orders. All six unadapted v0.18.0
full exports still refuse at alias closedness; changing only the full
bridge recovers the expected values. This is not a raw candidate Cargo
pass or a generated Rust check.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-policy-cohort-replay
```

The [driver](../infra/tooling/replay-instruction-policy-cohort.py) records
80 reviewed and 86 candidate Go calls, 27 API and 12 native CLI calls,
and four jq calls. Report SHA-256:
`ba41141216ce0fdaaf43dbd8b20cc428dbbb8a579406aa60c23075ab34e4a748`.
The production pin, required exporter suite, conformance baseline, and
private trace remain unchanged.
