# #401: Opt-in Pratt Cargo adapter

The approved adapter covers the [37 audited Cargo calls](https://github.com/kolohelios/cuestacean/issues/401#issuecomment-7659047921)
in the four Pratt failure keys. It is layered on the
[opt-in Go expectations profile](upstream-v0.18-exporter-go-expectations.md).
The required and raw census sources, instruction calls, and native checks
remain unchanged.

The [build-only patch](../infra/tooling/exporter-v018-pratt-cargo.patch) opts in
at the tested calls, not after an error. The wrapper fixes the candidate Go
executable. The [adapter](../infra/tooling/pratt-cargo-adapter.py) verifies
command, executable identity, exact operand names and order, and source
hashes before running Go. The original schema, selector and any context stay
separate; only the checked bridge and provider inputs are consolidated into
the [named meet](upstream-v0.18-pratt-context-operands.md). The actual Cargo
native Tables bytes and authored partial Tables remain the inputs to that
meet, not captured full-policy output. Staging uses a temporary file in the
owned probe directory and invokes one candidate export, with no fallback.

The 15 successful calls must match the independent whole-policy digest.
The 22 negative calls require exit 1, empty stdout and the exact missing
field. Setup or unexpected evaluation returns 125 instead. Guard tests
exercise all 37 exact tuples and reject the reviewed tool, wrong operation,
wrong order, extra operand, changed selector or context, and altered Tables
bytes. All wholly materialized routes (including the 47 eval/export
omission pairs) and the raw whole-Body omission remain unstaged.

```sh
nix build --offline --no-link --no-substitute --max-jobs 1 --cores 2 \
  --option sandbox true --option sandbox-fallback false --option builders '' \
  --option timeout 1800 ./infra/tooling#cue-v018-candidate-exporter-pratt-adapter
```

Both complete Cargo profiles must retain exit 101. The report is admitted
only if the four Pratt keys pass and every other outcome and panic site is
unchanged from the prior profile. The remaining 32 instruction failures
are not qualified by this adapter. Go CUE v0.16.1 remains required.
