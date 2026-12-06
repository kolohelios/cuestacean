# #401: v0.18 JSON diagnostic replay on original archives

This [optional host probe](../infra/tooling/conformance/candidate_diagnostics.py)
implements the eleven JSON filename-wrapper removals reviewed in
[#530](https://github.com/kolohelios/cuestacean/pull/530) at Cuestacean base
`3314f447be3e7b957cbdaaba3389cf28cf4b9fd8`. It uses the already-realized
[#532 Linux x86-64 inputs](upstream-v0.18-sandbox-pilot.md), including the fixed
Go 1.26.10 CLIs and the historical native binary from
`0e627ec493966e56fc57420a5b7bbc0f4ae4a9e9`, not a binary from this checkout.
It is not a candidate or required baseline and grants **no parity credit**.
Neither the old pilot nor its reconciliation is rerun, regenerated, or edited.

## Tool and source are separate

| Report lane | Executable | Original source archive | Result on this cohort |
| --- | --- | --- | --- |
| `reviewed` | Go v0.16.1 | Reviewed | 11 wrapped decoder rejections (`pass` of that role's contract) |
| `nativeOnReviewed` | Cuestacean | Reviewed | 10 decoder rejections (`pass` of the native contract), 1 `unsupported` |
| `candidate` | Go v0.18.0 | Candidate | 11 unwrapped decoder rejections (`known-diagnostic-drift`) |
| `nativeOnCandidate` | **Same** Cuestacean executable | **Candidate** | 10 `observed-rejection` at JSON decode, 1 `unsupported` at input admission |

Each lane must match before later lanes for that case can run; in particular,
no native candidate-source result is classified without a matching candidate
Go result. The `.jsonl` native control is an exact refusal, not a decoder pass.

All 44 invocations exited **1** with **empty stdout**. Reviewed Go stderr is
`invalid JSON for file "WORK/FILE": MESSAGE:\n    ./FILE:LINE:COL\n`;
candidate Go stderr is `invalid JSON: MESSAGE:\n    ./FILE:LINE:COL\n`.
`\n` denotes LF. The reviewed wrapper must name the actual staged absolute
file before the report substitutes `${WORK}${/}`; no other bytes are
normalized. Candidate Go must report the original relative filename and
exact token, category and offset, not any spelling allowed by the upstream
regex (including the alternative Go 1.27 columns). Native stderr is exactly
`cuestacean: MESSAGE\n`, using the native message column below on **both** source
trees. These are decoder errors, not vet schema conflicts, except the explicit
native operand-admission gap.

| Original archive (under `cmd/cue/cmd/testdata/script`) | Literal argv | Go message and position | Native message |
| --- | --- | --- | --- |
| `vet_trailing.txtar` | `vet schema.cue data-trailing-garbage.json` | `invalid character 'h' after top-level value` at `4:1` | `invalid JSON: trailing characters at line 4 column 1` |
| `vet_trailing.txtar` | `vet schema.cue data-trailing-mismatch.json` | `invalid character '{' after top-level value` at `4:1` | `invalid JSON: trailing characters at line 4 column 1` |
| `json_syntax_error.txtar` | `export x1.json` | `invalid character '"' after object key:value pair` at `4:3` | ``invalid JSON: expected `,` or `}` at line 4 column 3`` |
| `json_syntax_error.txtar` | `export x2.json` | `invalid character ':' after top-level value` at `1:6` | `invalid JSON: trailing characters at line 1 column 6` |
| `json_syntax_error.txtar` | `export x3.json` | `invalid character 'b' looking for beginning of value` at `1:1` | `invalid JSON: expected value at line 1 column 1` |
| `json_syntax_error.txtar` | `export x4.json` | `unexpected end of JSON input` at `1:1` | `invalid JSON: EOF while parsing a value at line 1 column 0` |
| `json_syntax_error.txtar` | `export x5.jsonl` | `invalid character ']' looking for beginning of value` at `8:12` | `input must be an explicit .cue/.json file or - for stdin` (`unsupported`) |
| `encoding_jsonl.txtar` | `export input-many.json` | `invalid character '{' after top-level value` at `2:1` | `invalid JSON: trailing characters at line 2 column 1` |
| `encoding_jsonl.txtar` | `export json: input-none.none` | `invalid character '{' after top-level value` at `2:1` | `invalid JSON: trailing characters at line 2 column 1` |
| `cmd_filetypes.txtar` | `export json: somefile.cue` (before copy) | `invalid character 'a' looking for beginning of value` at `1:1` | `invalid JSON: expected value at line 1 column 1` |
| `cmd_filetypes.txtar` | `export json: somefile` (after copy) | `invalid character 'a' looking for beginning of value` at `1:1` | `invalid JSON: expected value at line 1 column 1` |

`json:` is a separate argument. The typed, post-copy `somefile` is decoded as
JSON, not refused for lacking a suffix. It is not the separate absolute
extensionless package-path diagnostic. The two vet rows use byte-identical
archives and unchanged assertions. The old pilot stages the reviewed copy
for all three tools on those two rows; this probe stages each source role's
own copy, including the original schema and all data inputs. The other nine
rows have changed assertions. For `cmd_filetypes`, candidate staging retains
both original module files and `nested/x.cue`; it starts in the archive root,
not inside `nested`. Only the post-copy row adds `somefile`, using the exact
original `somefile.cue` bytes. No `cp`, shell, upstream script, or harness runs.
All upstream fixture bytes remain in their Apache-2.0 source trees.

## Guards and receipts

Preflight checks the locked executable identities and fixed inventory, pilot
and v11 reconciliation receipts, recomputes the inventory (both source NARs
and reviewed manifest, with offline Nix hashing in a dummy store), and reuses
the pilot and runner's fixture guards. It binds the exact eleven archived
cases to their historical argv, archive hashes, available directive and
operand hashes, copy state and ledger outcomes. Receipt data does not supply
expected stderr or select commands to execute.

Every launch uses a fresh physical `work/`, private home/cache and the exact
staged tree, with no ambient module. `PATH` is empty, the registry is disabled,
stdin is closed, each stream is limited to 1 MiB, and a five-second timeout
kills the process group. This is host isolation, not a Nix sandbox. No tool or
source override is accepted. Tool identity drift and preflight setup failure
are distinct errors with no JSON emitted. Live staging/launch failure,
`timeout`, `abnormal-exit`, and exact-contract `mismatch` are separate from
expected `unsupported`; they yield a nonzero exit and a report with dependent
lanes marked `not-run`, without raw unmatched streams. Format v1 records tool
and source roles, per-role archive/directive hashes, argv, cwd, copy state,
per-source staged member hashes and matched exit/stream evidence.

Reproduce from the repository root with the fixed assets already realized:

```sh
py=/nix/store/kp6p38x6zb21n7gdlnp9nsm2aagq7sg2-python3-3.13.17/bin/python3
dir=$(pwd -P)/infra/tooling/conformance
scratch=$(mktemp -d)
mkdir "$scratch/other" "$scratch/temps"
ln -s "$scratch/temps" "$scratch/temp-link"
"$py" -I -B "$dir/test_candidate_diagnostics.py"
"$py" -I -B "$dir/candidate_diagnostics.py" >"$scratch/first.json"
(cd "$scratch/other" && TMPDIR="$scratch/temp-link" \
  "$py" -I -B "$dir/candidate_diagnostics.py") >"$scratch/second.json"
cmp "$scratch/first.json" "$scratch/second.json"
sha256sum "$scratch/first.json" "$scratch/second.json"
```

Both live runs exited 0 with empty stderr and byte-identical JSON. The
[focused tests](../infra/tooling/conformance/test_candidate_diagnostics.py)
reject receipt, archive-role and tool drift; wrong argv, copy state, cwd and
member trees; wrong wrapper, path, filename, token, column, LF, exit or stream;
and conflation of decoder rejection, unsupported, setup and timeout. They
also verify control gating and timeout process-group cleanup.

| Receipt | SHA-256 |
| --- | --- |
| #532 `candidate-inventory.json` | `7ffafe0a0a31711ed819dc5f2d9537e375f9ad7afcda1704ca74324b00fcedf6` |
| #532 `pilot-v11.json` | `d4fd78df7587d0d3ec6ebba5a154f1b2cafebe8e82fa460c00a037da04db1c6d` |
| #532 `reconciliation-v11.json` | `48df1c47c53a28346bf7e3a1364cfe54dfddb04d91570e9bfd7694de23b1967f` |
| Optional replay (format v1, both runs) | `ff21f198265cac4aab1b35f002029e7904e9bec551a5d02c1c41b9642dff4ee6` |

The ordinary JSON success and golden remain separate evidence in the fixed
pilot. The JSONL/import and other vet blocks remain harness-only. Absolute
operands, Windows behavior, and resolve/023 are out of scope. The host replay
was not a build, sandbox run, or full preflight. No pin, runner, required check,
baseline, or coverage disposition changes here.

## Standalone strict-sandbox verifier

[`cue-v018-diagnostics-sandbox.nix`](../infra/tooling/nix/cue-v018-diagnostics-sandbox.nix)
is a separate opt-in derivation for the #543 receipt on `x86_64-linux`. It
uses the same eight exact #532 `.drv`/`out` dependencies as
[#542](upstream-v0.18-sandbox-pilot.md#standalone-540541-adapter-receipt-verifier):
locked Python and Nix, both source trees, both Go CLIs, the historical native
CLI, and the realized #532 receipt directory. Only the diagnostic helper,
its verifier and imports, and the reviewed manifest are staged. No #532
replay, upstream script, or #542 build is needed. Neither verifier is wired
into the flake or required checks.

The [verifier](../infra/tooling/conformance/diagnostics_sandbox.py) checks the
explicit input paths and physical receipt directory, and hashes the fixed v10
reconciliation. The unmodified #543 helper checks the three receipts in the
table above, authenticates the executable bytes, and recomputes the inventory
with both source NAR checks before launching any fixture. The reused #532
launcher runs the helper twice with separate physical working directories,
homes and temporary parents, closed stdin, no search path or registry, and
no Nix daemon, store database, or ambient Nix configuration. Nonzero exit,
stderr, timeout, or receipt drift fails the verifier. Both streams of report
stdout must match the expected SHA-256 above and each other byte for byte.
Only then does the verifier write `candidate-diagnostics.json` as its sole
output file. The report's `validation: "host-only"` field stays unchanged:
the verifier checks the historical bytes, not a rewritten report.

Use the [offline planning commands](upstream-v0.18-sandbox-pilot.md#offline-planning-and-coordinator-only-realization)
with `expr=./infra/tooling/nix/cue-v018-diagnostics-sandbox.nix`. Use strict
local sandboxing (`sandbox=true`, `sandbox-fallback=false`, empty
`sandbox-paths` and `extra-sandbox-paths`), no remote builders, no substitutes,
and no IFD. Stop if the dry run lists any other derivation to build or any
fetches. Only the coordinator removes `--dry-run` for the serialized build
and checks the sole output file against the table above. A reused output is not evidence of a
fresh sandbox run.

Offline no-IFD evaluation and dry-run listed only
`/nix/store/mml1ymdj17yvnayrhzmq4g9d73lgjybh-cue-v018-diagnostics-sandbox.drv`,
with output
`/nix/store/rz05977pg9xslhdmijpvxi7lqnnqay2d-cue-v018-diagnostics-sandbox`.
The direct derivation/output dependency map matched #542's, and #542 retained
its recorded derivation, output path and both JSON hashes. A host invocation
from the staged fileset matched the #543 receipt in both roots. Wrong Nixpkgs,
wrong receipt directory, and swapped source paths were rejected. A strict
offline Linux sandbox build at one local job and two cores built only the
verifier. Its sole JSON file matched the fixed #543 receipt byte for byte;
the reviewed baseline and pin remain unchanged.
