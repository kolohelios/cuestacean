# #401: Binary Tables Go and native imports

`cue-v018-candidate-instruction-binary-import-replay` covers
[`raw_default_free_go_import_and_native_import_preserve_scoped_r_and_cursor_contexts`](../bootstrap/spec-export/tests/instruction_binary_tables.rs)
(exporter ledger row 12). One native API export and one standalone export
per Go pin produce the complete eleven-row Binary value. Both routes import
those actual JSON bytes without normalization. The native and Go JSON
bytes differ, and so do the resulting CUE definitions within each pin.
Each route retains its own import for the gates and the final policy.

| Context | `sum` right field | First | Step |
| --- | --- | --- | --- |
| Natural | `right` | `firstRule` | `nextRule` |
| Left twice | `left` | `firstRule` | `nextRule` |
| Reverse | `right` | `lastRule` | `previousRule` |
| Mixed last | `right` | `lastRule` | `nextRule` |
| Mixed first | `right` | `firstRule` | `previousRule` |

The original ten gates are unmodified. Only `sum` changes in the scoped
Right context; Runtime, the other Group cases, and the unary `negate`
alias stay unchanged. The four cursor states come from the live First and
Step owners, not refinements of a selected Module. For each context the
complete Go-produced and native-produced policies agree in both operand
orders and across the reviewed and staged candidate lanes. Restoring just
the three independently predicted slots checks every unaffected sibling
against the canonical policy digest.

All 20 unstaged v0.18.0 full exports refuse at alias closedness. Only the
candidate full-export bridge is substituted in the staged calls. This is
not an unchanged candidate Cargo pass or a claim that the two import
representations are byte-identical.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-instruction-binary-import-replay
```

The [driver](../infra/tooling/replay-instruction-binary-import.py) records
223 reviewed and 243 candidate Go calls and one native API call. Report
SHA-256: `5180eed7aebfefb8b71349af222cb4e9139c0e5627e2760638f2e766fe1ba6d3`.
The production pin, required exporter suite, conformance baseline, and
private trace are unchanged.
