# Go CUE v0.18.0 conformance pilot

This [#401](https://github.com/kolohelios/cuestacean/issues/401) pilot compares
three already-adapted rejections with the existing packaged Cuestacean at
`0e627ec493966e56fc57420a5b7bbc0f4ae4a9e9`, the required Go CUE v0.16.1 and the
isolated Go CUE v0.18.0 candidate. It does not change the pin, assertions or
baseline of the [required runner](upstream-conformance.md). It is not an upgrade
verdict or new conformance credit.

## Exact inputs

The pilot uses already-realized `x86_64-linux` outputs. The two Go CLI derivations
reference the source derivations that produce the respective roots below; both
CLIs were selected by read-only evaluation at the base with the locked Nixpkgs
`ac588ef1c914865dad517b337ea0eb9694a4021c`. The native package is the `cuestacean`
output selected at that same base. The pilot checks both full-tree NAR hashes and
all three executable SHA-256 digests before staging fixtures. The JSON report
includes the exact executable paths, source roots, hashes and source pins.

| Role | CLI derivation | Fixture source root (under `/nix/store`) |
| --- | --- | --- |
| Native | `xzz1amz1d47fs43w48fgw5m1bswxqv3j-cuestacean.drv` | Uses the reviewed archive bytes |
| Reviewed | `cxgwbvkhgrz3jzy702jhqwm2ysxidi5b-cue-0.16.1.drv` | `f2wbig2h7zi6q39ynn7sakvp50m4j3i5-source` (`6d609d768f1686f9a3a2a20197cacdbb70e5c79d`) |
| Candidate | `7kcdn1rza8zrapmbq6n07yijcg37fja1-cue-v018-candidate-0.18.0.drv` | `7cbl1p0didfw4h2z2bk5lk1s09cmla2f-cue-81b90d2963ed1d60b99306e45507fe6d73f37bb5-source` (`81b90d2963ed1d60b99306e45507fe6d73f37bb5`) |

The candidate executable is
`/nix/store/23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue`.
Its [build receipt](upstream-v0.18-candidate-cli.md) records the fixed vendor
hash and why the version string alone does not identify the commit. The
candidate derivation references the fixed source, the vendor derivation
`9mnkk4mvd689vdgs1p0b6g8q7q4jv4ar-cue-v018-candidate-vendor.drv`, and Go 1.26.10.
Observed `cue version` output identifies the reviewed executable as `(devel)`
with language v0.16.1 and the candidate as v0.18.0 with language v0.18.0; both
report Go 1.26.10.

## Allowlist and observations

Both upstream archives are Apache-2.0; they stay in the pinned trees, not in
this repository. The pilot compares full archive bytes, then uses the reviewed
copy for all three CLIs. It stages every unchanged member, including the
`issue174` enclosing module (language v0.9.0), with the original typed argv.
No script, shell command from an archive, or upstream harness runs. Earlier
`vet_trailing` blocks are read-only; JSONL and other verbs are not exercised.

| Upstream archive under `cmd/cue/cmd/testdata/script` | Case | Native | Reviewed | Candidate |
| --- | --- | --- | --- | --- |
| [`issue174.txtar`](https://github.com/cue-lang/cue/blob/6d609d768f1686f9a3a2a20197cacdbb70e5c79d/cmd/cue/cmd/testdata/script/issue174.txtar) | `reject-missing-package-declaration` | Pass: byte-zero package admission diagnostic | Pass: exact `expect-stderr` | Pass: same exact `expect-stderr` |
| [`vet_trailing.txtar`](https://github.com/cue-lang/cue/blob/6d609d768f1686f9a3a2a20197cacdbb70e5c79d/cmd/cue/cmd/testdata/script/vet_trailing.txtar) | `vet-trailing-garbage` | Pass: trailing JSON at line 4 column 1 | Pass: invalid `h` after top-level value at `4:1` | Known diagnostic drift: file wrapper omitted |
| Same | `vet-trailing-mismatch` | Pass: trailing JSON at line 4 column 1 | Pass: invalid `{` after top-level value at `4:1` | Known diagnostic drift: file wrapper omitted |

All nine fixture invocations exited 1 with empty stdout. In the vet rows the
reviewed diagnostic begins `invalid JSON for file "<workdir>/<file>": `;
the candidate begins `invalid JSON: ` and retains the same token, category
and relative filename/position on the next line. The original upstream regex
accepts both forms. The pilot additionally checks the complete Go diagnostics
(only the reviewed staging prefix can vary) and recognizes just this exact
candidate text change. Neither row is evidence of semantic drift, schema
conflict, or support for vet aggregation. A candidate result outside these
contracts stays an unexpected mismatch; it is not assumed to be semantic drift.

## Reproduce without building

From the repository root with the exact cited assets already in the local
store:

```sh
python=/nix/store/kp6p38x6zb21n7gdlnp9nsm2aagq7sg2-python3-3.13.17/bin/python3
dir=infra/tooling/conformance
"$python" -I -B "$dir/test_runner.py" "$PWD/$dir/run.py"
"$python" -I -B "$dir/test_candidate_pilot.py"
"$python" -I -B "$dir/candidate_pilot.py"
```

The [pilot](../infra/tooling/conformance/candidate_pilot.py) accepts no fixture
or tool overrides and does not fetch or build missing assets. It uses the
runner's isolated temporary working directories, cleared environment, disabled
registry, no stdin, five-second timeout and 1 MiB per output file. This is a
host probe, not an OS sandbox. Preflight failures (missing or wrong inputs,
archive mismatch or failed adapter guard) exit nonzero with no JSON. Each case
reports launch/staging errors and abnormal exits as `error`, timeouts as
`timeout`, and unexpected process results as `mismatch`. Both control roles
must pass before the candidate runs. Exit zero permits only controls passing
and candidate results that match or show the exact named diagnostic drift;
it does not count drift as a pass or feed a baseline. The observed JSON was
identical across two runs (SHA-256
`a5a2a14f5aeabb7b284f9b5acc4fcfe121dcd369d64f2e81cbdef17d6bfb8a40`).

The focused runner tests passed. Running the base and current required adapter
on these same two archives produced identical rows matching the committed
baseline, including the unadapted remainder of `vet_trailing`.

Changed archives, positive cases, language-version changes, broader corpus
parity, construction and research gates were not tested. Neither the full
required Nix checks nor Shaka preflight were rerun for this pilot. The remaining
[upgrade gates](upstream-v0.18-review.md#staged-upgrade-gates-not-run) still apply.
