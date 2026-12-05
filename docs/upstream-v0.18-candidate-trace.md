# Go CUE v0.18.0 trace: anchors apply, command does not compile

[#401](https://github.com/kolohelios/cuestacean/issues/401), Cuestacean base
`0e627ec493966e56fc57420a5b7bbc0f4ae4a9e9`. The ten live diagnostics apply and
reverse exactly on the fixed candidate. In the strict offline probe, the
instrumented ADT and authored ADT tests **compiled**, but compilation of the
unchanged trace command and its tests stopped at
[`main.go:97`](../bootstrap/oracles/default-trace/main.go#L97):

```text
trace/main.go:97:16: parsed.Imports undefined (type *"cuelang.org/go/cue/ast".File has no field or method Imports)
```

This is the first observed compile incompatibility. v0.18 removes the
`ast.File.Imports` field; both pins provide `File.ImportSpecs()`, the public
iterator used by the [separate observer port](upstream-v0.18-candidate-observer.md).
The trace still needs its own reviewed guard preserving `imports outside profile`
before declaration admission or `BuildFile`. Neither trace test binary was run. There is no candidate trace
executable, v1–v4 observation, or assertion of semantic parity. The pin,
production hook/Go sources, and expectations are unchanged.

## Exact ten-hook reversal

The [standalone probe](../infra/tooling/nix/cue-v018-candidate-trace-probe.nix)
extracts and runs the two Perl programs from the live
[`defaultTrace` builder](../infra/tooling/nix/default-oracles.nix), not a copy of
its anchors. Each substitution had exactly one match; the independent unified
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

## Candidate replacement path (static, not executed)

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
comparison and survivor. This is a source-level coverage gap, not an observed
candidate trace failure after compilation.

**Next port invariant:** after preserving setup rejection via the shared import
API, account for every recorded append exactly once, including keep-existing
and replace-existing acceptance at the actual destination index. Preserve
pre-mutation candidate/existing modes and values, comparison order and the real
survivor's current/original modes before batch normalization; do not report
replacement as identity or insertion, retain freed contexts, or rerun equality.
Require independently authored controls for both survivor directions and the
replacement branch, plus unchanged v1–v3 bytes and v4 bounds/token checks. A
private ADT control is not a finite-source reachability witness, and any wire
change needs separate review. Do not resume held-out research on this receipt.

## Isolated sandbox evidence and replay

On `x86_64-linux` the derivations reused the
[candidate CLI's fixed inputs](upstream-v0.18-candidate-cli.md) and locked
`pkgs.go_1_26` (Go 1.26.10). The two realized input NAR hashes were rechecked
with `nix hash path`:

| Input | Identity |
| --- | --- |
| CUE source | `81b90d2963ed1d60b99306e45507fe6d73f37bb5`; `sha256-PRnJ3xNrS7Pn1RmqgHFcQK1CVwrlAbdNCaUik5Vc53c=` |
| Fixed vendor | `sha256-zjZnSMNSqphwQcPFZbuI0D/Xj/Pns+/ow5mI0HH9V9E=` |
| Nixpkgs | `ac588ef1c914865dad517b337ea0eb9694a4021c` |

The compile stage copies the vendor tree, keeping `modules.txt` and dependency
bytes. In scratch only, it replaces the one vendored ADT file with the exact
anchor-stage bytes and adds the repository's four unchanged Go files (two ADT,
two command). The vendor ADT non-test files and `cue/ast/ast.go` are checked
against the source. The temporary module retains the CLI's v0.18.0 requirement
and `./upstream` replacement, but has a `cuelang.org/go/` module path so the
command can legally import `internal/core/adt`. `go list` confirms Go selects the
scratch vendored ADT with only the authored ADT test file. The compile uses fresh
caches, `-mod=vendor`, `-buildvcs=false`, `CGO_ENABLED=0`, `GOTOOLCHAIN=local`, and
disables the proxy, sum DB, VCS access, authentication and workspace config.
Both `go test -c` calls precede any test execution. No upstream tests, scripts
or workflows, held-out research, or full preflight ran. No fallback provider was
used.

| Receipt (paths under `/nix/store`) | Result |
| --- | --- |
| `l65jwsa82x30f0ibcbwbw9v1fczclb0a-cue-v018-candidate-trace-anchors.drv` | Success; output `c5xvfvnrqwqhd5xpi547j94ggvia697w-cue-v018-candidate-trace-anchors` has `instrumentation.diff`, `hook-lines.txt`, `restoration.txt` and the staged instrumented file |
| `xq3lcg7pqanr8yiw1i6w81qfmnk0bd1i-cue-v018-candidate-trace-compile.drv` | Exit 1; only ADT test compilation completed, no realized compile output |

`nix log` on the compile derivation records Go selection/version, all four
staged Go file hashes (matching the repository), and the compiler diagnostic.
`nix-store --query --references` shows the fixed source/vendor derivations, Go,
and the anchor input. In the same focused series two earlier compile attempts
failed in scratch setup: `634jav0mnxc5hppsh1b3cflgravkvsnm` hit a read-only copy
directory; `a7bbl94aps67n7asajk897zf8rcgdx5r` reached the command package but
Go rejected symlinked embed assets. The final probe uses a regular vendor copy
with only the scratch ADT directory made writable. No candidate or trace code
was changed to clear either setup error. The series used strict sandboxing with
no fallback or substitution, one local job and two cores. The per-build caps
were 240 seconds (230 on the last attempt); the three invocations finished
within two minutes.

Replay from the repo root, using the existing lock and already realized inputs.
The `anchors` target alone succeeds; `anchors compile` is expected to return
nonzero on the compile blocker. Do not mask that exit status to treat this as a
passing upgrade check. The expression is not wired into the flake, seed,
production checks, devshell, or provider routing.

```bash
set -euo pipefail
hash=$(nix eval --impure --offline --read-only --raw --expr '
  let l = builtins.fromJSON (builtins.readFile ./infra/tooling/flake.lock);
      n = l.nodes;
  in n.${n.${n.${l.root}.inputs.kolohelios-nix}.inputs.nixpkgs}.locked.narHash')
nixpkgs=$(nix-store --print-fixed-path --recursive sha256 "$hash" source)
test -d "$nixpkgs"
timeout -k 5s 600s nix build --offline --max-jobs 1 --cores 2 \
  --option build-timeout 240 --option sandbox true --option sandbox-fallback false \
  --option builders '' --option substitute false --option netrc-file /dev/null \
  --no-link -L --print-out-paths \
  --file ./infra/tooling/nix/cue-v018-candidate-trace-probe.nix \
  --arg nixpkgs "$nixpkgs" anchors compile
```
