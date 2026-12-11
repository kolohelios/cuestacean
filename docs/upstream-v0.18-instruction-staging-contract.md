# #401: Instruction staging helper contract

`cue-v018-candidate-instruction-staging-contract` exercises the exact rendered
[staging helper](../infra/tooling/nix/instruction-verifier-oracle.nix) used by
opt-in instruction verifiers. It uses a recording Bash oracle double, not
Go CUE. NUL-delimited argv receipts check replacement at the original
bridge's position in forward `export`, reverse `export`, and `eval`, with
other arguments kept byte for byte. The original bridge is read from the
repository and the staged result must match the reviewed projection hash.

| Trial | Required outcome |
| --- | --- |
| Changed, oversized or missing source; occupied stage destination | Setup exit 125; no oracle call. Existing projection bytes are unchanged. |
| Unsupported command; absent, duplicate or differently named original operand; missing or empty stage | Setup exit 125; no oracle call or JSON. Matching source bytes under another name do not count as the designated operand. |
| Oracle double exits 0 | Pass through success and exact stdout. |
| Oracle double exits 1 | Pass through status 1. Its diagnostic must still be checked by the caller. |
| Oracle double exits 2, 124, 125 or 127 with a plausible semantic heading | Normalize to setup exit 125, not evaluation refusal. Record the reported status. |
| One designated bridge plus an extra operand | Extra operand reaches the oracle. The helper is not a full-tuple validator. |

There is at most one oracle invocation per trial. The synthetic status 124
is not a measured timeout. The double demonstrates process routing, not a
CUE result or tool identity check. Callers still own fixed executable roles,
complete tuple admission, phase and diagnostic checks, and the lifetime of
the staged file. This is not approval for new wiring or a shared historical
adapter. No existing verifier, required oracle or production pin changes.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-staging-contract
```

`phases.tsv` SHA-256:
`8d5fe97df3f9e144f210b92e0370278332a16d078029dfb26f35a9a24b729548`.
