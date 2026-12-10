# #401: Native Operand Cases source effects

`cue-v018-candidate-instruction-group-native-replay` covers the source effects in
[`both_source_owners_reach_whole_native_and_same_source_full_go_policies`](../bootstrap/spec-export/tests/instruction_operand_cases_native.rs).
It uses that Cargo consumer's order, rather than the canonical Nix verifier
or the [selected Go Group](upstream-v0.18-owner-selection.md) route.

For each source pair, the Rust `export` API produces Right's whole 23-byte
object. Those bytes go into R's sole-root companion; R's API output in turn
goes into Group's companion. Every API stage checks an independent whole
object and a byte-identical CLI result. Group's CLI also agrees in reverse
source order. Expectations and CLI results never enter the native adapters.

| Source pair | Group and Runtime left wrappers | Group and Runtime right wrappers |
| --- | --- | --- |
| Original | `left` | `right` |
| Group's left literal changed to `right` | `right` | `right` |
| R's live Right reference replaced by literal `left` | `left` | `left` |

Each Go pin imports the unchanged Group API output and compares its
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
172 reviewed and 185 candidate Go calls, twelve native CLI calls, and nine
API calls. The previous Go and CLI observation rows are unchanged. The
host and sandbox report SHA-256 is
`629d502a2621f3e88eb656eec9f30936d8c7c9dc74deacc4da666c6587ab3422`.
The production pin, required exporter suite, conformance baseline and private
trace remain unchanged.
