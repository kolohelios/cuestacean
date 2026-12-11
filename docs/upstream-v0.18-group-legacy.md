# #401: Historical inline Group comparison

`cue-v018-candidate-instruction-group-legacy-replay` covers the live
comparisons in [`nine_sites_both_priorities_orders_complete_old_policies_and_selected_conflicts`](../bootstrap/spec-export/tests/instruction_operand_cases.rs).
It keeps the historical and current tuples separate. The historical one
inlines Module, Runtime and Group, but still loads the original raw Right
and R owners. Unlike the [historical inline R route](upstream-v0.18-r-legacy-masks.md),
it must still run the standalone Right and R gates. Only the current tuple
runs the separate Group and Runtime gates.

The historical bridge is checked byte for byte against `old_bridge()`
compiled from the fixed Rust test. The candidate's historical stage closes
the existing aliases and cases records and projects the Binary alias
embedding; it never loads the current bridge in its place. Both stages
change only the candidate full-export bridge operand. Neither changes a
provider gate, replaces an unresolved owner with selected DATA, or alters
operand order.

Each route compares the 13 masks (nine single sites, zero, all sites, 341,
and 170) and the five distinct selector/context cases. Both Right priorities
and both argv orders yield 72 complete comparisons per route per pin, plus
four historical baselines. The three named selectors retain their original
bytes; the two mixed cursor contexts independently choose `lastRule` /
`nextRule` or `firstRule` / `previousRule`.

Each successful export checks all nine complete wrappers and both Module
cursors. Resetting only those checked observations after export recovers the
recorded canonical policy digest, so a change in an unrelated field cannot
pass. Candidate raw full composition still refuses at alias closedness;
complete reviewed values are compared only with separately staged candidate
exports. This replay does not replace the later selected-Group DATA and
conflict assertions or establish historical extra-case parity. Separate
[natural-selector admission controls](upstream-v0.18-group-legacy-admission.md)
measure the two extra fields without expanding the positive mask matrix.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-group-legacy-replay
```

The [driver](../infra/tooling/replay-instruction-group-legacy.py) records
1,478 reviewed and 1,626 candidate calls, including exact ordered operand
basenames and input/status/stream receipts. The probe changes no required
checks, production pin, conformance baseline, or private trace route.
