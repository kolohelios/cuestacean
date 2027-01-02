# #401: Opt-in Unary replacement full composition

`cue-v018-candidate-exporter-unary-replacement-adapter` extends the
[Complete Policy layer](upstream-v0.18-exporter-complete-policy-adapter.md)
with [60 approved calls](https://github.com/kolohelios/cuestacean/issues/401#issuecomment-8294400409)
from the [Unary replacement replay](upstream-v0.18-unary-replacement.md):

- **12 whole exports:** natural, left-twice, and reverse contexts, in both
  orders with live Unary or direct native `data.json`. The candidate must
  preserve the independent Unary tree and aliases, the live sum and cursor
  effects, and every unaffected sibling.
- **24 incomplete inspections:** no Unary or one of eleven omitted slots,
  in both orders. Only these `eval` calls skip the four Module export gates.
  The rendered public policy must show the omitted aliases as abstract
  non-empty strings and the omitted case as an abstract disjunction, with
  the other Unary aliases and method selections still concrete.
- **24 full export refusals:** the same omissions, with all ten gates.
  Expect exit 1, empty stdout, and precisely the selected incomplete paths
  (eleven for total absence). A prerequisite, closedness, or setup failure
  cannot satisfy this check.

The build-only patch keeps the original native producers, per-call Go
Binary export and import, and direct Unary operand bytes. There is no Unary
import or fallback. The [adapter](../infra/tooling/instruction-unary-replacement-cargo-adapter.py)
checks exact phase, role, order, and raw input bytes before substituting only
the full bridge. The [input registry](../infra/tooling/exporter-v018-unary-replacement-fixtures.tsv)
contains compact sorted hashes of the file-name to raw-byte-hash map, not
captured results. The adapter publishes actual child stdout or stderr only
when its phase-specific check passes. Setup mismatches exit 125.

The candidate's successful staged `eval` receipts rendered
115,345–116,532 bytes. The 128 KiB output cap applies only to those exact
inspection calls. Export and diagnostic limits and the child deadline are
unchanged. This is not evidence that incomplete policies can export JSON.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false \
  ./infra/tooling#cue-v018-candidate-exporter-unary-replacement-adapter
```

The complete debug and release census requires only the approved Unary key
to clear. The required Go v0.16.1 pin, exporter suite, conformance baseline,
and private trace remain unchanged.
