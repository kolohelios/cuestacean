# #401: Complete Module cohort in the Cargo consumer

`cue-v018-candidate-instruction-module-cohort-replay` covers
[`complete_independent_tree_payloads_chain_orders_repeats_names_and_original_bridge`](../bootstrap/spec-export/tests/instruction_module.rs),
exporter ledger row 19. It is separate from the
[canonical Nix verifier](upstream-v0.18-instruction-module-verifier-survey.md)
and the [Module backfill replay](upstream-v0.18-module-backfill.md).

The native CLI builds Text, First, and Step independently and appends the
actual whole JSON outputs to the Module companion. The complete native
Module is 1,396 bytes. Two repeats in each file order produce identical
bytes. The same two-file Go calls and both renamed standalone routes match
the independent complete Module value. Go output is compared as a value,
not against the native encoding. The replay uses the native CLI for the
source profiles; it does not rerun the Rust library/CLI equality assertions.

Each pin compares the live cohort with all four native-placed definitions,
using the same natural selector in both orders. The four Module gates run
first. Native Binary Tables is constructed independently for each policy
call and its actual bytes are imported unchanged. Right, R, Group, Binary,
Runtime, and Core gates follow in their original order. Each full consumer
uses the exact provider bytes it checked; no gate output is reused.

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
62 reviewed, 66 candidate, and 21 native calls. Report SHA-256:
`a1d9505b9cebe94b603d25b50319411c25e5ff6e34a47e11d97ed41f87278417`.
The production pin, required exporter suite, conformance baseline, and
private trace route remain unchanged.
