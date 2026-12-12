# #401: Pratt positive consumer replay

The opt-in `cue-v018-candidate-pratt-consumer-replay` separates the exact
positive tuples from [`pratt_policy.rs`](../bootstrap/spec-export/tests/pratt_policy.rs)
and [`pratt_tables.rs`](../bootstrap/spec-export/tests/pratt_tables.rs).
It covers the renamed and unrenamed Body, the no-increment context, the
complete materialized policy, and raw vs native-placed Tables. Both argv
orders are measured. This is separate from the
[whole-owner omission replay](upstream-v0.18-pratt-owner-phases.md).

| Test operand route | Reviewed raw export | Candidate raw export | Candidate staged export |
| --- | --- | --- | --- |
| Renamed Body, raw Add and Tables | Complete | Closedness refusal | Same complete value |
| Unrenamed Body, raw Add and Tables, with and without no-increment | Complete | Closedness refusal | Same complete value |
| Complete materialized policy with no raw owners | Complete | Complete and equal | Not used |
| Raw Tables or native Tables, each with both raw Body and raw Add, with and without no-increment | Complete | Closedness refusal | Same complete value |

All candidate raw refusals are exit 1, empty stdout, and begin
`aliases: field not allowed:`. In particular, replacing **only** Tables
with native DATA does not fix the original raw Body composition. The
fully materialized control needs no projection, but cannot replace the
raw route or test a live Add preference.

The stage retains the actual Body, Add, and Tables operands. In the renamed
case, the stage removes the renamed Body's original root embedding, keeps
its private `#OtherBody` and renamed local binders, and updates only the
fixed projection's references to that owner. It does not revert the rename.
The placed Tables route retains the original 2,779 native output bytes as
its raw JSON operand and joins that DATA, not the raw Tables owner, in the
staged meet. The no-increment variants retain their original context. In
all successful routes, the default Add opcode is `concat` and the forced
Add result is exactly `{"op":"lower","field":"left"}`. Complete outputs
match the [independently recorded canonical and forced digests](upstream-v0.18-pratt-raw-proof.md)
after `jq -S`, including all 40 cases and seven aliases.

The original raw file order is reversed as a tuple. In the staged lane,
reversal swaps schema and staged operand only; it does not exercise a
reversed provider order inside the projection. The separate [context operand replay](upstream-v0.18-pratt-context-operands.md)
keeps the original selector and extra context as independent files. Body, Add and Tables DATA
come from the existing native two-file exporter and unchanged
[`compose-policy.jq`](../bootstrap/compose-policy.jq). Native renamed Body
exports also agree in both orders. No captured policy replaces evaluation.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-pratt-consumer-replay
```

The [driver](../infra/tooling/replay-pratt-consumers.py) records 46 Go
calls, five native exports, and two compositions. Linux strict sandbox
build/rebuild and a network-isolated host run reproduce the same report,
SHA-256 `e18dbcb732c6c6886723df96b2541bb67a6e5de6a2344de319cf40b54388172c`.
This is a positive comparison, not qualification of the missing-slot,
unsupported-profile, or full exporter tests. No required check, pin,
baseline, or trace route changes.
