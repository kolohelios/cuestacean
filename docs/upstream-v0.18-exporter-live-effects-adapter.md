# #401: Opt-in live Runtime and Group Cargo adapters

This profile implements the [approved 21-call scope](https://github.com/kolohelios/cuestacean/issues/401#issuecomment-7660228726)
on top of the [Binary typed-boundary profile](upstream-v0.18-exporter-binary-typed-adapter.md).
Only the 13 full exports in the [live Runtime test](upstream-v0.18-runtime-live.md)
and the eight in the [live Group test](upstream-v0.18-group-live.md) are adapted.
The required suite and both original standalone replays are unchanged.

The [build-only patch](../infra/tooling/exporter-v018-live-effects-cargo.patch)
keeps the different ten-gate sequences and both full argv orders. It leaves
standalone repeats and renames unstaged. Each test still obtains its Binary
provider by live Go export and import, including the changed Runtime method
source in each order. No selected DATA replaces a raw owner.

The [adapter](../infra/tooling/instruction-live-effects-cargo-adapter.py) binds
the fixed candidate executable and requires the exact argument list and
provider bytes. It admits only the reviewed combinations, not a Cartesian
product of the mutations. It stages one bridge in the owned directory,
executes one export, and returns the original stdout only after checking
the independently predicted Runtime or Group tree and the whole unaffected
policy. A setup or evaluation mismatch exits 125. The separate guard checks
exercise all 21 calls and reject wrong roles, action, missing/extra operands,
changed context, and combined Runtime and Binary mutations.

```sh
nix build --offline --no-link --no-substitute --max-jobs 1 --cores 2 \
  --option sandbox true --option sandbox-fallback false --option builders '' \
  --option timeout 1800 ./infra/tooling#cue-v018-candidate-exporter-live-effects-adapter
```

Both complete Cargo profiles must still exit 101. Only the two approved keys
may change from failure to success. All other outcomes and panic sites must
match the preceding census. No bypass, historical or Core wiring was added.
Go CUE v0.16.1 remains required.
