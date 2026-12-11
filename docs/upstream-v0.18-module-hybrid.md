# #401: Module hybrid, malformed cohort, and shell recovery

`cue-v018-candidate-instruction-module-hybrid-replay` covers the tail of
[`exhaustive_shape_provider_phases_quad_gate_fail_stop_and_direct_hybrid_negative_control`](../bootstrap/spec-export/tests/instruction_module.rs).
The [Module backfill replay](upstream-v0.18-module-backfill.md) separately
checks the missing first opcode. This replay does not repeat the earlier
exhaustive shape rows or the unknown-opcode control.

The intentionally unsupported direct hybrid pairs changed Text, First and
Step with the original native-placed Module. The four type-only gates pass
on both pins, and an isolated Module export still returns the original whole
Module. This is neither a full-policy export nor a supported way to change
one member of a constructed cohort.

Rebuilding from the changed sources produces a complete fresh cohort with
both `different` text literals and the `lastRule` and `previousRule` cursors.
The actual forward live and reverse fully placed policies match the
independent complete expectation, including every non-Module sibling. The
Rust `export` API produces all four cohort values and the fresh Binary
input for each policy. The paired CLI matches those bytes. A separate
boolean First input materializes successfully through the API, but after
all four resulting artifacts are imported, Go stops at the First gate. Both pins require exit 1, empty
stdout, and a boolean/string conflict before Binary setup or full export.

The original shell resets to the complete placed cohort before replacing
one provider body with `{}`. On each pin all four omissions stop at their
own gate in `normal`, `conditional`, and `disjunction`: exit 1, 17, and 17,
with empty stdout and no `full-export-started` marker. With the cohort
restored, both shells reach the marker. The reviewed shell exports the
canonical policy; the unstaged candidate still refuses at alias closedness.
The separately staged preparation call verifies that same final tuple on the
candidate. It is not a successful unadapted shell run. No gate is staged.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-module-hybrid-replay
```

The [driver](../infra/tooling/replay-instruction-module-hybrid.py) records
120 reviewed and 127 candidate Go calls, 35 native CLI calls, 26 API calls,
and 26 shell controls. All prior direct and shell observations are unchanged.
Report SHA-256: `05fe15c59c6472fae1b7fe50dc081874fc420bfac4b5a8dfd407ba27bd39d2cf`.
The production pin, required exporter suite, conformance baseline, and
private trace remain unchanged.
