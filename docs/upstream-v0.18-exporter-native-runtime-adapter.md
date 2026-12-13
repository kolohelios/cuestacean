# #401: Opt-in native Runtime full exports

`cue-v018-candidate-exporter-native-runtime-adapter` extends the
[native owner layer](upstream-v0.18-exporter-native-owner-adapter.md)
with [31 approved positive exports](https://github.com/kolohelios/cuestacean/issues/401#issuecomment-7678919176):

- **Source effects:** one forward live baseline, then the unchanged control
  and six source effects in both directions with live and fully placed owners.
  Both routes use the actual native Binary import. The fully placed route
  also imports actual R, Group, Runtime, and Right API results.
- **Preparation recovery:** one live forward and one fully placed reverse
  export after the original native limit and recovery assertions. The
  646-step refusal, 4096-step recovery, combined 65,537-byte refusal and
  CLI exit 2 with empty stdout stay in their original native phases.

The hash-locked build-only patch changes only the final dispatch after all
ten original gates. It keeps the producer order, including the package-first
Binary API and the Binary/Group/R Runtime companion. The
[adapter](../infra/tooling/instruction-native-runtime-cargo-adapter.py)
locks each role, effect, complete input tuple, and allowed order. It substitutes
only the full bridge, calls the fixed candidate once, and checks complete
Runtime and all eight Group cases. Restoring only those checked values must
recover the canonical whole-policy digest, including unaffected siblings.
It publishes actual child stdout on success; setup and contract failures
exit 125 with no JSON.

The [source-effect](upstream-v0.18-runtime-native.md) and
[preparation](upstream-v0.18-runtime-preparation.md) replays are unchanged,
including raw candidate alias-closedness refusals. No separate live Runtime,
historical, selected, or bypass caller is adapted by this layer.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false \
  ./infra/tooling#cue-v018-candidate-exporter-native-runtime-adapter
```

The diagnostic derivation requires exactly these two Cargo keys to clear in
both candidate profiles. It does not qualify the full candidate suite. The
required v0.16.1 pin, exporter suite, conformance baseline, and private trace
provider are unchanged.
