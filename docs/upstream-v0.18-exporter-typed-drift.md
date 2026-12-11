# #401: Typed native exporter controls

`cue-v018-candidate-exporter-typed-drift` runs the existing
[readiness recipes](upstream-v0.18-container-readiness-matrix.md) through the
unchanged Rust `export(first, second)` API. The API and CLI replays share the
same source-pair generator, including the exact spelling and both disjunct
orders. For each source pair the API runs forward, reverse, and forward
again. The native CLI runs both file orders under both original filename
layouts. Successful calls must match the authored whole JSON with exact
numbers and types; CLI stdout must also match the API's bytes.

The [API wrapper](../infra/tooling/exporter-typed-api-probe.rs) returns exit 3
only for a returned Rust `Error`; no `Display` text is used to classify that
error. The [driver](../infra/tooling/replay-exporter-typed-drift.py) checks the
exact variant and payload, exit status, and empty stdout. The CLI has a
separate exit 2 and display diagnostic contract. A setup failure, panic,
conflict, or resource limit cannot satisfy an incomplete expectation.

For the ten proposed readiness divergences, native succeeds on L04/L05/L08,
W07 and R01/R02, and returns `Error::Incomplete` on S01/S02 and W04/W06.
The replay also retains conflict, output depth, copied-string and unsupported
syntax controls. Separate lexical calls check `Unsupported("value reference or type")`
for both `{v:(_|*1)}` and `{v:_}`. The spaced alternative and the quoted and
commented spelling still produce complete values.

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-exporter-typed-drift
```

The report contains 267 API and 348 CLI observations (SHA-256
`02ebcaeec23d0e21639335574e9babe2f51ce240b79ba1d6c0f5fd54ca105615`).
Extracting the shared recipe generator leaves the paired Go replay's TSV
and lexical JSON reports byte-identical. This is a standalone native replay,
not a run of Cargo's exporter suite with the candidate tool.
The [paired Go replay](upstream-v0.18-exporter-semantic-drift.md) owns the
reviewed and candidate outcomes; the native replay takes neither Go tool as
an input. The proposal still needs separate approval before changing any
assertion, adapter, or required oracle.
