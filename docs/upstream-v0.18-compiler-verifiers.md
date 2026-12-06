# #401: Scanner, unifier and Pratt compiler verifier replay

The opt-in compiler verifiers use the fixed [CUE v0.18.0 candidate](upstream-v0.18-candidate-cli.md)
for their independent comparisons. They consume the existing
[266-file candidate mixed bundle](upstream-v0.18-candidate-build.md#opt-in-instruction-meet-follow-up)
and the qualified [live policy verifiers](upstream-v0.18-policy-verifiers.md).
They do not feed either input into the native compilers or the six-binary seed.

| Opt-in package | Required check | Identical files | Shared NAR hash |
| --- | --- | ---: | --- |
| `cue-v018-candidate-scan-codegen` | `native-scan-codegen` | 60 | `sha256-nAD1PhYy/HZRZDv7EgR8dHY6n39KyyCfClUcDtXr//U=` |
| `cue-v018-candidate-unify-codegen` | `native-unify-codegen` | 70 | `sha256-J7XZl7h5BKmZ0+OUDRQhlkjXvz5NDV1vZhG2HlXp410=` |
| `cue-v018-candidate-pratt-codegen` | `native-pratt-codegen` | 65 | `sha256-8bhF9UEpD3wW/dOYuQFPE4mydLStcLcZ1rHKneSl/U8=` |

The Linux sandbox comparison covers the entire output trees, including the
original generated Rust expectations and native closure receipts. The scanner
check uses the candidate bundle for both its twice-generated Rust comparisons
(including the Unicode override) and the 27 production PROGRAMs regenerated
for its source-feature test derivative. That derivative still runs Cargo tests
and Clippy in both profiles with the same four feature sets. Its installed
output also matches the reviewed feature derivative byte for byte, with NAR
`sha256-bb3EENgr/bkPxDFuyMOmO+CnOj4k6sMMNvTj0lpPdk4=`.
The unifier and Pratt feature test derivatives are unchanged: they regenerate
from native policy DATA. The unifier still checks its alternate kernels and six
owner mutations; Pratt keeps the file/vet overlays, no-increment override and
its owner mutations. The candidate Pratt checks use the existing bounded closed
meet, not arbitrary raw-file parity.

## Derivation boundary

Compared with the required Linux checks at `20815847ec2f53b65b4a3b331228284a0b5f62cc`,
the rendered verifier scripts differ only in the bundle paths and appended
closure exclusions. The live policy verification input is switched in each
check. In the scanner feature derivative the only input substitution is the
bundle path in `postPatch`; the compiler, source, flags, and Cargo check phase
are unchanged. All three retain the reviewed full executor and seed. The
closure guards retain the reviewed bundle and exclude the candidate bundle and
both Go executable, source and vendor identities (outputs and derivations).
These exclusions apply to constructor closures, and to the unifier/Pratt
feature closures. The scanner feature derivative is verifier-only and is
expected to depend on the selected bundle.

No required check, runtime, oracle pin or conformance baseline is replaced.
This replay does not run the full exporter or research suite, qualify the
private trace, or settle the [remaining promotion gates](upstream-v0.18-qualification.md).
