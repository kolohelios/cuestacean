# #401: Complete instruction policy verifier on v0.18.0

Base `a51295808c051acc554b8f3e1da9ddf6ce1d74f2`, Linux x86-64. This
survey replays `checks.x86_64-linux.native-instruction-lowering-policy`,
not the native DATA constructor or either instruction bundle. Its required
derivation starts with `rp1m4gkg9s6m`. All source inputs, provider gates,
native tools and reviewed comparison artifacts stay fixed.

## Original route

Changing only the live `oracle=` assignment to the fixed Go CUE v0.18.0
executable reaches the canonical-consumer proof. The original provider gates
complete for the first Right recovery/backfill context. The first full export
then exits 1 with empty export output and the diagnostic
`#InstructionLowering.aliases.length: field not allowed:` at
`lowering-fragments.cue:60:27` and `schema.cue:111:12`. The recipe has already
written diagnostic and construction-check output to its own stdout; that is
not output from the failed Go export. The candidate did not reach the later
exact argv comparison, raw mutation, composition, or Rust checks. This is a
full-policy bridge failure, not a failure of the native DATA constructor.

## Replay method

Use the [paired rendered recipe procedure](upstream-v0.18-instruction-verifier-survey.md#reproduction-with-realized-inputs)
at the base above, selecting `native-instruction-lowering-policy` only. Keep
the independent reviewed bundle and all current constructor outputs. Execute
the rendered recipe with its pinned Bash and stdenv, fresh private home, no
inherited tool environment, and Linux network isolation. Keep shell tracing
separate from process stderr. Do not count the exit from a setup or staging
error as a Go semantic rejection. These host replays do not change any
required check or qualify a new sandbox gate.
