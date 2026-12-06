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

## Opt-in verifier

`packages.x86_64-linux.cue-v018-candidate-instruction-lowering-policy`
uses the fixed candidate oracle and the [checked instruction bridge](upstream-v0.18-instruction-cases.md)
only at full-policy export. That includes the canonical consumer, the provider
recovery and bypass probes, the raw source mutation loop, and the live
left-twice refinement. The ten provider checks still see the original bridge
and ordered inputs. No staged file is used for a provider-only, partial schema,
or typed negative. The canonical zero-argument boundary and independently
spelled exact argv expectation are retained; only the two expected full-export
calls name the different bridge operand.

The verifier still requires the original native constructors, reviewed bundle,
complete authored policy and Rust expectations, all raw and native mutation
routes, 47 required-slot controls, and separate schema and typed rejection
phases. The native construction denylist includes both Go executable/source
roles and the candidate vendor input. The required reviewed verifier and its
consumers keep their existing identities.

The strict Linux sandbox result has 2,239 of 2,251 files byte-identical,
including all Rust, JSON and native construction receipts. The two canonical
argv receipts name the staged bridge, and the executed recipe hash changes.
Five negative-control CUE imports re-export to their identical independently
expected values; four diagnostic receipts keep the same rejection headings
with different source locations. These receipts qualify this verifier only.
