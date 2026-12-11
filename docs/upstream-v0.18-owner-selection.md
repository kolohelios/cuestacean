# #401: Live and selected Group and Right Operand

`cue-v018-candidate-instruction-owner-selection-replay` covers the selected-DATA
endings of the [Operand Cases](../bootstrap/spec-export/tests/instruction_operand_cases.rs)
and [Right Operand](../bootstrap/spec-export/tests/instruction_right_operand.rs)
nine-site tests. The [inline Group](upstream-v0.18-group-legacy.md) and
[inline R](upstream-v0.18-r-legacy-masks.md) replays cover the preceding live
comparisons. [Binary Runtime selection](upstream-v0.18-runtime-selection.md)
is separate.

These routes select different owners:

- **Group:** Each pin exports the isolated live Group in both orders. The
  driver checks `leftOperand` and all eight cases against handwritten
  expectations and places the actual result as the selected Group. Right and
  R stay live.
- **Right Operand (R):** The native exporter checks the whole Right DATA and
  appends its actual bytes to the sole-root companion. Native R export in
  both orders produces the same 120-byte wrapper. Each Go pin imports those
  bytes unchanged as the selected R. Right, Group and Runtime stay live.
  The original replay produces these bytes via the CLI. The separate
  [selected R API replay](#selected-r-api-replay) checks the Rust library/CLI
  equality assertion and uses library output for the imports.

Both routes preserve all ten gates and retain their distinct full argument
orders: Group precedes Module in the Group route and follows Module in the
R route. Both orders use the same selected owner bytes at the relevant gates
and at full export. Only the candidate's staged full export replaces its
bridge operand.

With `lowering.cue`, both live and selected owners give the same complete
reviewed policy. With `lowering-left-twice.cue`, live owners change only the
sum RHS to `left`; selected owners refuse. The driver checks all nine
wrappers and normalizes just the checked sum RHS to compare the whole
reviewed-policy digest. The original candidate full exports all refused at
alias closedness, including the positive controls.

Reviewed conflicts start at
`cases.sum.args.1.value.value.field: conflicting values "right" and "left":`.
The staged candidate starts at `cases.sum: 2 errors in empty disjunction:`
and supplies the same leaf witness. Both require exit 1 and empty stdout.
This preserves the live/selected distinction and conflict leaf, not the
original diagnostic heading or bytes.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-owner-selection-replay
```

The [driver](../infra/tooling/replay-instruction-selected-owners.py) records
92 reviewed and 100 candidate calls per route, plus three separate native
calls for R. Report SHA-256:

| Report | SHA-256 |
| --- | --- |
| `group.json` | `1e75748e2d6b3b944b9ee55a43b9d355055787e6133392f5fce79d236e9ff3a4` |
| `right-operand.json` | `9418e5322e60c48c5d12622154838d36ba79aa2c4de026d4437e2409c98e7e8d` |

## Selected R API replay

`cue-v018-candidate-instruction-selected-r-api` calls the existing Rust
`export(owner, adapter)` entry point twice. It exports the whole 23-byte
Right value, appends those exact bytes to the sole-root R companion, and
exports the complete 120-byte R wrapper. The native CLI must match those
bytes for Right and for R in both operand orders. Both Go pins import the
API-produced R unchanged in both full-policy orders. All ten gates, live
controls, placement and forced conflict checks use the original replay's
runner. This is the selected tail of the Right Operand test, not the
[standalone native R source-effects replay](upstream-v0.18-r-native.md).
Group selection remains Go-produced in the original replay.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-selected-r-api
```

The [API replay driver](../infra/tooling/replay-instruction-selected-r-api.py)
adds two library receipts; all 195 original R observations and the selected
placement digest are unchanged. Report SHA-256:
`a4dd2ec3d46d0bf108d72bb690fd8cdee240e15041be204c359f47f9848635bf`.

The required exporter suite, production pin, conformance baseline and
private trace route are unchanged.
