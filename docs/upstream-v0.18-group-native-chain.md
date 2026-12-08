# #401: Native Operand Cases source effects

`cue-v018-candidate-instruction-group-native-replay` covers the source effects in
[`both_source_owners_reach_whole_native_and_same_source_full_go_policies`](../bootstrap/spec-export/tests/instruction_operand_cases_native.rs).
It uses that Cargo consumer's order, rather than the canonical Nix verifier
or the [selected Go Group](upstream-v0.18-owner-selection.md) route.

For each source pair, native Right produces its whole 23-byte object. The
actual bytes go into R's sole-root companion; R's whole native result in
turn goes into Group's companion. Group is then constructed in both source
orders and must produce identical bytes. Every stage checks an independent
whole object; expectations never enter the native adapters. The replay uses
CLI calls for the native source profiles and does not claim a fresh check of
the original Rust library API against the CLI.

| Source pair | Group and Runtime left wrappers | Group and Runtime right wrappers |
| --- | --- | --- |
| Original | `left` | `right` |
| Group's left literal changed to `right` | `right` | `right` |
| R's live Right reference replaced by literal `left` | `left` | `left` |

Each Go pin imports the unchanged native Group output and compares its
complete policy to the policy from the same raw owners, in both orders.
Only Group changes between raw and placed lanes; the original Right source
and the same live R, including its mutation, remain in both. Binary Tables
is freshly exported and reimported for each policy. The ten gates use the
original bridge and the same provider bytes as the corresponding full call.

Every successful full call compares all eight complete Group cases and both
Runtime operand wrappers with independent expectations. Normalizing only
those checked changes must recover the reviewed whole-policy digest. All 13
unstaged candidate full calls refuse at alias closedness. The separate staged
calls replace only the full bridge and match the reviewed values, including
the unaffected siblings. This does not qualify the full Cargo suite or a new
compiler, constructor, or runtime route.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-group-native-replay
```

The [driver](../infra/tooling/replay-instruction-group-native.py) records
172 reviewed and 185 candidate Go calls, plus twelve native calls. Report
SHA-256: `60ed2a9645d8837bd304f302ea685dd7d9b2aa7122a350f725ad514a4f5c7a8e`.
The production pin, required exporter suite, conformance baseline and private
trace remain unchanged.
