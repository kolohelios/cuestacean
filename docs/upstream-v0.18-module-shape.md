# #401: Module shape matrix and full opcode refusal

`cue-v018-candidate-instruction-module-shape-replay` covers the beginning of
[`exhaustive_shape_provider_phases_quad_gate_fail_stop_and_direct_hybrid_negative_control`](../bootstrap/spec-export/tests/instruction_module.rs),
through the `unknownModuleOpcode` case. The [backfill](upstream-v0.18-module-backfill.md)
and [hybrid](upstream-v0.18-module-hybrid.md) replays cover the later routes.
The Rust `export` API reconstructs the initial Module from fresh whole Text,
First, and Step API outputs. The paired CLI agrees byte for byte. Go imports
the actual whole Module API bytes and checks the original mixed tuple with
live Text, First, and Step.

The mutations use the independent Rust baseline tree, not that native export.
All 41 literal whole-Module mutations byte-match the corresponding Rust
`serde_json` serialization. The replay preserves the original file order for
objects, reverse order for lists, and both orders for leaves; the four
selectors always run Text, First, Step, then Module.

- Removing any of the 13 string leaves allows all four `eval` commands but
  fails export at its exact incomplete field. Replacing a leaf with `false`
  instead yields a type conflict. The 52 ordinary consumer calls per pin
  repeat the isolated gates and stop before Binary setup or full export.
- An extra member in each of the 10 closed objects is refused. Shortening
  or lengthening each of the two fixed lists fails at its own list path.
- Omitting a provider operand and supplying its empty definition are separate
  cases. All four `eval` commands can inspect the tuple, but export stops at
  the affected helper even if the already placed Module is complete. The six
  forward checks retain the original empty, abstract, and partial bodies.

The complete `unknownModuleOpcode` string passes the original shape gate.
The ordinary consumer repeats it, imports fresh package-first Binary API bytes, and
passes all six later gates. Reviewed full export exits 1 with empty stdout:
`#InstructionLowering.module.0: 2 errors in empty disjunction:` heads the
refusal, and the `module.0.op` witness conflicts `"text"` with
`"unknownModuleOpcode"`. Unstaged v0.18.0 instead refuses at alias closedness.
Changing only the candidate full-export bridge exposes the same heading and
opcode witness as reviewed. This is not a successful raw export or typed
compiler evidence.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-module-shape-replay
```

The [driver](../infra/tooling/replay-instruction-module-shape.py) records
661 reviewed and 662 candidate Go calls, nine native CLI calls, and six API
calls. All prior rows are unchanged. Report SHA-256:
`9806b738729e656f79b5bf99725adb04d5233152de62b5d643528ca66772a420`.
This is focused evidence, not a Cargo pass. The production pin, required
exporter suite, conformance baseline, and private trace remain unchanged.
