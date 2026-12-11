# #401: Exporter semantic differences in sandbox

The opt-in `cue-v018-candidate-exporter-semantic-drift` compares the two Go
pins and the unchanged native exporter. It checks each role against written
expectations. This is not a vote between tools and does not replace any of the
[required exporter assertions](upstream-v0.18-exporter-suite-survey.md).

## Readiness

The [existing 53-recipe matrix](upstream-v0.18-container-readiness-matrix.md)
replays 340 processes per role (1,020 total), with the original independent
expected trees, disjunct orders, file orders, and two filename layouts. Its
historical host entry point still checks the recorded executable hashes and
requires an isolated network namespace. The new sandbox entry point binds
all three tool roles through the flake and reuses the same recipes. The
historical and refactored host entry points produce identical tables.

- L04, L05, L08, W07, R01 and R02: reviewed and native export a complete
  value; candidate reports incompleteness.
- S01, S02, W04 and W06: reviewed and native report incompleteness; candidate
  exports a complete value.
- The other rows retain their classifications, including conflicts. Native
  limits and unsupported syntax remain separate from Go observations.

The ten changes are not diagnostic wording or JSON order. Required native
readiness behavior remains unchanged. The separate [typed native replay](upstream-v0.18-exporter-typed-drift.md)
uses the same recipes to verify the Rust API variants and successful CLI bytes.

## Lexical admission

The [scalar-default test](../bootstrap/spec-export/tests/scalar_defaults.rs)
supplies the exact two-file recipes and independent expected values. Run Go
`export` and `eval` plus the native exporter (which has no `eval` operation),
in both operand orders. The 30-call report distinguishes these cases:

| Expression or source | Reviewed Go | Candidate Go | Native exporter |
| --- | --- | --- | --- |
| `{v:(_\|*1)}` | Both commands exit 1: `illegal token '_\|'; expected '_':` | Both succeed with `v: 1` | Exit 2: `unsupported: value reference or type` |
| `{v:(_ \| *1)}` | `v: 1` | `v: 1` | `v: 1` |
| `{v:"_\|"}` with the fixture's trailing comment | String `_\|` | String `_\|` | String `_\|` |

The spaced and quoted/commented cases check complete typed results. Both
refusal categories require empty stdout and are not treated as the same
rejection phase. Candidate success on the adjacent spelling is not evidence
that native should admit it, or that the required reviewed assertion can be
changed without an explicit decision.

## Reproduce

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-exporter-semantic-drift
```

The [runner](../infra/tooling/replay-exporter-semantic-drift.py) checks the
pinned Rust test source hashes. On x86-64 Linux, the strict offline build and
forced rebuild reproduce the isolated host reports byte for byte:

| Report | SHA-256 |
| --- | --- |
| `readiness.tsv` | `b2c080ea9da361ed1fe066d02087cb078f9ca6158c23ff164c2dd0046a205f05` |
| `lexical.json` | `91b356b0d3103f65b0919d392f5472b1d3ea6ccb652ee5d0c32779e5e7d8184f` |

The shared output NAR hash is `sha256-SHi0P1Hh1HX3jFMNWH5FgfeIHW6O720fLVUIBVyy3b0=`.
No Cargo, upstream harness, observer, or private trace runs here. This check
supplies no build inputs and does not change the pin or conformance baseline.
