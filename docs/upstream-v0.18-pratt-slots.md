# #401: Exact Pratt missing-slot replays

`cue-v018-candidate-pratt-slots-replay` covers the later omission loops in
[`pratt_policy`](../bootstrap/spec-export/tests/pratt_policy.rs) and
[`pratt_tables`](../bootstrap/spec-export/tests/pratt_tables.rs) (exporter
ledger rows 39 and 40). It is separate from the
[whole-owner phase replay](upstream-v0.18-pratt-owner-phases.md) and the
[positive consumers](upstream-v0.18-pratt-consumers.md).

For the materialized policy, fresh native Body, Add, and Tables feed the two
original `compose-policy.jq` calls. The complete result is checked before
any omission. One of the 40 cases or seven aliases is then deleted from
that result. With only the original schema, bridge, selector, and materialized
partial JSON, both pins can inspect all 47 omissions with `eval`, and both
refuse export with no JSON and the exact missing path, in both orders.
No bridge staging or live owners are used in this matrix. Both pins export
the full materialized recovery control.

For the Tables-only matrix, Body and Add stay live and Tables is absent.
Export takes either no Tables operand or a partial value missing one of
seven aliases, `selectorAction`, or `parseMinimum`. Reviewed Go refuses at
incompleteness. The raw candidate instead refuses at alias closedness in
all twenty attempts. The separate explicit projection retains live Body
and Add and uses the same partial JSON as a literal meet, recovering the
missing-slot diagnostics. It does not use a raw Tables owner or turn those
candidate refusals into raw passes.

The partial JSON bytes in both matrices match the corresponding compact
Rust serialization. The native CLI rejects the unbound Body name and
re-exports unchanged Body and Tables successfully. This does not rerun
the Rust library's typed `Unknown` assertion or exercise the compiler.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-pratt-slots-replay
```

The [driver](../infra/tooling/replay-pratt-slots.py) records 210 reviewed,
230 candidate, six native and two jq calls. Report SHA-256:
`eadfa7bdcaf578f39a2d122fa1325512c9993297fab86069377646ba0a117b66`.
The production pin, required exporter suite, conformance baseline, and
private trace remain unchanged.
