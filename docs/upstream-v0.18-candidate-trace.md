# Go CUE v0.18.0 trace: import port and private replacement witness

[#401](https://github.com/kolohelios/cuestacean/issues/401), Cuestacean base
`35f2b00c7e2940af96bf6f17fc366cd990cdbe09`. The trace command now uses
`ast.File.ImportSpecs()`, the public iterator shared by v0.16.1 and v0.18.0
and already used by the [separate observer port](upstream-v0.18-candidate-observer.md).
The first import spec still fails with exactly `imports outside profile`, after
parsing and before declaration admission, capture, or `BuildFile`. No other
admission, evaluation, wire, or diagnostic-hook code changed.

The reviewed trace recipe passed, and re-running the opt-in #498 probe against
the exact candidate source and vendor passed both repository-authored Go suites.
The new controls assert exact rejection with no output for single and unused
grouped/aliased imports, including precedence over an inadmissible field. The
same field without an import still fails with `ordinary field required`. Plain
and package-clause files also match literal v1–v4 wire expectations for an exact
integer, including the final LF. Existing tests and expectations are unchanged.

This cleared the observed compile blocker. Those suites alone did not exercise
the replacement path; the private witness below isolates it without extending
source admission. Neither slice certifies broader trace/default parity or releases
a candidate trace provider. The production pin is unchanged.

## Exact ten-hook reversal

The [standalone probe](../infra/tooling/nix/cue-v018-candidate-trace-probe.nix)
extracts and runs the two Perl programs from the live
[`defaultTrace` builder](../infra/tooling/nix/default-oracles.nix), not a copy of
its anchors. The replay used the same realized anchor receipt as the original
probe. Each substitution had exactly one match; the independent unified
diff has ten added lines and no removed lines. The live strip rule removed exactly
ten lines; `cmp` matched the result byte-for-byte to the archive and the
pristine vendored file matched that same archive file. No gofmt or semantic
edits were applied. Line numbers below are in the **instrumented** candidate.

| Line | Hook | Live anchor and placement |
| ---: | --- | --- |
| 467 | Enter | After the `crossProduct(dst, cross …, mode runMode)` signature |
| 468 | RunMode | After the inserted Enter; guarded before `int(mode)` |
| 509 | Origin | Before `tmp = append(tmp, r)` |
| 520 | Trials | Before `hasNonMaybe := false` |
| 568 | Results | Before the `return dst` ending `crossProduct`, ahead of `combineDefault2` |
| 803 | Append | Before `nv := x.node.DerefValue()`, after the nil guard |
| 817 | Identity | Inside `if xn == x`, before its return |
| 821 | Compare | After `xv := xn.node.DerefValue()`; guarded before status reads |
| 860 | Accept | Before `// free vertex` on the keep-existing path |
| 870 | Insert | Before `return append(a, x)` |

`disjunct2.go` SHA-256 receipts:

```text
1c9080e9bc6a84aeac814e61782bf2f46a8a2f35ed631f9d1db20e87ffcd4438  pristine and restored
4387c8428d1156e3377ffbd3721b610fabf40c8d3f24e190ea853a2e22d36e90  instrumented
```

## Candidate replacement path

In pristine candidate [`appendDisjunct`](https://github.com/cue-lang/cue/blob/81b90d2963ed1d60b99306e45507fe6d73f37bb5/internal/core/adt/disjunct2.go#L793-L864),
identity still returns before structural comparison. The finalized path now tests
`Equal(ctx, xv, nv, CheckStructural|IgnoreClosedness|IgnoreVacuous)` rather than
just `CheckStructural`. After a match, `isClosed(xv) && !isClosed(nv)` takes a
new branch: the old destination is closed at this level and the incoming
candidate is open. It promotes the **incoming** current mode if the old one was
`isDefault`, merges close info into the incoming context, frees the **old**
context, and replaces `a[i]` with `x` before returning. In the other direction,
or when the closedness test does not select replacement, the common acceptance
path keeps `xn`, promotes its current mode if `x` was default, merges into `xn`
and frees `x`. Neither path assigns `origDefaultMode` there. Insertion remains a
separate fallthrough. The partial path also changed: `equalPartialNode` now uses
`equalPatterns`, and `isEqualNodeValue` uses membership of ready-task expressions
in both directions instead of the old task-position checks. Candidate scheduling
can force the last batch to finalize for a deferred-comprehension ancestor
instead of keeping `attemptOnly`. These facts do not establish reachability or
identical results in the admitted finite scalar source profile.

The replacement return bypasses Accept and Insert. With active v4 stage-1
capture and an otherwise healthy token, Append reserves one event, Compare
snapshots the old entry, and no hook completes that event. Results will fail
sticky with `incomplete trace equality phase` if reached with that token still
pending (an earlier diagnostic failure may take precedence). Calling this an
insertion or silently dropping the token would hide the actual accepted
comparison and survivor. The private witness below tests this exact diagnostic
failure, not a source program.

**Next port invariant:** before any candidate trace provider, account for every
recorded append exactly once, including keep-existing and replace-existing
acceptance at the actual destination index. Preserve pre-mutation
candidate/existing modes and values, comparison order and the real survivor's
current/original modes before batch normalization; do not report replacement as
identity or insertion, retain freed contexts, or rerun equality.
Require independently authored controls for both survivor directions and the
replacement branch, plus unchanged v1–v3 bytes and v4 bounds/token checks. A
private ADT control is not a finite-source reachability witness, and any wire
change needs separate review. Do not resume held-out research on this receipt.

The [proposed replacement decision](upstream-v0.18-trace-replacement-design.md)
keeps v4 fail-closed and scopes the next diagnostic to the private probe.

## Private ADT witness

[`TestCuestaceanCandidateReplacement`](../bootstrap/oracles/candidate-trace/adt_replacement_test.go)
starts from Cuestacean base `edc3120a95295daa42004df81d3e85d2ee9f2119` and the
same fixed candidate inputs below. It supplies a healthy stage-1 v4 batch
(Enter, RunMode, empty Trials, later Results) around a direct call to the real
instrumented `appendDisjunct`. The test does not call `crossProduct`, simulate
any append/comparison hooks, or rerun equality. Slot 0 is the finalized integer
17, forcing a rejected comparison; slot 1 and the candidate are distinct
finalized empty structs differing only in their local closedness. The open
context starts `not/maybe` and the closed context `default/not` (current/original).

| Direction | Actual destination checked before Results | v4 check |
| --- | --- | --- |
| Closed existing, open incoming | Same destination slots and length; incoming open context replaces slot 1; closed context detached; survivor `default/maybe` | One unfinished append with two ordered final comparisons. The pending event has no completion kind or assigned destination index, and neither comparison is marked accepted. Results diagnoses `incomplete trace equality phase`. A later balanced batch cannot change the error or add snapshots. Stop returns that error and no batches, and detaches. |
| Open existing, closed incoming | Same destination slots and length; existing open context stays at slot 1; closed context detached; survivor `default/maybe` | Completed `final` event at index 1, only that comparison accepted, no pending event. Stop returns the post-promotion results. |

Both directions check handwritten pre-promotion snapshots separately from the
actual destination and mode fields. Capture failure in the replacement direction
is a diagnostic, not an evaluation failure or a usable trace. The assertions
make no claim that admitted finite-i64 source reaches this branch. No hook, wire
rule, existing test expectation, or evaluator code changed; the survivor
protocol still needs a separate port and review. No held-out research ran.

## Import-port sandbox evidence (historical)

One local `x86_64-linux` series (600-second overall cap, 240 seconds per build,
one job and two cores) used strict sandboxing without fallback, remote builders
or substitution. The reviewed build used the unchanged `default-trace` recipe
at the v0.16.1 pin; the probe reused the
[candidate CLI's fixed inputs](upstream-v0.18-candidate-cli.md). Both used locked
Go 1.26.10. The two realized candidate input NAR hashes were rechecked with
`nix hash path`:

| Input | Identity |
| --- | --- |
| CUE source | `81b90d2963ed1d60b99306e45507fe6d73f37bb5`; `sha256-PRnJ3xNrS7Pn1RmqgHFcQK1CVwrlAbdNCaUik5Vc53c=` |
| Fixed vendor | `sha256-zjZnSMNSqphwQcPFZbuI0D/Xj/Pns+/ow5mI0HH9V9E=` |
| Nixpkgs | `ac588ef1c914865dad517b337ea0eb9694a4021c` |

The compile stage copies the vendor tree, keeping `modules.txt` and dependency
bytes. In scratch only, it replaces the one vendored ADT file with the exact
anchor-stage bytes and adds the repository's four Go files (two unchanged ADT
files and the two command files from this port). The vendor ADT non-test files
and `cue/ast/ast.go` are checked against the source. The temporary module retains the CLI's v0.18.0 requirement
and `./upstream` replacement, but has a `cuelang.org/go/` module path so the
command can legally import `internal/core/adt`. `go list` confirms Go selects the
scratch vendored ADT with only the authored ADT test file. The compile uses fresh
caches, `-mod=vendor`, `-buildvcs=false`, `CGO_ENABLED=0`, `GOTOOLCHAIN=local`, and
disables the proxy, sum DB, VCS access, authentication and workspace config.
Both `go test -c` calls precede execution of the authored tests. No upstream
tests, scripts or workflows, native/Rust oracle comparisons, held-out research,
or full preflight ran. No fallback provider was used.

| Receipt (paths under `/nix/store`) | Result |
| --- | --- |
| `ckhi8n57mb8fcjng83gysvbw4paakacb-cuestacean-default-trace.drv` | Exit 0; authored ADT and command tests passed, reviewed binary built in `bd7nl161hjsmydfjs8h8hxx0vpj4lj78-cuestacean-default-trace`; the ten added lines were stripped and checked against pristine source |
| `l65jwsa82x30f0ibcbwbw9v1fczclb0a-cue-v018-candidate-trace-anchors.drv` | Reused exact receipt `c5xvfvnrqwqhd5xpi547j94ggvia697w-cue-v018-candidate-trace-anchors`, containing the diff, hook lines, restoration receipt and staged instrumented file |
| `0b81c3lyn0fin92igz39d5v978ym98qj-cue-v018-candidate-trace-compile.drv` | Exit 0; both compilations and both authored suites passed; `8bi482j9dpvcnj38h0nyhzxzf7y1wwqi-cue-v018-candidate-trace-compile` contains only `result.txt`, not a binary |

`nix log` on the candidate compile derivation records package selection, Go
version, four staged Go file hashes matching the repository and the individual
test outcomes. `nix-store --query --references` shows the exact fixed source and
vendor derivations, Go, and the anchor input.

## Private witness sandbox evidence and replay

One coordinator-cleared `x86_64-linux` strict offline series used Go 1.26.10,
one job and two cores, with the caps below. The fixed source and vendor hashes
were rechecked against the table above before the run. The anchor output
`/nix/store/c5xvfvnrqwqhd5xpi547j94ggvia697w-cue-v018-candidate-trace-anchors`
was reused without changes. The compile derivation
`/nix/store/4hbwmrzj6lkiz014fcr6pgk5w1krbnlz-cue-v018-candidate-trace-compile.drv`
exited 0: both authored Go suites passed, including both witness directions.
`nix log` for that derivation records the two destination checks, the sticky
replacement diagnostic and the successful reverse capture. It also records the
staged witness SHA-256
`5880a73fa783315dd118f868cc52ddadfb77659e0c003b3941f9d3ca452f35fc`,
matching the repository file. The output
`/nix/store/4sr3hi7zq3s5d8zk98h5y7vhnbsmy4bi-cue-v018-candidate-trace-compile`
contains only `result.txt`, not an executable or a trace. This series did not
rebuild the reviewed provider or run preflight.

Run from the repo root with the existing lock and already realized inputs.
Only the standalone probe now stages the fifth Go file as an internal ADT test;
its `go list` check requires exactly the two authored ADT test files and no external
tests. The ADT and trace command suites run without changing their existing
expectations. Do not mask a nonzero exit. The probe is not wired into the
flake, seed, devshell, or provider routing. Required validation does not run
this witness, though repository-wide file checks can see its source.

```bash
timeout -k 5s 600s bash <<'SERIES'
set -euo pipefail
hash=$(nix eval --impure --offline --read-only --raw --expr '
  let l = builtins.fromJSON (builtins.readFile ./infra/tooling/flake.lock);
      n = l.nodes;
  in n.${n.${n.${l.root}.inputs.kolohelios-nix}.inputs.nixpkgs}.locked.narHash')
nixpkgs=$(nix-store --print-fixed-path --recursive sha256 "$hash" source)
test -d "$nixpkgs"
common=(--offline --max-jobs 1 --cores 2 --option build-timeout 240
  --option sandbox true --option sandbox-fallback false --option builders ''
  --option substitute false --option netrc-file /dev/null --no-link -L --print-out-paths)
nix build "${common[@]}" --file ./infra/tooling/nix/cue-v018-candidate-trace-probe.nix \
  --arg nixpkgs "$nixpkgs" anchors compile
SERIES
```

## Historical compile blocker (before the port)

The original #498 probe, at Cuestacean base
`0e627ec493966e56fc57420a5b7bbc0f4ae4a9e9`, applied and reversed the same ten
hooks. The instrumented ADT and authored ADT tests compiled, but compilation
of the unchanged trace command and tests stopped at `main.go:97` because
v0.18 removed `ast.File.Imports`:

```text
trace/main.go:97:16: parsed.Imports undefined (type *"cuelang.org/go/cue/ast".File has no field or method Imports)
```

The historical derivation
`/nix/store/xq3lcg7pqanr8yiw1i6w81qfmnk0bd1i-cue-v018-candidate-trace-compile.drv`
exited 1 with no realized compile output. Neither test binary ran, and the
receipt contains no candidate v1–v4 observations. The two preceding attempts
failed in scratch setup: `634jav0mnxc5hppsh1b3cflgravkvsnm` hit a read-only
copy directory and `a7bbl94aps67n7asajk897zf8rcgdx5r` hit Go's rejection of
symlinked embed assets. The final probe used regular vendor copies with only
the scratch ADT directory made writable; no candidate or trace code was changed
to clear those setup errors.
