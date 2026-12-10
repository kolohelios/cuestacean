# #401: Native Binary Runtime source effects

`cue-v018-candidate-instruction-runtime-native-replay` covers
[`all_six_source_effects_rebuild_native_chain_and_complete_raw_native_policies`](../bootstrap/spec-export/tests/instruction_binary_runtime_native.rs)
(exporter ledger row 8). Unlike the [live Runtime replay](upstream-v0.18-runtime-live.md),
this uses native Binary DATA in **both** Go routes.

The Rust `export` API rebuilds Right → R → Group alongside independent
package-first Binary Tables. Each variant builds Runtime through the API
from an adapter containing the whole Binary, Group, and R API bytes in
that order. The CLI matches each stage byte for byte, including both Binary
and Runtime file orders. A separate Right API export supplies the placed
consumer. The preparation ledger remains a separate check.

The replay keeps an unchanged control and all six source effects:

- Add a space after the opening parenthesis, or redirect Runtime's Left
  reference to R.
- Change Binary's `difference` method to `sum`, or swap the actual `index`
  and `difference` source keys. The inverse preserves every unrelated byte.
- Change Group's Left field to `right`, or change R's field reference to the
  literal `left`, propagating through Group and Runtime.

The changed source bytes and complete native stage values match the compiled
Rust test constructors in a separate audit. Each pin imports the actual
API outputs unchanged. The live route replaces only Binary with its import; the
fully placed route imports all five helpers. Both orders retain all ten
original gates and match the complete predicted policy, including the eight
Group cases, Runtime, and every unaffected sibling. All 29 unstaged candidate
full exports refuse at alias closedness. Replacing only the candidate's full
bridge recovers the expected values; no gate or provider changes.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-runtime-native-replay
```

The [driver](../infra/tooling/replay-instruction-runtime-native.py) records
355 reviewed and 384 candidate Go calls, 61 native CLI calls, and 46 API
calls. The 800 prior observations are unchanged. Report SHA-256:
`9ff67d3636739beb65307742d37a6484a03cde3591af54d93b63d8210bb7820b`.
This is focused evidence, not a candidate Cargo pass. The production pin,
required exporter suite, conformance baseline, and private trace are unchanged.
