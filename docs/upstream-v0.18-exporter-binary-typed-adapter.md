# #401: Opt-in Binary Tables typed-boundary adapter

This opt-in profile is limited to the [reviewed instruction slice](https://github.com/kolohelios/cuestacean/issues/401#issuecomment-7659450643):
five original forward full exports in
[`go_schema_negatives_are_distinct_from_go_accepted_typed_boundary_controls`](../bootstrap/spec-export/tests/instruction_binary_tables.rs).
It layers on the [Pratt profile](upstream-v0.18-exporter-pratt-adapter.md)
without changing any required or raw test source.

The [test patch](../infra/tooling/exporter-v018-binary-typed-cargo.patch)
keeps the original candidate import and standalone Binary check, the full
Binary Tables gate, and all nine retained gates. It additionally verifies
that a failed gate cannot satisfy the negative assertion. The
[adapter](../infra/tooling/binary-typed-cargo-adapter.py) admits only the fixed
candidate executable and the five exact full operand tuples. It checks the
provider bytes against the candidate's actual imports, substitutes the one
hash-locked bridge at its original position, and runs one `export`. Other
paths and operands are unmodified. Setup or unexpected outcome exits 125,
not the semantic refusal status.

- The three schema-negative mutations require exit 1, empty stdout, and
  `#InstructionLowering.cases.binaryRuntime: 9 errors in empty disjunction:`.
  This is an enclosing diagnostic, not a more specific leaf witness.
- The alias `noSuchCase` and 129-byte selector must reach successful full
  export with the exact mutated leaf. Removing that one change in a separate
  comparison must recover the independent whole-policy digest. Actual Go
  stdout is returned unchanged.
- The separate [typed compiler replay](upstream-v0.18-binary-typed.md)
  continues to feed actual successful Go bytes into the compiler and check
  the two typed refusals. No Go refusal gets native compiler credit. The
  restored control remains in that standalone replay.

```sh
nix build --offline --no-link --no-substitute --max-jobs 1 --cores 2 \
  --option sandbox true --option sandbox-fallback false --option builders '' \
  --option timeout 1800 ./infra/tooling#cue-v018-candidate-exporter-binary-typed-adapter
```

Both complete Cargo profiles must still exit 101. Only this one approved
key may change from failure to success; all other outcomes and assertion
sites must match the prior opt-in census. Core, bypass and historical
wiring are outside scope. Go CUE v0.16.1 remains required.
