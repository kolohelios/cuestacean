# #401: Opt-in Binary and Core source-effect exports

`cue-v018-candidate-exporter-native-effects-adapter` extends the
[Runtime and Group layer](upstream-v0.18-exporter-live-effects-adapter.md) with
[14 approved full-export calls](https://github.com/kolohelios/cuestacean/issues/401#issuecomment-7661192740)
in two Rust tests:

- **Binary Tables:** the source-key swap, one method change, and all-method
  affix change, each in both operand orders. The test still serializes the
  freshly exported native value and imports it with the pinned candidate Go.
  The unusual-key fixture stays standalone; malformed native sources still
  refuse before the unchanged-table recovery check.
- **Core Cases:** the Node, Field, Context, and V source changes. Forward
  composition receives the actual native API result as `body.json`; reverse
  composition receives the mutated `body.cue`, not native DATA. Both retain
  the actual Go Binary import. The isolated Core shape never enters the full
  composition.

The build-only Rust patch dispatches these calls only after their ten original
prerequisite gates and checks that execution reached full composition. The
[adapter](../infra/tooling/instruction-native-effects-cargo-adapter.py) binds the
candidate executable, exact operand names, order, and bytes. It substitutes
only the full-export bridge and invokes Go once. The independently predicted
Binary selector and aliases or 16 Core cases must match. Restoring only the
changed subtree must recover the whole canonical policy digest, including
unaffected siblings. The adapter publishes the actual child stdout only after
these checks; setup and contract failures exit 125 without JSON.

The [Binary Tables](upstream-v0.18-binary-effects.md) and
[Core Cases](upstream-v0.18-core-effects.md) standalone receipts remain
unchanged, including the raw alias-closedness refusals. The overlay does not
route the separate Core nested-opcode test. Its unchanged assertion moves
from line 689 to line 722 in the build-only copy; the census checks that exact
location without disregarding any other failure site.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false \
  ./infra/tooling#cue-v018-candidate-exporter-native-effects-adapter
```

The reconciler requires only the two approved keys to clear in both complete
candidate profiles. Success of this diagnostic derivation is not candidate
suite success. The reviewed v0.16.1 pin, required exporter suite, official
conformance baseline, and private trace provider are unchanged.
