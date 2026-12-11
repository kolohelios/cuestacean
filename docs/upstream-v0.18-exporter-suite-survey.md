# #401: Exporter suite diagnostic continuation

Base `0fcace0c58cef1704e3483f927a1bb0370f81879`, Linux x86-64. The
[original candidate swap](upstream-v0.18-container-readiness.md) stopped at
the first failing integration target. A separate sandbox diagnostic schedules
all existing targets in both debug and release, preserving every test and
still failing the candidate build if either profile fails. It is neither a
replacement for `native-spec-tests` nor a new required baseline.

## Results

| Lane | Profile | Cargo exit | Outcome |
| --- | --- | ---: | --- |
| Reviewed | Debug | 0 | All 38 targets: 192 passed, one ignored. |
| Reviewed | Release, combined run | Unreached exit marker | The outer 900-second Nix limit expired during release; eight target summaries were retained. This is a timeout, not a failed assertion or a pass. |
| Reviewed | Release, separate control | 0 | All 38 targets: the same test identities and outcomes as reviewed debug (192 passed, one ignored). |
| Candidate | Debug | 101 | All 38 targets: 151 passed, 41 failed, one ignored. |
| Candidate | Release | 101 | All 38 targets: the same case inventory and outcomes as debug. |

Comparison keys are profile, target and exact test name. The two candidate
profiles match at every key, including the source locations of all 41 failed
assertions. The complete reviewed debug inventory matches the candidate
inventory, and each of the 41 candidate failures passed in reviewed debug. The ignored row is the opt-in delimiter emitter, unchanged. The 38
targets are 36 integration targets and the library and binary unit targets.
Neither a Cargo target omitted by a failed setup nor a missing release exit
marker is counted as a semantic difference. The separate reviewed release-only
scratch control uses the same sources and build inputs. It omits the completed
debug command and has its own 1,500-second sandbox limit. It completed with
outer Nix status 0 and `SURVEY_RELEASE_EXIT=0`. Each candidate failure passed
in both complete reviewed profiles. The combined run does not
supply a complete reviewed release result.

The 41 failures cover 17 targets: [32 instruction failures](upstream-v0.18-exporter-instruction-failures.md)
across 13 targets and [nine other failures](upstream-v0.18-exporter-other-failures.md)
across four targets. These are failing test assertions, not 41 distinct upstream
causes or 41 native regressions. The instruction alias refusal is visible in
31 failures; one instruction test reports only a failed Go-success assertion.
Outside instruction, three positive Pratt exports refuse, one Pratt provider
omission fails at the wrong phase, four readiness assertions change outcome,
and the candidate accepts a spelling the reviewed lexer rejects. Each test
can stop before later assertions; this census does not classify code that did
not execute.

| Scratch receipt | Identity |
| --- | --- |
| Combined reviewed `.drv` prefix | `514khh471m7hdwc7jgv69lvkbsndh1jc` |
| Combined candidate `.drv` prefix | `0aqz9yz05k2nlslsgyy6mf7lyq533wd5` |
| Reviewed sandbox log SHA-256 | `4438f3e2a342d672442612ce6c12a52ceb6e423e5edd93ce20ac358319178b06` |
| Candidate sandbox log SHA-256 | `a37ff76997df01ee38bf1df6b242fbaaf198c41191ca2ee46d2fcc2ac8783458` |
| Reviewed release-only log SHA-256 | `238e830d37ca9d4bbb3fe529694bdd426ccb065a34d1a4c522ac03a395d944f5` |
| Candidate failure census (`target<TAB>test`, in debug run order) | `a44eee38bfc13dd674393180d445c4f0136aea025635cb9d94ed52673112f8b6` |

The scratch recipe returns failure after collecting both candidate profiles
and publishes no candidate suite output. The required reviewed test and all separate opt-in verifiers are
unchanged. Do not read a qualified standalone verifier as a pass of a raw
operand path elsewhere in the suite.

## Replay method

At the exact base, take `checks.x86_64-linux.native-spec-tests` from the
committed flake. The scratch lanes keep the same Cargo source cut, dependencies,
flags, compiler, fixtures, and check-tool inputs except for the one live Go CUE
role. Verify the reviewed role occurs exactly once in `nativeCheckInputs`.
Replace it only in the candidate lane with the fixed
[`cue-v018-candidate`](upstream-v0.18-candidate-cli.md) package. Give the scratch
derivations distinct package names. Keep the original formatting and Clippy
commands and use the following check body in **both** lanes:

