# #401: Opt-in Complete Policy full exports

`cue-v018-candidate-exporter-complete-policy-adapter` extends the
[Module Text layer](upstream-v0.18-exporter-module-text-adapter.md) with the
[36 reviewed exports](https://github.com/kolohelios/cuestacean/issues/401#issuecomment-7831496061):

- Six [canonical cohort](upstream-v0.18-policy-cohort.md) exports span the
  natural, left-twice, and reverse contexts in both orders. Native API
  construction, Group and Shell repeats and renames, and all four actual jq
  compositions are unchanged.
- Thirty [source-effect](upstream-v0.18-policy-effects.md) exports cover the
  fifteen independent source changes in both orders. The Right and Right
  Operand mutations remain different input tuples even when their whole
  values agree.

Each call still exports fresh Go Binary DATA and serializes that value into
its original CUE definition. Neither a Go import nor native Binary replaces
this step. The build-only patch dispatches after all ten original gates.
The [adapter](../infra/tooling/instruction-complete-policy-cargo-adapter.py)
checks the fixed tool, role, exact input bytes and order before replacing
only the full bridge. It requires the complete independently predicted JSON
value and returns actual Go stdout. Setup and contract failures exit 125
without output.

The [fixture registry](../infra/tooling/exporter-v018-complete-policy-fixtures.tsv)
records a role, SHA-256 of the compact sorted map of names to raw file
hashes, and SHA-256 of the compact sorted independent JSON expectation.
The [guard test](../infra/tooling/test-instruction-complete-policy-adapter.py)
re-derives both receipts from the original sources and the independently
authored trees, without using Go, native, or jq output as the expectation.
The executable, original operands and bridge still produce the actual result.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false \
  ./infra/tooling#cue-v018-candidate-exporter-complete-policy-adapter
```

The diagnostic derivation requires exactly the two approved test keys to
clear in both complete profiles. It does not qualify the full candidate
suite. Required Go CUE v0.16.1, the exporter suite, conformance baseline,
and private trace remain unchanged.
