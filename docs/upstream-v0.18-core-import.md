# #401: Live and native Core Cases under unresolved contexts

`cue-v018-candidate-instruction-core-import-replay` covers
[`whole_policy_raw_native_both_orders_and_unresolved_contexts`](../bootstrap/spec-export/tests/instruction_core_cases.rs)
(exporter ledger row 14). A fresh call to the native export API constructs
all 16 Core cases from the original source pair. Its actual JSON bytes
enter Go unchanged as `body.json`. The other route keeps the original
live source as `body.cue`. Each pin separately exports Binary Tables and
imports its own actual Go stdout; neither route substitutes native Binary.

The original sequence for each context is native forward, live forward,
live reverse, then native reverse. All ten gates retain their original
providers and file order, including the isolated Core shape gate before
all other gates. The Core body passed to that gate is also the body passed
to full export; `shape.cue` never enters full composition.

Natural, left-twice, reverse, and both mixed cursor contexts match complete
policies for the two routes and both orders. All 16 Core cases agree with
the independent tree. Only the `sum` Right site changes in left-twice, and
First and Step still select from live sources in the four cursor states.
Restoring those three slots and checking the canonical digest covers every
unaffected sibling. Both mixed contexts match the compiled Rust literals.

All 20 unstaged v0.18.0 full exports refuse at alias closedness. Changing
only the candidate's full-export bridge recovers the expected policies.
This is not an unchanged candidate Cargo pass or a generated Rust check.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-core-import-replay
```

The [driver](../infra/tooling/replay-instruction-core-import.py) records
222 reviewed, 242 candidate, and one native API call. Report SHA-256:
`5b00212e29809e117e6c3f2574ecbc79a71451005e9628d58623fdff52fe00e1`.
The production pin, required exporter suite, conformance baseline, and
private trace are unchanged.
