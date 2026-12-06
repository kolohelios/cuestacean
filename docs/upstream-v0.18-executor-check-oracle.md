# #401: Normal executor checks with the candidate Go oracle

The existing [candidate executor](upstream-v0.18-candidate-executor.md)
already uses the fixed v0.18.0 instruction-meet export bundle, but its normal
Cargo suite still gets the reviewed v0.16.1 executable. The opt-in
`packages.x86_64-linux.cue-v018-candidate-executor-check-oracle` changes that
one live check input. It does not change the installed CLI route or any
required check, bundle, seed, source, or research provider.

[`executor-check-oracle.nix`](../infra/tooling/nix/executor-check-oracle.nix)
requires exactly one occurrence of the reviewed CUE package in
`nativeCheckInputs` and replaces it in place. Compare the two rendered
derivations after the single direct input edge and check input replacement
and removing the output identities: all other fields must agree. The
construction bundle and joined seed are distinct from this live test tool.
The reviewed bundle remains an independent comparison input of the fixed
candidate bundle; neither the test swap nor an equal installed closure makes
the total build graph Go-free.

The opt-in check retains the original regeneration, formatting, Clippy,
feature checks, no-default-feature library suite and default Cargo hook.
`bootstrap_closure` still exercises the [twelve direct live Go calls](upstream-v0.18-executor-oracle-survey.md#normal-executor-all-direct-public-cli-cases-replayed).
Do not reroute `bootstrap-research`, the public observer, or the private trace
through this package. The [full exporter suite](upstream-v0.18-exporter-suite-survey.md)
is distinct and still fails with the candidate.

## Linux sandbox result

The candidate live-oracle derivation
`cz3sabdlmsjxrjlq6x88zlf4wr2jw0w0` completed a strict offline sandbox build.
The default Cargo hook ran all three `bootstrap_closure` tests successfully.
All ten installed binaries match the existing candidate executor byte for
byte. Both output trees have NAR hash
`sha256-TOcsjvUCEVHF7HWsCd4HBzm55ncb+hPz7q4rLQlTIbA=`. Their non-root installed
closures match and contain neither pin's executable, source, or vendor tree.
The installed `cuestacean` still exports `a: 2 + 3` as `{"a":5}` with PATH
unusable. These are test-tool and installed-output results, not an assertion
that the exporter suite, research, or the production pin is qualified.
