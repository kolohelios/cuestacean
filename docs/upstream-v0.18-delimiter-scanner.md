# #401: Opt-in v0.18 delimiter scanner round trip

`cue-v018-candidate-delimiter-scanner-round-trip` is a flake package, not a
required check or a seed input. It runs the [existing independent verifier](native-scanner-program-plan.md#demand-prototype-test-only)
with the [fixed Go CUE v0.18.0 CLI](upstream-v0.18-candidate-cli.md) at upstream
commit `81b90d2963ed1d60b99306e45507fe6d73f37bb5`. The required
`delimiter-scanner-round-trip` still uses pinned Go CUE v0.16.1. No language
override, expected-result update or fallback is used.

Both routes compare the five unchanged raw schema/PROGRAM pairs (group-open,
list-open, list-close, record-open and record-close) against native production
JSON and the independent native probe. The verifier retains repeated native
export and Rust generation, whole JSON comparison, Go-fed Rust comparison,
the five committed Rust goldens and the `[40]` → `[41]` mutation. Both run the
same independent cursor, flag, rejection and UTF-8 offset assertions against
fresh generated Rust and the interpreter in debug and release. The reversed
schema/PROGRAM arguments must still fail natively with empty stdout.

The candidate gate checks both the probe's recursive build closure and the
closure of all five production roots. It bars the CLI outputs, CLI derivations
and source outputs of both pins, plus the two source derivations and the
candidate vendor output and derivation. The scanner compiler is still barred
from both closures and the probe is still barred from the production closure.
These checks are verifier-side: neither Go pin, nor these receipts, feeds the
native PROGRAM producers.

## Offline planning receipt

From the repository root, with the locked inputs already available:

```bash
flake="path:$(pwd -P)?dir=infra/tooling"
opts=(--offline --option allow-import-from-derivation false
      --no-update-lock-file --no-write-lock-file)
name=cue-v018-candidate-delimiter-scanner-round-trip
for system in x86_64-linux aarch64-linux aarch64-darwin; do
  nix eval "${opts[@]}" --raw "$flake#packages.$system.$name.drvPath"
  printf '\n'
done
nix build "${opts[@]}" --dry-run --no-link --no-substitute \
  --option builders '' --option sandbox true --option sandbox-fallback false \
  "$flake#$name" "$flake#checks.x86_64-linux.delimiter-scanner-round-trip"
```

| System | Opt-in derivation basename | Unchanged required derivation basename |
| --- | --- | --- |
| `x86_64-linux` | `6fin8zhz08k627gs5fabg1hp8msm5g63-cue-v018-candidate-delimiter-scanner-round-trip-0.1.0.drv` | `9349pqyqyffrk9a5znzx72w00z3m5qz4-cuestacean-delimiter-scanner-round-trip-0.1.0.drv` |
| `aarch64-linux` | `dv5d5lcfgkkz0y51505vbrr83izjzp4f-cue-v018-candidate-delimiter-scanner-round-trip-0.1.0.drv` | `q0qszbdrphmgvsx840448qxwsjshf6wj-cuestacean-delimiter-scanner-round-trip-0.1.0.drv` |
| `aarch64-darwin` | `2s6ak0hmg73rmz3498n4h0g7w11gqxnb-cue-v018-candidate-delimiter-scanner-round-trip-0.1.0.drv` | `1al58lz8qizj307kg0r38cgpn193fixr-cuestacean-delimiter-scanner-round-trip-0.1.0.drv` |

Against `8821f1cdb4f4d5420713b15e5ee0065065366f4b`, every existing package,
devshell and check derivation was unchanged on all three systems except
`markdown-links` and `shell-quality`, which snapshot documentation and Nix
sources respectively. The `x86_64-linux` dry run listed only the new candidate
derivation, with no fetches or prerequisite builds. The strict offline
sandbox build produced the same output as the reviewed gate (recursive
SHA-256 `18m4y6rjnvpr0znpdjwbk23p28sgbdzb08q6rrsb0aw4knxw909i`).

## Focused host receipt (`x86_64-linux`)

The rendered `postPatch`, `checkPhase` and `installPhase` for both derivations
ran in separate scratch trees using their realized inputs and offline Cargo.
All five companions and the mutation passed; no v0.18 mismatch was observed.
In a separate paired export, all six raw Go JSON outputs were byte-identical,
with exit 0 and empty stderr on both pins. The installed Rust and closure
receipts also compared byte for byte across the host runs. SHA-256 of the
`LC_ALL=C sha256sum` manifest in filename order:

| Files | Manifest SHA-256 |
| --- | --- |
| Six raw Go JSON exports per pin | `dc3600ceb461f1658e973dcd549ac27799d9631ad3f5f86f9029cd62c7369250` |
| Six staged native JSON inputs per gate | `979b0b158823519e257b94a97026aeebf0bc1f6261e8e1cfd41b9f31560673b2` |
| Six formatted Rust files per gate | `5f179b7985f6dbc52bdcd3f0e9ffded6d27eb3a70e54a4d5622dcf7a0a647bcc` |

The native reversed-pair control exited 2, with empty stdout and
`unsupported: syntax outside export profile`. The existing focused native
scanner schema tests passed (including raw `else`, bounds and prefix lists,
dormant-schema rejection and distinct failure classes); the probe emitter
reproduced all six realized JSON outputs exactly. Injecting each denied path
into its respective closure list stopped the rendered candidate recipe before
staging the schema. A shim that refused `record-close` and a separate shim that
changed its JSON byte operand both stopped the gate before compiling that
fixture. No checks were relaxed to obtain parity.

These host controls are separate from the sandbox build. This slice does not
qualify other scanner PROGRAM families, change the production oracle or revise the
[#401 conformance dispositions](upstream-v0.18-qualification.md).
