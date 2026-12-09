# #401: Binary Tables source effects

`cue-v018-candidate-instruction-binary-effects-replay` covers
[`arbitrary_keys_methods_affixes_and_actual_source_swaps_predict_complete_data`](../bootstrap/spec-export/tests/instruction_binary_tables.rs)
(exporter ledger row 11). It compares complete standalone native and Go
values in both operand orders for the four original source changes:

- Unicode, punctuation, and quote-bearing keys, including an empty method
  and affixes with a decoded newline and tab.
- An actual source-key swap between `index` and `difference`, with an inverse
  that restores the original bytes.
- Change only the `index` method, or replace the method prefix and suffix for
  all eleven entries.

The arbitrary-key source stays standalone. For each of the other three
mutations, a fresh native export supplies the compact serialized value that
Go imports, just as in the Rust test. Neither the independently expected
value nor a gate's output serves as that import input. The ten original gates
keep their operand order and original bridge. The full policies preserve the
eleven aliases and every sibling outside the replaced Runtime selector.
The six unstaged v0.18.0 full exports refuse at alias closedness; replacing
only the candidate's full-export bridge recovers the expected values.

The two malformed native sources fail separately: an outer interpolation
reference gives `Unsupported("template interpolation slot")`, and a boolean
method gives `Unsupported("literal table string required")`. The matching
native CLI calls exit 2 with no JSON; the unchanged table recovers. These
are native source refusals, not Go schema failures or typed compiler tests.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-binary-effects-replay
```

The [driver](../infra/tooling/replay-instruction-binary-effects.py) preserves
80 reviewed and 86 candidate Go calls, 17 native CLI calls, and two API
probe calls. The six changed sources and the compact import bytes match
compiled Rust constructions. Sandbox and network-isolated host reports
agree byte for byte, SHA-256
`1e3bb7f242a5b156a5c57097991b2a20ed1d5831dc396a82a3552294e0c138c5`.
This is not an unchanged candidate Cargo pass. The production pin, required
exporter suite, conformance baseline, and private trace are unchanged.
