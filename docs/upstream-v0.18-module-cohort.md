# #401: Complete Module cohort in the Cargo consumer

`cue-v018-candidate-instruction-module-cohort-replay` covers
[`complete_independent_tree_payloads_chain_orders_repeats_names_and_original_bridge`](../bootstrap/spec-export/tests/instruction_module.rs),
exporter ledger row 19. It is separate from the
[canonical Nix verifier](upstream-v0.18-instruction-module-verifier-survey.md)
and the [Module backfill replay](upstream-v0.18-module-backfill.md).

The Rust `export` API builds Text, First, and Step independently. The
replay appends the actual whole API outputs to the Module companion, then
exports the complete 1,396-byte Module through the same API. Both CLI file
orders agree with the upstream bytes. Two Module repeats in each order
agree byte for byte across the API and CLI. The same two-file Go calls and
both renamed standalone routes match the independent Module value, not
necessarily its native JSON encoding.

Each pin compares the live cohort with four definitions imported from
actual API bytes, using the same natural selector in both orders. The four
Module gates run first. Each policy call then constructs fresh Binary Tables
through the API, compares it byte for byte with the CLI, and imports the
API result unchanged. Right, R, Group, Binary, Runtime, and Core gates
follow in their original order. Each full consumer uses the exact provider
bytes it checked; no gate output is reused.

The four unstaged candidate full exports refuse at alias closedness. The
separate staged calls replace only the full bridge. All successful calls
match the independent complete Module and the reviewed whole-policy digest.

The original-array reconstruction matches bytes from the compiled Rust
source check. It removes the forwarder and reinstates exactly one inline
Module array with its original header concatenation. The reconstructed
source is not exported in this test. The adjacent mutation test and the
four deeper historical inverses are outside this replay.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-module-cohort-replay
```

The [driver](../infra/tooling/replay-instruction-module-cohort.py) records
62 reviewed and 66 candidate Go calls, 21 native CLI calls, and 16 API
calls. All prior CLI and Go observations are unchanged. Report SHA-256:
`9c74a53ba352c60f641cc7ff85f8a5c898ed1122ab627a797353dd2fd1035d50`.
The production pin, required exporter suite, conformance baseline, and
private trace route remain unchanged.
