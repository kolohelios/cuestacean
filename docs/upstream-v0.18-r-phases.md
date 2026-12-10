# #401: Right Operand omissions, types, and shell fail-stop

`cue-v018-candidate-instruction-r-phases-replay` covers the later assertions
of [`isolated_four_leaf_omissions_types_real_backfill_and_consumer_fail_stop`](../bootstrap/spec-export/tests/instruction_right_operand.rs)
(ledger row 34). The [R backfill replay](upstream-v0.18-r-backfill.md) covers
the two separate bypass modes and the invalid Right provider controls.

The absent and empty operand and all four individual leaf omissions allow
isolated `eval`. Isolated export and the checked consumer reject each one
at its exact incomplete field in both orders, before Group or the complete
all-left context can fill the hole. Replacing any leaf with an integer
fails the type gate. The wrong container and extra member also fail isolated
`eval`. The constructed operand files and all-left context byte-match the
compiled Rust fixtures.

All three unknown opcode strings and the empty field pass the type-only
export gate. Reviewed and staged candidate full exports fail under the
same enclosing `#InstructionLowering.cases.binaryRuntime: 9 errors in empty disjunction:`
heading. This is not an exact leaf diagnostic. The 129-byte field succeeds
in both lanes at all nine wrapper sites, with the rest of the complete
policy unchanged. No typed compiler is invoked. All twelve unstaged
candidate full exports refuse at alias closedness; only the full bridge
is substituted in the staged calls.

The original shell runs separately after each complete all-left setup. It
keeps its own operand order and uses the original bridge. An empty shell
argument omits the operand; a nonempty argument loads the empty R definition.
Both cases exit 1, 17, and 17 in normal, conditional, and disjunction modes.
None of these negative shell calls emits JSON or reaches the full-export
marker. Restoring the original live provider reaches the marker on both
pins; only the reviewed shell exports the complete policy. The candidate
still refuses at raw alias closedness. Its preparation uses a separately
staged whole-value check, not a successful raw full export.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-r-phases-replay
```

The [driver](../infra/tooling/replay-instruction-r-phases.py) records
204 reviewed and 216 candidate direct calls plus fourteen shell invocations.
Report SHA-256: `f6a3ae1add1b0487e8f2a2704d7938e593d92b92bc157f3dcf63fb9716d5d473`.
This is not a raw candidate Cargo pass. The production pin, required
exporter suite, conformance baseline, and private trace are unchanged.
