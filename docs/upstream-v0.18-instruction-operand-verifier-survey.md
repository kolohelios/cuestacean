# #401: Right Operand and Operand Cases verifier survey

At `8c4f22b83282db8699a3ac4ff27297bee4995d3c` (Linux x86-64), the required
`native-instruction-right-operand` and `native-instruction-operand-cases`
recipes passed on Go CUE v0.16.1. Replacing only their live Go executable
with the fixed v0.18.0 candidate stopped both at the first full export with
`#InstructionLowering.aliases.length: field not allowed:`. The isolated
provider gates had already run. This is separate from the
[Right Field leaf conflict](upstream-v0.18-instruction-right-conflict.md).

| Check | Reviewed derivation prefix | Candidate with the checked current bridge |
| --- | --- | --- |
| Operand Cases | `5gq6cqzny032` | Completed the full recipe with exit 0 and empty stderr. |
| Right Operand | `rqx2xqay0r78` | Completed the current-policy comparisons and stopped at the first legacy-policy export. |

The staged Operand Cases run preserves the complete native-vs-Go Group
materialization, the accepted raw and placed routes in both orders, the
scope and phase controls, and the original Rust and error checks. Only the
final `policy` export uses the staged bridge. The opt-in
`cue-v018-candidate-instruction-operand-cases` now runs these same checks in
sandbox, excluding both Go pins and their sources from construction. Of
147 retained files, 134 are byte-identical. Nine CUE imports re-export to
the same values, two raw JSON files differ only in member order, and two Go
diagnostic receipts differ. Rust and closure receipts are byte-identical.

In Right Operand, the checked bridge clears the first accepted-route failure.
All of that recipe's earlier accepted raw/placed mutation comparisons run,
then the natural selector reaches `policy legacy … reverse`. That comparison
intentionally reconstructs the old bridge and uses the old live operands.
Go exits 1 with empty export output and the same `aliases.length` diagnostic,
now pointing at `old-bridge.cue:35:27`. The checked current bridge was not
substituted into that lane. Changing the comparator to use the current route
on both sides would lose the historical control; a verifier must preserve
that independent legacy operand tuple or document a separately reviewed
migration. A [later host proof](upstream-v0.18-instruction-right-operand-legacy.md)
closes the reconstructed legacy bridge and preserves the measured comparison
without substituting the current owners. Its admission differences are
explicit; the legacy verifier is still unchanged.

## Replay method

Use the [paired rendered recipe procedure](upstream-v0.18-instruction-verifier-survey.md#reproduction-with-realized-inputs)
with the base above and the two check names in this note. The live Go choice
is the sole edit for the unchanged-bridge replay. For the staged replay,
load [`instruction-verifier-oracle.nix`](../infra/tooling/nix/instruction-verifier-oracle.nix)
after the original `bridge=` assignment and call `stage_instruction_bridge`.
Route Operand Cases' whole-policy `cue export` through `full_instruction`.
In Right Operand's forward and reverse full-export branches, use the adapter
only when `bridge` is the original current bridge (`originalBridge`); keep
the legacy `old-bridge.cue` invocation direct. Leave the isolated gates and
all other operands unchanged. Each replay used the derivation's pinned Bash
and stdenv, no inherited tool environment, a fresh private directory and
Linux network isolation. No required verifier or pin changed.