```sh
cargo fmt --check
cargo clippy --offline --all-targets -- -D warnings
printf '%s\n' 'SURVEY_DEBUG_BEGIN'
debug=0
cargo test --offline --all-targets --no-fail-fast || debug=$?
printf 'SURVEY_DEBUG_EXIT=%s\n' "$debug"
printf '%s\n' 'SURVEY_RELEASE_BEGIN'
release=0
cargo test --offline --all-targets --release --no-fail-fast || release=$?
printf 'SURVEY_RELEASE_EXIT=%s\n' "$release"
if test "$debug" != 0 || test "$release" != 0; then exit 1; fi
```

Realize one derivation at a time with strict offline sandboxing, without
substitution, remote builders, credentials, or upstream testscript execution.
Retain the outer build status separately from both Cargo statuses. Compare
outcomes by profile, Cargo target and test name, not aggregate counts. A
nonzero Cargo exit does not itself establish a semantic mismatch: inspect the
actual assertions and preserve independent Go/native expectations.

## Reproduce the unchanged suite

On x86-64 Linux, `cue-v018-candidate-exporter-raw-census` builds two independent
lanes from the required exporter test derivation. It keeps the original source
cut, fixtures, Cargo formatting and Clippy checks, and test commands except
for `--no-fail-fast`. The candidate lane replaces only the single live Go
CUE check input. Each lane checks the resolved CUE and jq paths before running
both profiles. There is no adapter, retry, skipped target, or fallback.

```sh
nix build --offline --no-link --no-substitute --max-jobs 1 --cores 2 \
  --option sandbox true --option sandbox-fallback false --option builders '' \
  --option timeout 1800 ./infra/tooling#cue-v018-candidate-exporter-raw-census
```

The lane recipes capture Cargo and log-write statuses independently. Reviewed
must exit 0 in each profile; candidate must exit 101 in each profile. A
failure to schedule or complete a profile cannot produce a lane receipt. The
aggregate compares the full normalized report with the historical digest
below; even a changed assertion site or symmetric loss of tests prevents
publication. The result contains only normalized `census.json`, not the test
logs. Build success means reproduction of the diagnostic census, **not** that
the candidate exporter suite passed. The original `native-spec-tests` check,
production pin, conformance baseline and private trace remain unchanged.

## Reconcile collected receipts

The opt-in [`reconcile-exporter-census`](../infra/tooling/reconcile-exporter-census.py)
command reads four completed profile windows. A log may supply two windows;
selecting debug from a combined log does not certify its release window.
With the original combined reviewed and candidate logs and the separate
completed reviewed release log:

```sh
nix run ./infra/tooling#cue-v018-candidate-exporter-census-reconciler -- \
  --reviewed-debug "$reviewed_combined_log" \
  --reviewed-release "$reviewed_release_log" \
  --candidate-debug "$candidate_combined_log" \
  --candidate-release "$candidate_combined_log" \
  --expect-sha256 bc7072b8e7d815d8a3bd9f498f7cfbb91ad7688769ceb8312e4c298e5e1105a7 > census.json
```

The parser checks the selected Cargo profile in each target header, each
announced test count and terminal summary, the Cargo exit markers, and a
source panic site for each reported failed assertion. It refuses missing or
duplicate records, profile or inventory mismatches, inconsistent exits, and
filtered tests. Debug and release must agree exactly by target, test, outcome,
and panic site within a lane. Ordering, elapsed times, Cargo hash suffixes,
and thread IDs are not part of the report. The original four complete
windows reproduce every prior outcome and all 41 candidate panic sites;
normalized JSON SHA-256:
`bc7072b8e7d815d8a3bd9f498f7cfbb91ad7688769ceb8312e4c298e5e1105a7`.
The abandoned reviewed release window is rejected because its exit marker
is missing.

This command neither runs Cargo nor verifies which executable produced a
log. An assertion site is not proof of a particular failing CUE phase;
that still needs fixed input roles and separate diagnostic evidence. A
reconciled report can describe failed tests and is not a suite pass.
