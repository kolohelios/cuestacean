# #401: Pratt native guard and recovery sequence

`cue-v018-candidate-pratt-guards-replay` covers
[`profiles_work_guard_setup_errors_and_recovery_do_not_fallback`](../bootstrap/spec-export/tests/pratt_policy.rs)
(exporter ledger row 37). The opt-in Rust probe links the existing native
exporter crate without changing its API, CLI, or work limits.

| Input | Native API | Native CLI |
| --- | --- | --- |
| Original Body with allowance 1 | `Error::Limit("evaluation steps")`; unchanged default allowance recovers the whole Body | No work-limit flag is used |
| Body, Add, and Tables combined into one source | `Error::Unsupported("comprehension document profile")` | Exit 2, no JSON |
| Add with `**{` in place of `*{` | `Error::Unsupported("one tagged choice required")` | Exit 2, no JSON |

The two unsupported-source operands match the compiled Rust constructions
byte for byte. Their API and CLI attempts use the same source pairs. The
work-limit error is a typed API result, not a process setup error.

In each lane the native controls precede the original natural, forward Go
policy with live Body, Add, and Tables. Reviewed Go succeeds. The raw
candidate refuses at alias closedness; the separately staged closed meet
recovers the independently expected whole policy. Both lanes then export
fresh Add from its original source through the native CLI and match the
whole independent tree. The canonical Body, Add, and full policy checks
are anchored to the respective compiled Rust expectations. The staged
call neither repairs a native refusal nor stands in for raw Go success.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-pratt-guards-replay
```

The [driver](../infra/tooling/replay-pratt-guards.py) records one reviewed
and two candidate Go calls, six native API probe processes, and six native
CLI calls. Report SHA-256:
`8c59d16da8b550a1b21ec2af89265c3848ea9aef3c502c02203b2f9036380b8f`.
This is not an unchanged candidate Cargo pass or a compiler check. The
production pin, required exporter suite, conformance baseline, and private
trace remain unchanged.
