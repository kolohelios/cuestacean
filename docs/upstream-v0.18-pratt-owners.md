# #401: Standalone Pratt owner checks

`cue-v018-candidate-pratt-owners-replay` covers the standalone assertions
in [`complete_independent_trees_native_cli_oracle_and_closed_helpers`](../bootstrap/spec-export/tests/pratt_policy.rs)
(ledger row 38). The [Pratt consumer replay](upstream-v0.18-pratt-consumers.md)
covers the separate renamed Body and full-policy routes.

Each call takes exactly two sources: the package and one of the original
Body, Add, and Tables owners. Both operand orders run through the real
Rust `export` API and twice through the installed native exporter CLI.
The API and CLI use `package.cue` and `owner.cue`. Each fixed Go pin runs
`export` on the same bytes under `different-package.cue` and
`different-owner.cue`, in both orders. Neither pin needs the full-policy
bridge, staging, or another owner's data to export any standalone owner.

The whole decoded values match the original independent Rust expectations.
The replay locks the original test and uses compact whole-value digests
from its compiled `expected_body`, `expected_add`, and `expected_tables`
constructors, not snapshots from any exporter. The Body source retains
its private definition and local binders and exports 37 cases. Add has no
such bindings. Both CLI repeats are byte-identical to the corresponding
API output. Go results are compared as decoded values, not as raw stdout.
Go and native CLI stdout retain the test's 65,536-byte bound.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-pratt-owners-replay
```

The [driver](../infra/tooling/replay-pratt-owners.py) records six API calls,
twelve CLI calls, and six Go calls per pin. The network-isolated host
and sandbox report SHA-256 is
`32e7866c332b10bd854a966d8ccdd9799fb43f5d7b641693e985d4306cc491c3`.
This result does not change the
full-policy raw closedness refusal or qualify an unchanged candidate Cargo
test. The production pin, required suite, conformance baseline, and
private trace are unchanged.
