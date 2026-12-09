# #401: Runtime preparation ledger and consumer isolation

`cue-v018-candidate-instruction-runtime-preparation-replay` covers
[`independent_preparation_ledger_source_provider_adapter_bounds_and_pipeline_isolation`](../bootstrap/spec-export/tests/instruction_binary_runtime_native.rs)
(exporter ledger row 9). The opt-in Rust probe links the existing exporter
crate without changing its API, CLI, or production build. The fresh native
Right → R → Group chain and independent Binary Tables pass both API and CLI
checks. The Runtime adapter retains the complete produced Binary, Group,
and R bytes in that order.

| Provider | Nodes | Field edges | List edges |
| --- | ---: | ---: | ---: |
| Binary | 50 | 49 | 0 |
| Group | 162 | 142 | 19 |
| R | 7 | 6 | 0 |

The 17-node owner and one root reference give an original arena of 237.
The two whole-target projections yield a preparation ledger of
`1 + 237 + 2×4 + 2×(142 + 49) + 19 = 647`. At 646 steps the real Rust API
returns `Error::Limit("evaluation steps")` in both source orders. On the
same input, 4096 recovers the independent whole Runtime tree, byte-identical
to the ordinary native CLI. This is not a claim that 647 is enough for a
successful export; ordinary evaluation still has to run.

Padding only the adapter with ASCII spaces gives a 65,537-byte pair whose
individual operands remain within 65,536 bytes. The API returns
`Error::Limit("source bytes")`; the native CLI exits 2 with empty stdout
and `resource limit: source bytes`. The original unpadded pair recovers.

Both Go pins import the actual native outputs unchanged, including fresh
Runtime and Right data after recovery. The forward live and reverse fully
placed tuples share the same imported Binary, retain all ten original gates,
and match the complete expected policy, including Runtime and `sum`. The
unstaged candidate refuses at alias closedness in both tuples; substituting
only its full-export bridge exposes the matching whole values. This is not
an unchanged candidate Cargo pass.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-runtime-preparation-replay
```

The [driver](../infra/tooling/replay-instruction-runtime-preparation.py)
records 27 reviewed and 29 candidate Go calls, seven native CLI calls,
and ten API probe processes. The sandbox and network-isolated host replay
reports agree byte for byte, SHA-256
`f9778a6acf629b636c953e49d011443a8d8158aae607c39174a2dd27009b54cb`.
The production pin, required exporter suite, conformance baseline, and
private trace are unchanged.
