# #537: Candidate literal CLI adaptation proof

This opt-in host receipt implements only the evaluator-archive CLI slice of
[#537](https://github.com/kolohelios/cuestacean/pull/537). It reuses the realized
`x86_64-linux` inputs and immutable receipts from the
[#532 sandbox verifier](upstream-v0.18-sandbox-pilot.md). It does not replace
required v11 evidence, admit a candidate baseline, add language semantics, or
compare the upstream evaluator harness. The baseline, runner, pilot, ledger
and trace are unchanged. The absolute/nested package cases are out of scope.

## Original archives and roles

| Original archive (relative to the upstream source) | Retained IDs | Candidate-source result |
| --- | --- | --- |
| `cue/testdata/export/000.txtar` | `in.cue:export`, `in.cue:vet-concrete` | Go and native: JSON string `"hello"` plus LF; quiet vet |
| `cue/testdata/export/003.txtar` | `in.cue:export`, `in.cue:vet-concrete` | Go and native: JSON string `"hello\nworld"` plus LF; quiet vet |
| `cue/testdata/resolve/023_correct_error_messages.txtar` | `in.cue:vet-concrete` | **Held**: Go reaches the conflict; native refuses the inline `@test` before evaluation |

Each case runs the reviewed Go and native controls on **reviewed** members,
then candidate Go and `nativeOnCandidate` on **candidate** members. The native
executable is the same historical #532 Cuestacean package (base
`0e627ec493966e56fc57420a5b7bbc0f4ae4a9e9`) in both roles, not a build of the
checkout. The four literal rows retain the ledger's path and ID. Its historical
native literal results were on reviewed trees; the new receipt verifies the
candidate trees separately, even though each literal's `in.cue` is byte-identical
across sources. A matched literal row means only that the bounded CLI contract
was reproduced, not that an evaluator assertion was retained.

The guards pin the full archives and their exact member sets. Candidate
literals must have the exact UTF-8 exclusion preamble (including the LF) from
[#537](upstream-v0.18-baseline-plan.md#evaluator-archives-only-the-bounded-cli-adaptations),
while reviewed ones have zero preamble bytes. Resolve/023 keeps both original
archive layouts and every byte of the annotated candidate `in.cue`. All staged
members come from the pinned [Go CUE sources](upstream-v0.18-conformance-pilot.md#exact-inputs)
(Apache-2.0); preambles are metadata, and evaluator dumps are inert context,
not expected output. No fixture source is copied into this repository.

Export requires exit 0, empty stderr, strict typed JSON and the exact stdout
bytes above. `vet -c in.cue` must exit 0 with both streams empty for the
literals. For resolve/023 all four runs must exit 1 with empty stdout. Both Go
runs must emit the exact conflict with locations `./in.cue:1:4` and `:1:10`;
native on reviewed bytes must emit `cuestacean: conflicting value types`.
Native on candidate bytes must emit
`cuestacean: source byte 13: expected LF between file fields` (byte 13 is `@`).
Each diagnostic includes its final LF. That last result is `unsupported`, not
conflict coverage. The Go CLI result says nothing about the inline assertion's
error code, structured arguments or relative positions, or the old partial
evaluation mode. Every row is `evaluatorComparison: not-compared`. The lost
candidate conflict row remains with [#368](https://github.com/kolohelios/cuestacean/issues/368).

## Host-only reproduction

From the repository root, with the #532 inputs **already realized**:

```sh
python=/nix/store/kp6p38x6zb21n7gdlnp9nsm2aagq7sg2-python3-3.13.17/bin/python3
"$python" -I -B infra/tooling/conformance/candidate_literal.py > candidate-literal.json
"$python" -I -B infra/tooling/conformance/test_candidate_literal.py --live
```

The [helper](../infra/tooling/conformance/candidate_literal.py) checks fixed
receipt and baseline digests, pins the NARs, recomputes and checks the source
inventory, and verifies the executable paths and SHA-256 digests. Only the
local, offline Nix hash reader is used; nothing is realized. Historical rows
are bound by exact path/case/roles to the fixed v11 pilot and ledger before
any fixture is launched. CLI expectations are independent of those receipts.
The JSON records tool and source roles, archive and member digests, matched
exit/stream values, and the old ledger's separate dispositions. Missing inputs,
drift or an unexpected subprocess result fail without emitting a receipt.

The reused launcher gives every invocation a fresh physical `work/` with the
complete guarded member tree, a private home/cache, empty `PATH`, no registry,
closed input, a five-second timeout with process-group cleanup, and a 1 MiB
limit per stream. There are no upstream scripts or shell commands. Use a
physical temporary parent without an ambient `cue.mod`. These host controls
are **not** a Nix sandbox.

At introduction, the focused host tests checked the exact staged trees at
process launch, rejected fixture/provenance and exit/stream drift, and matched
the receipt byte-for-byte from distinct physical working and temporary roots:

```text
5253dd9a3f566ff0552a707efccd3eca9074a793e3cfe5819f446db0c65aa068  candidate-literal.json
```

No Nix build, preflight, or candidate pin approval follows from this receipt.
