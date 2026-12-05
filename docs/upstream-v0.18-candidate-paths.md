# #401 / #537: Candidate absolute and nested `cmd_filetypes` evidence

This opt-in [host probe](../infra/tooling/conformance/candidate_paths.py)
implements the path slice of the [adapter plan](upstream-v0.18-baseline-plan.md)
from [#537](https://github.com/kolohelios/cuestacean/pull/537), at Cuestacean
base `0e3a25df660f4aaeaf6e812918acbef183a8f747`. It reuses the fixed
[#532 inputs](upstream-v0.18-sandbox-pilot.md#inputs-and-failure-boundary),
including the historical native executable from
`0e627ec493966e56fc57420a5b7bbc0f4ae4a9e9`, **not** a CLI built from this checkout.
It is Linux-only (`x86_64-linux`, the pinned Go 1.26.10 binaries). Reviewed
Windows branches are guarded as source text only; there is no Windows evidence.
No runner, manifest, baseline, fixed pilot, ledger, or coverage report is
changed or fed by this probe. It grants **no new parity credit**.

## What runs

Each invocation gets its own fresh physical `work/`, empty parent `cue.mod/`,
and private home/cache. Preflight reuses the pilot's exact source NAR and
executable receipts and its `cmd_filetypes` archive, directive, assertion and
member guards. It also checks the reviewed manifest and fixed #532 inventory
receipt. Both original archives are Apache-2.0; all members are staged
unchanged from the specified source role, including both candidate module
files (`mod.test/test` and `mod.test/nested`, each language `v0.9.0`) and
`nested/x.cue`. Only post-copy rows add `somefile` from `somefile.cue` bytes.
Before launch the probe checks the exact physical cwd, empty marker and staged
file/directory tree, rejecting symlinks and byte drift. No shell, upstream
script, `cd`, `cp`, or registry runs. Fixture processes have empty `PATH`, no
stdin, a five-second timeout with process-group cleanup and a 1 MiB limit per
stream. This host isolation is not a Nix sandbox.

Each root row runs the reviewed Go and native controls on reviewed members,
then candidate Go and, if it matches, **the same native binary on the complete
candidate tree** (`nativeOnCandidate`). All reviewed Go rows exit 1 with empty
stdout and exact `cannot use absolute directory "PATH" as package path` stderr
plus LF. The diagnostic matches the actual argv element byte for byte before
reporting a symbolic path. `WORK` below means the fresh physical `work/` path.

| Reviewed v11 ID → report case | Operand from `work/` | Copy? | Candidate Go contract and drift |
| --- | --- | --- | --- |
| `reject-absolute-package` → `absolute-package` | `WORK/somepkg` | No | Exit 0, exact `export.golden`, empty stderr; behavior drift |
| `reject-absolute-package-slash` → `absolute-package-slash` | `WORK/somepkg/` | No | Same success with the trailing slash preserved as part of argv; behavior drift |
| `reject-absolute-extensionless` → `absolute-extensionless` | `WORK/somefile` | Yes | Exit 1, empty stdout, `./somefile is a file and not a package directory` plus LF; diagnostic/classification drift |

Both Go successes must also match strict JSON against the independent value
`{"a": 5}`. Native refuses all three operands on **both** source trees with
exit 1, empty stdout and exactly
`cuestacean: input must be an explicit .cue/.json file or - for stdin` plus LF.
These are `unsupported` at input admission, not package-load or
file-as-package results. The fixed pilot's relative, typed, bare-lookup and
other filetypes rows retain their own contracts; they are not replayed or
replaced here.

### Native setup and candidate-only nested observations

`native-in-module-setup` runs `export ./somepkg` from `work/` using the full
post-copy candidate tree, just as staged for the nested observations. It
requires exit 0, empty stderr, and strict JSON matching `{"a": 5}` independently
of Go and its golden. This proves the same target loads natively from its own
module; `setup-pass` is not a new upstream assertion. Both this setup and
candidate Go's root `absolute-package` export must match before either nested
case can run. Each nested Go result must also match before its native
observation runs. Reviewed Go is `not-applicable` on the nested rows.

| Report case from physical `work/nested/` | Operand | Native on the candidate tree |
| --- | --- | --- |
| `nested-module-relative` | literal `./../somepkg` | `observed` at module admission: `cuestacean: target outside module: WORK/somepkg` |
| `nested-module-absolute` | physical `WORK/somepkg`, no trailing slash | `observed` at input admission: the exact absolute-operand refusal above, **not** an outside-module result |

All four nested results exit 1 with empty stdout and LF-terminated stderr.
Candidate Go reports exactly `cannot determine import path for "./../somepkg" (dir outside of root)`
for both argv forms. The native relative diagnostic must name the actual physical
`WORK/somepkg` before the receipt can substitute its symbolic name. A missed
control, setup error, timeout, abnormal exit, or other output is a failure,
never a qualifying observation.

## Receipts and reproduction

With the exact #532 assets already realized, use the locked Python from the
repository root. No build, fetch or upstream harness is needed:

```sh
py=/nix/store/kp6p38x6zb21n7gdlnp9nsm2aagq7sg2-python3-3.13.17/bin/python3
dir=$(pwd -P)/infra/tooling/conformance
env -u NIX_CONFIG NIX_REMOTE=dummy:// NIX_CONF_DIR=/nonexistent \
  NIX_USER_CONF_FILES=/dev/null "$py" -I -B "$dir/test_candidate_paths.py"
env -u NIX_CONFIG NIX_REMOTE=dummy:// NIX_CONF_DIR=/nonexistent \
  NIX_USER_CONF_FILES=/dev/null "$py" -I -B "$dir/candidate_paths.py" >candidate-paths.json
```

Use a scratch destination for the JSON, not a tracked baseline. The probe takes
no tool/source overrides. It emits no JSON on preflight failure; a live
contract failure produces a nonzero exit and a report without raw unmatched
output. Format v1 labels results by tool **and** source and records the exact
input receipts, archive/directive hashes, symbolic argv, cwd, copy state,
member hashes, and matching exit/stream receipts.

Nine [focused tests](../infra/tooling/conformance/test_candidate_paths.py) passed,
including fixed-asset negatives for role swaps and archive drift, and process
and staging negatives for changed module/copy/cwd, extra or symlinked members,
lost slash, wrong target, malformed or duplicate-key JSON, dirty streams,
blocked controls and timeouts. Two live runs (17 fixture invocations each)
exited 0 with empty stderr from distinct physical cwd and temporary parents
(one via a symlink). The JSON compared byte for byte:

| Receipt | SHA-256 |
| --- | --- |
| `candidate-paths.json` (v1, both runs) | `cc791cc2bed227198e5e0359ece414b9cf977511f1013994abe1e79adcaee0c2` |
| Candidate Go directory stdout (both operands), exact archived `export.golden` | `a28d3b617d5c57c761c1fad5f6e0700ad57b0997e2f7a9da1af5b73a199f70aa` |
| Native setup stdout, `{"a":5}` plus LF | `55a9287e4ba54f2385b7765262fcfbd42bb11c377bde63756f7321e3b60e6d09` |

A read-only comparison with the realized #532 `pilot-v11.json` (SHA-256
`d4fd78df7587d0d3ec6ebba5a154f1b2cafebe8e82fa460c00a037da04db1c6d`)
matched the input receipts, the five replayed rows' argv, copy state and
archive/directive/member hashes, and the source roles, outcomes, exit status,
stdout emptiness and diagnostic of all 13 corresponding live results. The
reviewed nested results stayed `not-applicable`. The old pilot and ledgers
were not rerun. The new results are the three independent candidate-tree
native refusals and the native setup positive, not additional parity passes.

## Decisions still open

- #368 must decide the disposition of the two root success changes and the
  changed file-as-package diagnostic. Any native credit requires separate
  reviewed native admission expectations and paired evidence: real directory
  loads, and classification of the file as not a package after input admission.
- Keep the relative nested rejection as an observation. Do not credit the
  nested absolute form as a module-boundary check unless native first admits
  that operand form and verifies the actual module and target independently.
- Windows and other unmeasured platforms are out of scope. No coverage,
  adapter, baseline or pin promotion follows. The literal/resolve dispositions
  and [remaining #401 upgrade gates](upstream-v0.18-review.md#staged-upgrade-gates-not-run)
  are separate. No fresh sandbox validation or full preflight ran for this
  host-only evidence.
