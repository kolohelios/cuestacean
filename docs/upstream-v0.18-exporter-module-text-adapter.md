# #401: Opt-in Module Text export and inspection

`cue-v018-candidate-exporter-module-text-adapter` extends the
[Module cohort layer](upstream-v0.18-exporter-module-cohort-adapter.md)
with [20 scoped calls](https://github.com/kolohelios/cuestacean/issues/401#issuecomment-7831372154)
from the [Module Text replay](upstream-v0.18-module-text-cargo.md).
It adapts one test key in `instruction_module_text`:

- Twelve complete exports cross the three original contexts, both directions,
  and live Text or Go's import of actual native Text API output. All ten
  gates run before staging. The original Rust comparisons receive actual
  Go stdout and still check byte equality across placements and directions.
- Eight incomplete `eval` calls cross four omissions and both directions.
  The original six non-Module gates run before staging. Inspect the rendered
  public Module (not a preceding definition) for the exact present endpoint
  and abstract missing slot. Successful inspection is not export readiness.
- The fourteen ordinary missing-slot or malformed exports are not staged.
  They still stop at the original Text gate without JSON. Native production
  and recovery, per-call Go Binary export/import, and other callers are unchanged.

The [adapter](../infra/tooling/instruction-module-text-cargo-adapter.py) locks
role, action, input bytes, inventory, and order. It substitutes only the
full bridge and invokes the fixed candidate once. Complete exports require
independent header, footer, cursor and sum expectations and the whole-policy
digest after restoration. Both phases publish actual successful stdout;
setup and contract failures exit 125 without output.

Staged candidate inspection receipts rendered 112,683–116,143 bytes of
stdout, which exceeds the JSON-export cap. Only the eight admitted `eval`
calls receive a separate 128 KiB stdout cap. Timeout and output refusal
remain fail-closed; the export and diagnostic caps are unchanged.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false \
  ./infra/tooling#cue-v018-candidate-exporter-module-text-adapter
```

The diagnostic derivation requires exactly this key to clear in both
complete candidate profiles. It does not qualify the full candidate suite.
The required v0.16.1 pin, exporter suite, conformance baseline, and private
trace remain unchanged.
