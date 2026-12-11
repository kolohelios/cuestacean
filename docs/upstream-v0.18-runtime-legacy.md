# #401: Historical inline Binary Runtime

`cue-v018-candidate-instruction-runtime-legacy-replay` covers the positive
matrices in [`labelled_unique_masks_full_old_policies_all_cursors_and_raw_selection_conflicts`](../bootstrap/spec-export/tests/instruction_binary_runtime.rs).
The [selection replay](upstream-v0.18-runtime-selection.md) separately covers
the later live/selected Runtime comparison and conflict.

The historical bridge inlines Module and Runtime but **retains live Group,
R and Right**. It uses that historical bridge in the isolated Right, R,
Group and Binary Tables gates as well as full export. It does not run the
separate Runtime gate; all other gates retain the original operands and
order. Each pin constructs its Binary Tables input via the original Go
export/import route and checks the eleven rows against the written contract.

The inverse and all 40 ordered context operands were checked byte for byte
against the corresponding Rust `old_bridge()`, `context()` and cursor loop.
The labels preserve 16 unique masks, two answers (with the zero mask
intentionally repeated), two priorities and two argv orders: 128 complete
current/historical comparisons per pin. Another 32 pairs cover `firstRule`
and `lastRule` crossed with `nextRule` and `previousRule`, each with or without
the sum-RHS override, under both priorities and orders.

For each successful export, all nine wrappers and both cursor objects must
match independent expectations. Resetting only those already checked values
must recover the recorded canonical whole-policy digest. On the candidate,
the raw bridge still refuses at alias closedness; the separately staged
bridge is the only full-stage operand replaced. The historical stage makes
the alias/case records explicit and preserves the inline Runtime and the
live Group, R and Right references. This is finite positive
coverage, not historical extra-case or diagnostic parity. Separate
[zero-mask admission controls](upstream-v0.18-runtime-legacy-admission.md)
compare the two extra fields without changing this positive replay.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-runtime-legacy-replay
```

The [driver](../infra/tooling/replay-instruction-runtime-legacy.py) records
3,362 reviewed calls and 3,682 candidate calls, including ordered input and
stream receipts. Required checks, the production pin, conformance baseline,
and private trace route are unchanged.
