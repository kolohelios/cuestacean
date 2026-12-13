# #401: Opt-in native Right Operand and Group full exports

`cue-v018-candidate-exporter-native-owner-adapter` extends the
[import-context layer](upstream-v0.18-exporter-import-contexts-adapter.md)
with [25 approved positive exports](https://github.com/kolohelios/cuestacean/issues/401#issuecomment-7678327578):

- **Right Operand:** 12 full exports for the original source, reversed Right
  preference, and changed outer R opcode. The original Right → R native API
  path and CLI checks stay in place. Only R changes between the live and placed
  routes; the placed bytes come from Go's import of the actual R API result.
  The adapter checks nine complete wrappers and the unaffected policy.
- **Group:** the original forward baseline and 12 full exports for the original
  source, changed Group Left, and changed live R. The original Right → R → Group
  API path and CLI checks stay in place. Both full routes retain the same live
  R; placed Group is an import of the actual Group API result. The adapter
  checks eight whole cases, both Runtime wrappers, and unaffected siblings.

Both tests run all ten original gates in their own order. Right Operand
prepares its Go Binary value once; Group re-exports and imports Binary per
policy. The [adapter](../infra/tooling/instruction-native-owner-cargo-adapter.py)
locks the exact role, file order and bytes and admits only the specified source
pairs. It stages only the full bridge, invokes the fixed candidate once, and
returns its actual stdout only after validating the complete policy. A setup
or contract mismatch exits 125 with no JSON.

The [R replay](upstream-v0.18-r-native.md) and
[Group replay](upstream-v0.18-group-native-chain.md) remain unchanged, including
raw alias-closedness refusals. Standalone and typed checks, bypasses, legacy
contexts, and the separate native Runtime tests are not adapted.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false \
  ./infra/tooling#cue-v018-candidate-exporter-native-owner-adapter
```

The diagnostic derivation requires exactly these two Cargo keys to clear in
both candidate profiles. It does not qualify the full candidate suite. The
required v0.16.1 pin, exporter suite, conformance baseline, and private trace
provider are unchanged.
