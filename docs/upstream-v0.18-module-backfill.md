# #401: Module opcode backfill and fail-stop replay

`cue-v018-candidate-instruction-module-backfill-replay` isolates the
`module[0].op` counterfactual in
[`exhaustive_shape_provider_phases_quad_gate_fail_stop_and_direct_hybrid_negative_control`](../bootstrap/spec-export/tests/instruction_module.rs).
The body comes from the Rust test's independent Module expectation, including
its complete header and footer. The negative deletes just the first opcode.
The replay preserves the original forward argv and adds its reverse as a
control.

| Route | Reviewed v0.16.1 | Candidate v0.18.0 |
| --- | --- | --- |
| Ordinary path, opcode missing | Text, First and Step pass; Module refuses, with no later gate or full export | Same |
| Explicit bypass of the four Module gates | Full export fills `module[0].op` with `text` | Raw full export refuses at alias closedness; staged full export fills the opcode |
| Opcode restored, ordinary path | All gates pass and full export succeeds | All gates pass; raw full export refuses; staged full export succeeds |

The ordinary missing-opcode refusal is exit 1 with empty stdout and
`#InstructionModule.module.0.op: incomplete value string:`. The explicit
bypass retains native Binary Tables construction, Go import, and the
Right, R, Group, Binary, Runtime and Core gates in their original order.
The replay calls the Rust `export` API with the package first, even when
Go reverses its file order. The API result matches the independent whole
Binary value, and the CLI matches the API bytes. Both Go pins import API
stdout; neither CLI stdout nor captured JSON supplies an import. Only the candidate's full composition changes the byte-checked bridge
operand; it still receives the same incomplete Module body in the bypass.

Every successful full export matches the independent whole Module and the
canonical full-policy SHA-256 after `jq -S`:
`d6f9f6cc2dc8d8108082c0c0c82f1351ae54059021e50c11f5000584c1d79f21`.
This is evidence of backfill under the explicit bypass, not evidence that an
incomplete provider should pass the ordinary Module gate.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-module-backfill-replay
```

The [driver](../infra/tooling/replay-instruction-module-backfill.py) records
48 reviewed and 52 candidate Go calls, eight native CLI calls, and eight
API calls. All previous observations are unchanged. The
[shared Module expectation](../infra/tooling/module-replay-expectations.py)
is independent of the backfill runner and also serves the four related
Module replays. Report SHA-256:
`0412a4b2b5b14ab18ae662763ad34b9ce62019224605e004d85f933689f51556`.
This does not qualify the test's separate hybrid, malformed-provider or
shell controls. It changes no required checks, pin, baseline, or trace route.
