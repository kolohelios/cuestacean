# CUE v0.18.0: closed assembly of raw instruction cases

[#401](https://github.com/kolohelios/cuestacean/issues/401) follow-up to
[#519](https://github.com/kolohelios/cuestacean/pull/519), based on
`6a90c5e9599c4d97b55f3b983e719c88bf40741b`. A closed, explicit projection
from the live Group owner clears the cases failure on the fixed v0.18.0
candidate. Paired with the proven alias adjustment, it exports the full raw
policy for both left-twice and the natural selection. This is a scratch
replay, not a bundle repair or an upgrade decision. The separate
[instruction meet bundle](upstream-v0.18-candidate-build.md#opt-in-instruction-meet-follow-up)
uses the same transform after checking the original ordered operands and bytes.

## One staged operand

Start from the [unchanged 14-operand tuple and provider gates](upstream-v0.18-instruction-closedness.md#unchanged-route-and-phase).
Only operand 2, `lowering-fragments.cue`, is staged. Reuse the closed alias
projection from #519, remove the embedding of `#InstructionOperandCases.cases`,
and wrap the existing 26-slot `cases` record in `close({...})`. Fill the eight
existing Group slots with direct references: `sum`, `less`, `lessEqual`,
`greater`, `greaterEqual`, `notEqual`, `remainder`, and `unify`. For example,
`sum: #InstructionOperandCases.cases.sum`. The other 18 slots still come from
raw Core (16), native Unary DATA (1), and the reference to raw Binary Runtime
(1). The staged fragment SHA-256 is
`74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27`.

The original `#LoweringPolicy` meet, closed helper shapes, and all original
providers remain in place. In particular, the projection does not export
Group first or replace the unresolved Right → R → Group chain with selected
DATA. Raw Runtime still consumes that chain and imported Binary Tables. The
raw Module and both cursor owners are unchanged. No schema opening, language
override, constructed expected JSON, or whole-policy fallback is involved.

## Full byte comparisons

Run both CLIs in separate moduleless scratch directories. Binary Tables and
Module Text imports agree byte for byte. All ten gates run before each full
export in their original order. For each selector and order, compare the
candidate's complete `jq -S .` bytes against a **fresh unchanged v0.16.1
export** with the same selector and order. Reverse means reversing all 14
operands, not selecting `lowering-reverse.cue`. The natural control swaps only
operand 14 to `lowering.cue`; it does not take the canonical bundle route.

| Original selector | Both orders, normalized bytes | SHA-256 |
| --- | ---: | --- |
| `tests/valid/lowering-left-twice.cue` | 15,552 | `81b29cbbff20c10458dc560281e70709185204a63c5e226b9dd9386acfa241b1` |
| `lowering.cue` on the same raw tuple | 15,553 | `d6f9f6cc2dc8d8108082c0c0c82f1351ae54059021e50c11f5000584c1d79f21` |

The unchanged left-twice export also matches the realized reviewed bundle
fixture. That artifact is only an extra byte comparison, never a CUE operand.
Both policies have exactly 26 cases and 21 aliases; the full comparison checks
the names and bodies as well as the counts. The two candidate selections differ
only at `cases.sum.args[1].value.value.field`: natural is `"right"`, left-twice
is `"left"`. The override applies at its use site without retargeting the other
R uses. These are normalized byte claims, not raw field-order claims.

## Rejection controls

- After all ten gates, explicit source meets reject a well-typed extra case,
  a well-typed extra alias, an extra field on the projected `sum`, and integer
  values in the `sum` RHS selector or the Core `int` path. Both full operand
  orders fail with the targeted field or type diagnostic.
- Deleting `int` from raw Core, omitting that Core operand entirely, or omitting
  Unary DATA passes the existing gates but fails the full export as incomplete
  in both orders. The standalone Core gate checks its own oracle, and there is
  no separate Unary export gate on this route.
- Deleting `sum` from its Group owner stops at the Group gate. Omitting any one
  of Module, Text, First, Step, Binary Tables, Group, Binary Runtime, R, or
  Right stops at the relevant provider gate in the original gate order, before
  a `full-export-started` marker. These tests do not bypass failed gates to try
  a reordered full export.

All rejected CUE commands exit 1 with empty stdout and a semantic diagnostic,
not an undefined reference. The missing-slot tests are focused witnesses, not
an exhaustive omission matrix for every nested field.

## Replay

Use the already-realized pins and inputs from the prior replay. From the
workspace root, run the unchanged no-argument baseline and then the opt-in
cases follow-up:

```sh
python=/nix/store/1dhnkvvsw398m8haq18mjx6i95yid3dr-python3-minimal-3.13.17/bin/python3
"$python" -I -B infra/tooling/instruction-closedness-probe.py
"$python" -I -B infra/tooling/instruction-closedness-probe.py --cases
```

The baseline still stops at the unchanged alias failure and at the cases
failure with the alias-only edit. The follow-up prints its separate receipt
root and keeps the staged fragment, operand hashes, exact argv, gate and
full-export receipts, and normalized bytes there. The current `--cases` replay
also covers the distinct `tests/valid/lowering-reverse.cue` selector, with both
operand orders and the original gate inputs, for the opt-in bundle follow-up.
The original #521 proof did not run a build, upstream script, conformance or
trace; it did not attempt later bundle fixtures or the invalid loop.
