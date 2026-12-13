# #401: Opt-in Binary and Core import contexts

`cue-v018-candidate-exporter-import-contexts-adapter` extends the
[source-effect layer](upstream-v0.18-exporter-native-effects-adapter.md)
with [40 approved positive exports](https://github.com/kolohelios/cuestacean/issues/401#issuecomment-7662938419)
in two tests. The five original contexts are natural, left-twice, reverse
cursors, mixed last, and mixed first.

- **Binary Tables:** both directions run the native-produced import before
  the Go-produced import. The two actual JSON inputs and resulting CUE
  definitions stay distinct. The ten gates still start with Binary Tables.
- **Core Cases:** each context runs native forward, live forward, live
  reverse, then native reverse. The API result is used directly as
  `body.json`; the live source stays `body.cue`. Both retain the Go Binary
  import. The ten gates start with isolated Core; its shape is not a full
  operand.

The build-only patch preserves the original producer calls and dispatches
only at full composition. The
[adapter](../infra/tooling/instruction-import-contexts-cargo-adapter.py)
locks the fixed candidate executable, exact role, file bytes, and order.
It substitutes only the bridge and invokes Go once. Three independently
predicted values (the scoped `sum` field and First/Step opcodes) must match.
Restoring just those slots must recover the canonical whole-policy digest,
including the Binary selector, all Core cases, and unaffected siblings.
It returns actual successful child stdout; setup and contract failure exit
125 without JSON.

The [Binary replay](upstream-v0.18-binary-import.md) and
[Core replay](upstream-v0.18-core-import.md) are unchanged. Their raw
candidate exports still refuse at alias closedness. The held Core
nested-opcode test is not routed through this adapter. Its unchanged
assertion moves from 722:5 to 759:5 relative to the prior build-only layer;
no other panic location is remapped.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false \
  ./infra/tooling#cue-v018-candidate-exporter-import-contexts-adapter
```

The diagnostic derivation requires only the two approved Cargo keys to
clear in both complete candidate profiles. This does not qualify the full
candidate suite. The required Go pin, exporter suite, conformance baseline,
and private trace provider are unchanged.
