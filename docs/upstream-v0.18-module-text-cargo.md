# #401: Module Text in the Cargo consumer

`cue-v018-candidate-instruction-module-text-replay` covers
[`standard_go_import_keeps_actual_overrides_live_and_requires_both_text_slots`](../bootstrap/spec-export/tests/instruction_module_text.rs).
It keeps the Cargo tuple separate from the
[Module Text Nix verifier](upstream-v0.18-instruction-module-verifier-survey.md#opt-in-text-and-controls-gates).
The Rust `export` API evaluates the original owner and selector, in that
order. Each Go pin imports the API's actual bytes. The paired native CLI
agrees byte for byte and repeats the original recovery after the Go checks.

In both operand orders, natural, left-twice and reverse contexts produce
byte-identical live and placed exports **within each working lane**. The
reviewed raw and candidate staged streams differ across pins, but the complete
values match. The driver checks the exact header plus newline, exact footer,
both cursor objects and the complete sum RHS wrapper. Resetting the checked
cursor and sum changes must recover the independent whole-policy digest.
The unstaged candidate refuses earlier at alias closedness. Only the full
candidate bridge is staged; the same live owners and all gates are retained.

The four omissions (absent, empty, header only, footer only) retain the
original difference between `eval` and `export`. Reviewed raw and staged
candidate whole `eval` succeed without Module export gates. In the public
module, a missing header retains an abstract concatenation and a missing
footer retains `string`; a present endpoint retains the complete authored
literal. Both ordinary exporters stop at the isolated Text gate, before
First, Step, Module or full export. Absent, empty and header-only stop at
`footer`; footer-only stops at `header`. These are incompleteness results,
not evidence that either omitted value backfills.

The integer header, boolean footer and extra field also stop at the Text
gate with exit 1 and empty stdout. The two pins reverse the type operands in
the integer and boolean diagnostics. The original two-file native recovery
returns the complete independent Text object unchanged.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-module-text-replay
```

The [driver](../infra/tooling/replay-instruction-module-text.py) records
361 reviewed and 381 candidate Go calls, two native CLI calls and one API
call. All 744 prior observations are unchanged. Report SHA-256:
`ff6b51039bcff3714098b5c1c931f9ad6ab2fad87e3c7ef1e8418fa6640fd9ff`.
The production pin, required exporter suite, conformance baseline and private
trace remain unchanged.
