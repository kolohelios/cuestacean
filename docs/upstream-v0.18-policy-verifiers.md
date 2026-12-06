# #401: Independent native policy verifiers on candidate Go CUE

The reviewed v0.16.1 oracle and required verifiers stay in place. Replaying a
verifier with the fixed [v0.18.0 executable](upstream-v0.18-candidate-cli.md)
changes the live Go comparison, not the native DATA, compilers, or reviewed
bundle used as independent references. A successful candidate bundle does not
by itself qualify the source-level verifiers that consume the same policies.

## Five opt-in checks

Build `cue-v018-candidate-<policy>` from `infra/tooling` for any policy below.
Each reuses its required check's recipe. Only the live Go oracle and the
closure denylist differ: the candidate check excludes both Go pins, their
source derivations, and the candidate vendor inputs from native construction.
The original denylist remains in effect, including any forbidden native
verifier inputs. Rendering both recipes confirmed precisely those two
changes. Injecting each of the ten denied Go paths individually into each
candidate closure inventory stopped the rendered check before export. The
candidate is not a DATA producer or compiler input.

| Policy | Controls replayed with both pins |
| --- | --- |
| `ast-integer-policy` | Raw and native integer policy, its alternate, missing provider and committed AST Rust goldens. |
| `ast-lowering-policy` | Raw and assembled AST policy, missing owners, raw context, emitted Rust and distinct schema/typed rejections. |
| `meta-lowering-policy` | Raw and assembled meta policy, missing owners, live body mutation, text and next-rule contexts, materialized late-override negatives and typed rejections. |
| `scan-lowering-policy` | Missing owners, Unicode override and late-override rejection, four live owner mutations and independent complete Rust expectations, schema vs typed rejections. |
| `unify-lowering-policy` | Six missing owners, 41 missing slots, all three late-override negatives, six live owner mutations and independent complete Rust expectations, schema vs typed rejections. |

The strict offline Linux build plan contained only these five verifiers. Their
installed outputs had the same 101-file inventory as the reviewed checks:
76 files matched byte-for-byte, including all retained JSON, Rust, closure
receipts and typed errors. The 25 differences were confined to Go diagnostic
receipts. The candidate's Go diagnostics sometimes include different messages
or source locations. For example, the scan missing-flow case retains
`cases.program: incomplete value` and gains a schema location. The existing negative checks
still assert the original categories or rejection stages; the native typed
stderr is separately compared and is unchanged. None of these are edits to
the upstream conformance baseline.

## Pratt table and lowering checks: raw route blocked

On `933b99178d92cd6cf9ccf75ef9df6c344c142e0b` (`x86_64-linux`), both original
required `buildCommand`s ran successfully against v0.16.1. For each candidate
replay, replace only the one executable path assigned to `oracle`, not the
reviewed closure denylist. Use the evaluated derivation's Bash and stdenv in
a fresh physical scratch directory with a private home, empty inherited
environment and `NIX_REMOTE=dummy://`. These were host replays with realized
inputs, not new sandbox builds.

| Check | Reviewed derivation (relative to `/nix/store`) | Last successful candidate comparison |
| --- | --- | --- |
| `native-pratt-tables` | `lamn3ig8gqbbimm0d3vjgs7bk130q270-cuestacean-native-pratt-tables-verification.drv` | Standalone original table owner matched native table DATA (SHA-256 `025e97e6342c61d8a20f69a35d9bb15869b2690b243fee74cc49de3252f4001c`). |
| `native-pratt-lowering-policy` | `w8dp05whikqriai0b8c324641k07ldpj-cuestacean-native-pratt-lowering-policy-verification.drv` | Assembled native DATA matched the native package and the reviewed bundle (SHA-256 `39f72b603872cd912340738540edddaea7af240077fef8f0433a45907d22adf4`). |

Both candidate recipes then stopped with exit 1, empty stdout and an empty
`raw.json`, at the first export of the original schema, fragments, selector,
and all three owners. Stderr begins `aliases: field not allowed:` at the
fragments and schema, followed by `cases.add: 12 errors in empty disjunction:`
with `cases.add.field: field not allowed:`. This is the same raw
composition boundary as the [closedness diagnosis](upstream-v0.18-pratt-closedness.md).
There is no candidate evidence from these recipes for the subsequent override,
required-slot, mutation, or typed compiler controls.

The earlier [closed meet proof](upstream-v0.18-pratt-raw-proof.md) already
checks canonical and no-increment selections and its own controls. To move
these required verifiers, a follow-up would have to preserve their particular
raw-vs-materialized routes, table mutations and nine-slot checks, complete
policy and 47-slot checks, and independent Rust expectations. Do not replace
the failing raw export with captured canonical DATA. Neither Pratt verifier
was modified; the separate file/vet profile gate is unaffected.
