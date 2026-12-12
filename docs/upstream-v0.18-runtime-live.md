# #401: Live Binary Runtime source effects

`cue-v018-candidate-instruction-runtime-live-replay` covers
[`whole_handwritten_tree_orders_repeats_names_and_source_effects`](../bootstrap/spec-export/tests/instruction_binary_runtime.rs)
(exporter ledger row 7). Each pin exports the original Binary Tables
source and imports its own compact, sorted JSON value, as the Rust test
does. The changed-methods route repeats that export and import for each
operand order. Neither route substitutes native Binary DATA or feeds a
Runtime gate's output into full composition.

The independent six-part Runtime tree includes all eleven methods, both
operand wrappers, and punctuation. It matches two isolated exports and two
full-policy exports per order. The standalone rename changes the Runtime
definition in both owner and bridge, the local `L`/`R` binds and references,
and both filenames. Its `#DifferentRuntime` export still matches the whole
tree in either order.

The three Runtime owner mutations change only the Left wrapper, Right
wrapper, or opening punctuation. The Binary owner mutation changes all
eleven method strings while keeping the Runtime owner untouched. Both
orders match the complete predicted policies, including every unaffected
sibling. The changed and renamed source bytes match the corresponding
compiled Rust constructions. Each gate uses the same providers as its
consumer and retains the original bridge. All 13 unstaged candidate full
exports refuse at alias closedness; substituting only the candidate full
bridge recovers the reviewed values. This is not the six-mutation native
chain or a successful raw candidate Cargo test.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-runtime-live-replay
```

The [driver](../infra/tooling/replay-instruction-runtime-live.py) records
155 reviewed and 168 candidate calls. Report SHA-256:
`85ad9568894451a8c040131624572bb2ef9b0c49adf06429e4780fd72b335d4c`.
The production pin, required exporter suite, conformance baseline, and
private trace remain unchanged. The separate [opt-in Cargo layer](upstream-v0.18-exporter-live-effects-adapter.md)
uses the approved full-export tuples without changing this standalone replay.
