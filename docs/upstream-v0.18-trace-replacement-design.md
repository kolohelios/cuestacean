# #401 decision proposal: observe replacement privately; leave v4 fail-closed

**Proposed, not authorized, implemented or proved.** This decision is based on
Cuestacean `658e1f5e737d9b916ff0cdc7c01461869d0b054c` and the fixed Go CUE
v0.18.0 candidate `81b90d2963ed1d60b99306e45507fe6d73f37bb5`. Recommend one
probe-only implementation slice: record the actual append outcome and survivor
in a private ADT test capture, while retaining the ten-hook v1–v4 replay as a
control. Do not add a CLI mode, wire version, provider or Rust admission. This
document is not a GO for that slice or for held-out research.

## What #502 established

The [forward/reverse witness and sandbox receipt](upstream-v0.18-candidate-trace.md#private-adt-witness)
([#502](https://github.com/kolohelios/cuestacean/pull/502),
`c72936a094203b9e7db8a448958fa9baab054c`) use the real instrumented
`appendDisjunct` inside a manually bracketed, healthy stage-1 `finalize` batch.
The witness does not run `crossProduct` or simulate its append/comparison hooks.
The starting destination has two slots: slot 0 is a finalized integer
`17` (`maybe/not`); slot 1 and the incoming candidate are distinct finalized
empty structs, differing in local closedness. The open context starts
`not/maybe` and the closed one `default/not` (current/original). The struct
snapshots have unavailable scalar values (`null`), not equal integer values.

| Direction | Actual destination at append return | What v4 records |
| --- | --- | --- |
| Closed existing, open incoming | Same length and slot 0; the incoming open context **replaces** the closed context at slot 1. The closed context is detached. The survivor is `default/maybe`. | Candidate `not/maybe`, then ordered `final` comparison snapshots of slot 0 and the closed `default/not` slot 1. Both flags are still false; the event is pending. Its zero-valued index is **unset**, not a claim that slot 0 survived. Results diagnoses `incomplete trace equality phase`; the error sticks, and Stop detaches with no batches. |
| Open existing, closed incoming | Same length and slot 0; the existing open context **stays** at slot 1. The closed context is detached. The survivor is `default/maybe`. | Candidate `default/not`, then ordered `final` comparison snapshots of slot 0 and the open `not/maybe` slot 1. Only slot 1 is accepted. The completed `final` event reports index 1; Stop returns results in this bracketed batch. |

The current candidate does its finalized comparison with
`CheckStructural|IgnoreClosedness|IgnoreVacuous`. After a match, locally closed
existing and open incoming select the replacement return: promote incoming if
existing was Default, merge into incoming, free existing, assign `a[i] = x`.
Otherwise common acceptance promotes existing if incoming was Default, merges
into existing, and frees incoming. Neither path assigns `origDefaultMode`.
Identity (`xn == x`) returns before structural comparison; insertion is the
no-match fallthrough. Replacement is a successful final comparison **and** a
change of occupant, not insertion, pointer identity or keep-existing
coalescence. Equal results in the two witness directions do not identify the
survivor. The live v4 Accept hook uses the last comparison ordinal as the
slot and completes the event **before** promotion; it does not record a survivor
snapshot. A pending event is a diagnostic failure if Results reaches it with
no earlier fault, not a failure of Go evaluation or a usable partial trace.

**Reachability boundary.** The admitted command profile is one ordinary field
with finite signed decimal i64s, parentheses, `&`, `|` and default marks, with an
optional package clause; it cannot express these struct fixtures. That alone
is not a proof of which internal flags the evaluator can produce. #502 proves
private branch reachability only; admitted-source replacement is neither
shown nor ruled out. Candidate partial equality (patterns and ready-task
matching) and deferred-comprehension scheduling also changed; neither a
successful ten-hook replay nor this witness establishes source-phase parity.
A private or synthetic control cannot be upgraded into a source witness.

## Compatibility decision

Keep the [lifetime](default-lifetime-trace.md),
[origins](native-batch-defaults.md#additive-trace-input-evidence),
[history](flat-default-sources.md#additive-history-observation) and
[equality](default-equality-trace.md) contracts intact: v1 `trace`, v2
`trace-origins`, v3 `trace-history`, v4 `trace-equality`. Same field meanings,
mode/version pairs, order, shape, exact-i64/null and compact JSON+LF rules, and
no new checks or charges in the old modes. Require exact old control bytes;
this is not a promise that all upstream v0.18 observations equal v0.16.1.

| Option | Decision and cost |
| --- | --- |
| Leave v4 fail-closed on candidate replacement, with no new recording | Keep as baseline. It avoids a false trace but gives no replacement receipt. Keep the current pending-Results diagnostic in this slice, not a new error or fallback. |
| Add replacement to v4 (including reporting it as ordinary `final` with an optional survivor flag) | Reject. A `final` comparison describes readiness, not which context survives; old readers may ignore optional fields and silently treat replacement as keep-first. A new `kind` breaks closed-kind and accepted-kind contracts. Omitting the event, changing `accepted`, or calling it identity/insert is also lossy. |
| Add an explicit new version **and** mode | Defer. If source/consumer demand warrants it, use a separately negotiated pair with separate comparison kind, outcome, actual destination and return-time survivor. Require strict dispatch, independent decode/encode and bounds review, no v4 downcast of a replacement, and explicit consumer migration. Do not reserve a version number here. |
| Private candidate diagnostic alongside unchanged v4 | **Recommend.** Distinguishes both survivor directions with no wire or consumer commitments. It costs a bounded scratch-only capture and another control lane, not an upgrade or a reason to run held-out tests. |

### Consumer audit at this parent

The `trace-equality` call sites and `CUESTACEAN_DEFAULT_TRACE` readers identify
two Rust v4 consumers (all under `bootstrap/executor/tests`):

- [`default_equality_trace.rs`](../bootstrap/executor/tests/default_equality_trace.rs):
  asserts the pair `4`/`trace-equality`, run modes, bounds, ordered comparison
  indices and a single terminal acceptance whose kind/index match the append
  (or no acceptance with insertion at the comparison count). It compares full
  authored phases on its primary controls, removes `phase` for a complete v3
  comparison, and retains the renaming byte control. Its supplemental cases
  are not independent phase goldens. An extra JSON field is not reliably rejected
  by the structural `serde_json::Value` checks, so it cannot negotiate semantics.
- [`native_coalescing_audit.rs`](../bootstrap/executor/tests/native_coalescing_audit.rs):
  checks the same pair, accepts `attempt-only`/`finalize` in its projection and
  the four existing append kinds, then reduces non-insert to `coalesced: true`.
  It compares ordered scalar snapshots/acceptance against a native audit whose
  compared occurrence and origin are the **first retained insertion**. The
  projection discards comparison kinds; it cannot describe an incoming
  survivor without new semantics. Do not route the private report there or
  widen the whitelist. Neither Rust target feeds trace data to native inputs.

`default_trace.rs` uses v1, `batch_defaults.rs` v2 (and a v1 control), and
`flat_default_sources.rs` and `recursive_default_scheduling.rs` v3 (flat also
checks v1/v2); shared `research_oracle.rs` is launch plumbing, not a decoder.
The non-Rust [Nix verification](../infra/tooling/nix/default-oracles.nix) also
checks an exact v4 phase. The pinned `bootstrap-research` and devshell provider
wiring stay untouched; no mode negotiation by executable substitution.

## Proposed private capture contract and minimal hook plan

Use the existing [Go capture](../bootstrap/oracles/default-trace/adt.go) and
[standalone probe](../infra/tooling/nix/cue-v018-candidate-trace-probe.nix) as the
starting point, not a second equality algorithm. A later authorized patch
would add only a scratch candidate overlay/helper, an opt-in lane in the
standalone probe and additive controls under `bootstrap/oracles/candidate-trace/`.
Leave `default-oracles.nix`, shared Go command/contract, #502 and all existing
proof expectations unchanged. No executable, JSON trace or provider output;
the additional lane is an internal ADT test and a pass/fail receipt only.

- **State.** Private start explicitly opts in to the same origins/history and
  equality bookkeeping; private stop owns its typed report and uses the same
  validation/detach path. Ordinary Stop must not hand out private events as
  v4 batches. Reuse one capture, batch stack and token `(capture, batch, event)`
  and add one non-wire completion receipt per append; do not maintain a second
  global current-event slot. Zero token is ignored. Validate nonzero tokens
  for capture identity, existing batch/event, top stage 1, latest pending event
  in that batch and single completion. Batch entry order, append reservation
  order and per-append comparison encounter order are retained, even when a
  child completes before a parent. A stage-0 child is not the parent's stage-1
  append. A nil incoming context returns before reservation.
- **Before mutation.** Keep the candidate snapshot at append entry (after
  batch mode combination, before search); take existing snapshots at actual
  comparisons, with identity as its own terminal comparison. Copy direct
  current/original modes and exact i64 from direct `node.BaseValue` or null;
  no dereference for values, no pointer retention. Give the private comparison
  and identity hooks loop `i` explicitly and check it against the next ordered
  comparison ordinal; do not use ordinal alone as evidence for a destination.
  Initialize acceptance false. A successful equality decision, not snapshot
  resemblance or the batch's run mode, determines which comparison to accept.
- **Completion.** Keep comparison kind (`identity`, `partial`, `final`) separate
  from outcome (`identity`, `keep-existing`, `replace-existing`, `insert`).
  Mark exactly one terminal comparison accepted at the actual `i` for the
  first three, with `replace-existing` requiring `final`. For insertion require
  no accepted comparison and actual `len(a)` before append, equal to the
  comparison count. Actual indices are local slots, not persistent source IDs.
  Read the surviving context only at the selected return site and copy its
  current/original modes and direct value into the receipt. In particular read
  `a[i]` **after** promotion, merge and freeing the loser (and after assignment
  for replacement). For identity no mutation is needed; insertion reads `x`
  immediately before the unmodified `return append(a, x)`. These are facts at
  append return, before batch-wide Maybe-to-Not normalization; Results remains
  a separate post-normalization snapshot. No backfill from Results, prediction
  from modes, re-run of equality/closedness, or reading a detached context.

Replay the ten live lines first. In the private lane only, adapt the injected
Identity, Compare and Insert lines to dispatch to checked private hooks when
opted in and otherwise stay on the old path; keep the pre-promotion Accept line
for non-private capture only. Add two guarded lines: after common
`x.freeDisjunct()` and after replacement `a[i] = x`, before their respective
returns. Guard before evaluating any new diagnostic-only reads. Nothing in the
upstream branches, writes, frees, evaluation or return expressions changes.
Require count-checked anchors, the already-reviewed ten-line baseline reversal,
and a separate private diff with twelve additions, zero removals from pristine;
stripping those exact twelve lines must restore source/vendor bytes. Missing or
ambiguous anchors are setup failure. Stage only repository-authored Go sources
in scratch with fixed source/vendor/Go provenance, checked `go list` selection,
offline no-fallback compilation and the same strict bounded sandbox discipline
as #502. Review placement and staging, not just counts.

### Budgets and failure

Preserve the live 128 batches, 64 entries per vector (including appends and
comparisons), 4096 cumulative retained records and priority-zero origin checks.
Private capture uses the **same** record ledger: propose
`3*trials + 2*nested + 2*results + 3*appends + 3*comparisons + 3*completions`,
with one completion per successful append (two units for the copied survivor
snapshot under the Result convention, one for outcome metadata; reuse the slot
index). Each private #502 direction would charge 12 through append completion
and 16 after its two Results snapshots. Charge before retaining/copying,
validate index and outcome before marking acceptance, never preallocate a
parallel unbounded table, and never reset the ledger across children. Extra
evidence may exceed the cap sooner;
fail rather than raise it or discard events. Results requires a known run mode,
no pending append, and in private capture one receipt per retained append.
Preserve first failure, balance on unwind and detach on stop with no partial
report. Failure does not take a semantic branch or retry another provider.
Retain old mode charges, source 65536 bytes/128 nodes/depth 16
and wire 65536 bytes **including LF**; the private lane has no encoder. These
are trace-retention limits, not native work budgets or Go evaluator time limits.

## Control matrix for a separately authorized implementation

| Layer | Required independent controls and stop conditions |
| --- | --- |
| Baseline and private ADT | Keep #502 unchanged in the ten-line lane. Add handwritten entire private streams for its forward/reverse shape driven by live append hooks: same actual slot pointer/length/detachment checks as #502, but exactly one terminal `final` acceptance at **1** in each, different outcome tags, same `default/maybe/null` survivor, unchanged pre-mutation snapshots. Follow a replacement with another comparison observing the new occupant. Keep starting slot 0 rejected; test true identity after a rejected prefix, partial/final keep, no-match insert and no-promotion cases. Do not derive expectations from the captured output. |
| Timing and state | Distinguish append-return modes from later Maybe-to-Not Results, and direct i64 extrema from null for indirections/non-scalars. Cover nested crossProduct/stage-0 ignore and same-batch LIFO, missing/duplicate/stale/malformed/wrong-batch completions, wrong index or invalid kind/outcome, missing/duplicate/unknown run mode, overlapping capture and stop/restart. Verify no new retained state on sticky failure, balanced unwind, no partial report, and fresh recovery. Mark synthetic hook tests as such. |
| Budget and legacy | Cover exact/one-over 128/129 batches, 64/65 vectors and 4096/attempted 4097 records with the completion surcharge, failure before a completion can publish, and exact/one-over legacy 65536/65537 encoded bytes including LF. Replay unchanged authored Go suites and literal v1–v4 line controls (including v4-to-v3 comparison, repeats, and import rejection/admission precedence). Check no private charge or metadata in legacy modes and fail-closed forward v4 with no trace. |
| Source, only by separate clearance | Use freshly authored admitted finite-i64 controls for ordered duplicates, partial/final, nesting/normalization and both operand orders, with independent public API/CLI results and full expected trace facts. An admitted-source replacement witness must come from actual branch/slot observation and include its source and fixed executable provenance; a null result, a v4 error alone or zero hits in a finite set is not that witness or an exclusion proof. Preserve and classify differences instead of updating expectations to match the candidate. No held-out tests or #293 corpus used here. |

## First focused review: hook placement and lifecycle

Static review at `7b278e3fb8d301adfecf75963e96f02fc5d13c81`, using the
fixed candidate's pristine `disjunct2.go`, the live hook programs in
[`default-oracles.nix`](../infra/tooling/nix/default-oracles.nix), and the
[shared capture](../bootstrap/oracles/default-trace/adt.go). The two new
return sites are distinct: replacement follows `a[i] = x`; keep-existing
follows the separate `x.freeDisjunct()` below `// free vertex`. The existing
Compare hook is before readiness/equality checks; Accept is before any
promotion or freeing. Keep the legacy lane exactly there. This review found
three implementation requirements to make explicit before a scoped GO:

1. **Guard before reading the survivor.** The private start flag alone does
   not authorize `a[i]` reads. The append token is zero outside a healthy
   top stage-1 batch, including calls from stage 0 beneath a live parent.
   The private completion hook should receive the destination slice and slot,
   not a caller-evaluated `a[i]`. It must check nonzero token, current capture,
   stage/order, slot bounds and outcome before indexing or snapshotting.
   Insertion has no occupant yet: pass `x` and the actual pre-append length,
   and check that length against the comparison count. Test ignored, stale,
   and malformed tokens with invalid destination slots, not just valid slots.
2. **Do not split the teardown owner.** `CuestaceanTraceStop` currently
   detaches unconditionally and returns wire-shaped batches if healthy.
   Private and ordinary stop must share the same detach, balance and sticky
   failure path, but distinguish the requested mode before returning data.
   Exercise a wrong stop on a healthy private capture and the reverse: neither
   may return data, retain an active capture, or prevent a fresh start. Preserve
   an earlier sticky error over a later wrong-stop or unbalanced-stop error.
3. **Commit acceptance and the receipt together.** `reserve` increments the
   ledger and `result` can fail on an invalid mode. Do not set `Accepted`,
   finalize the append or pop its pending token until the outcome is valid,
   the completion charge succeeds and the checked snapshot is available.
   Compare output/state at cap and one over, and inject an invalid mode after
   a valid terminal comparison. A sticky failed capture may have charged work;
   it must not publish a half-completed event or any batch data.

The existing fixed-input harness still has only the original ten-hook lane
and authored witness. No overlay, evaluator run, wire change, source
reachability claim or test-suite qualification follows from this review.
This first review did not authorize a private implementation.

## Second focused review: Results, accounting and control coverage

Independent static review at `593bf1df11107e3bc2ef50463ce4fcfeb93352a8`:
[#504](https://github.com/kolohelios/cuestacean/pull/504) merged as
`42c8d55e134da4144de46a77039a4d091a746d40`, and
[#524](https://github.com/kolohelios/cuestacean/pull/524) as
`69fefc8a9247d71984a4ad77e2b1258551881f36`. The live capture, witness,
hooks, probe and Rust consumers are unchanged from #524. At CUE
`81b90d2963ed1d60b99306e45507fe6d73f37bb5`, the realized source and the
vendor named in the ten-hook receipt agree on pristine `disjunct2.go`
(SHA-256 `1c9080e9bc6a84aeac814e61782bf2f46a8a2f35ed631f9d1db20e87ffcd4438`);
the stored instrumented file matches the recorded hash
`4387c8428d1156e3377ffbd3721b610fabf40c8d3f24e190ea853a2e22d36e90`.
The [#502 receipt](upstream-v0.18-candidate-trace.md#private-witness-sandbox-evidence-and-replay)
is historical. No evaluator, build or test ran for this review.

### Findings to resolve in the private contract

1. **Keep Results independent of append receipts.** Candidate
   [`crossProduct`](https://github.com/cue-lang/cue/blob/81b90d2963ed1d60b99306e45507fe6d73f37bb5/internal/core/adt/disjunct2.go#L466-L565)
   records successful trials before mode combination. It sets `hasNonMaybe`
   only from nested children's combined modes **before** calling
   `appendDisjunct`; even a nested non-Maybe child that does not survive can
   trigger normalization of another slot. The flat path does not set that
   flag. Results copies the ordered returned destination after normalization,
   not one result per append, not the last receipt per slot and not the final
   public `Default()`/JSON value. Do not derive any of these snapshots or the
   normalization flag from the others. #502 starts with two preseeded slots,
   no trials and one append, and calls Results directly; requiring
   `len(Results) == number of inserts` generally would reject that valid
   private control. Keep Results validation structural (known run mode,
   no pending append, a checked receipt for every event, bounded actual
   destination), not destination replay. Live `RunMode` checks the enum
   before storing its name; live Results only checks that the name is
   nonempty. Keep a closed run-mode set in the private path; a missing or
   failed run-mode hook is not an empty successful phase. In a private hook
   reject a nil occupant at an in-bounds slot before calling `result` (which
   reads context modes); a non-nil context with no direct exact integer can
   still give null.

   **Controls:** compare two receipts at the same slot across replacement
   and a later append, then alter the survivor's mode and direct value before
   Results in a labeled synthetic timing control. Check all four copied
   phases independently (trial, comparison/candidate, receipt, Results),
   including `i64::MIN`/`i64::MAX` and an indirection to an i64 yielding null.
   Add a real `crossProduct` ADT control if claiming normalization coverage:
   a nested non-Maybe candidate that loses without promotion should still
   normalize a Maybe slot without changing its prior receipt. A manually
   bracketed append or synthetic mutation is not evidence for that loop.
   Check actual occupant identity/detachment in the fixture separately:
   `freeDisjunct` invokes reclamation, which can skip an in-flight context
   ([`mem.go`](https://github.com/cue-lang/cue/blob/81b90d2963ed1d60b99306e45507fe6d73f37bb5/internal/core/adt/mem.go#L146-L182));
   immediate detachment and the amount of merged close information are not
   receipt invariants. Likewise `partial`/`final` classifies the statuses
   of dereferenced comparison vertices, while snapshots copy direct context
   modes and direct values. A null or matching integer is not equality or
   readiness evidence.

2. **Bind the receipt to the reserved event, not completion order.** The
   [live capture](../bootstrap/oracles/default-trace/adt.go#L129-L252)
   grows `Phase.Appends` when reserving but pops `pending` on completion.
   The private receipt must attach to that token's event, not to the tail of
   Appends or a separate list zipped in completion order. Do not retain a
   pointer into a growable append vector across hooks. In addition to #524's
   atomicity requirement, pin the outcome matrix: identity requires a terminal
   identity at the actual slot; keep requires terminal partial or final;
   replace requires terminal final; insert has only rejected partial/final
   comparisons and the actual pre-append length. There is no rejected identity
   or successful identity in a prefix. Malformed streams must not be repaired
   by interpreting equal snapshots, rerunning equality or inventing acceptance.

   **Controls:** finish an inner same-batch token before its parent, with
   different receipt data at the same numeric slot. Add a child batch that
   reuses event index zero. Assert reservation order and exact per-event
   receipts, then inject mismatched identity/outcome, nil in-bounds survivor
   and invalid slots and assert sticky failure with no receipt publication.
   Label synthetic hook streams separately from live branch evidence.

3. **Specify where the shared ledger is charged and where the edge fails.**
   The healthy total in the proposal is consistent with the live hooks:
   `Origin` charges two *when buffered* after checking the layer and both
   predecessor priorities are zero. Trials charges one per trial plus
   two per immediate nested child, Results charges two per destination,
   equality charges three per append/comparison (an identity adds a
   comparison), and private completion adds three exactly once per event.
   Do not charge transferred origins or count an identity comparison again
   at completion. Batch headers have the separate **128 cumulative** cap
   (even sequential batches count); vectors are capped at **64 entries**
   independently (origins, trials, each immediate nested vector, Results,
   appends per batch, comparisons per append; receipts inherit the append
   cap). The ledger bounds retained diagnostic records, not bytes, allocated
   capacity, evaluator work or a Rust audit allowance. A rejected `reserve`
   does not increment the ledger; a successful reserve followed by an invalid
   snapshot can leave a charge on a failed capture. In neither case can Stop
   return data. Test width and ledger failures separately, not a fixture that
   accidentally exceeds both.

   **Exact control proposal (synthetic hooks, no direct ledger seeding):**
   pad with five batches of 64 one-slot appends (one insertion, 63 keeps),
   each with 64 origins/trials and one Result. Each costs
   `3*64 + 6*64 + 3*63 + 2 = 767`, total 3835. Use 22 one-slot appends
   of the same shape in the final batch; group some plain trials into one
   nested trial as shown, keeping append and comparison counts unchanged.
   Grouping `k` plain trials adds `3-k` units.

   | Final-batch variation | Before last completion | Completion | One Result |
   | --- | ---: | ---: | ---: |
   | No grouping | 4093 | 4096; receipt committed | 4098 rejected; no report |
   | Group two | 4094 | 4097 rejected; pending event unchanged | Not charged |
   | Group five | 4091 | 4094 | 4096; healthy report |
   | Group four | 4092 | 4095 | 4097 rejected; no report |

   Check the attempted charge, retained counts, pending/acceptance state and
   Stop separately. Put one padding batch under a live parent in an
   interleaving variant so child exit cannot reset the ledger. Test 128/129
   sequential batches as well as nested unwind, and 64/65 for each vector
   below the record cap. With a preseeded 64-slot destination, distinguish
   terminal acceptance at index 63, insertion at index 64 after 64 misses
   (valid receipt but 65 Results, so fail at Results), and an attempted
   65th comparison (fail at Compare). Do not use 64 as an exclusive bound
   for the insertion index. Keep the source-file cap distinct from encoded
   bytes: the existing command tests reject a 65537-byte file but do not
   show 65536 succeeds at the file read gate. If exact file acceptance is
   claimed, add a separately cleared padded valid 65536/65537 pair; keep
   128/129 nodes and depth 16/17 independently controlled. The private
   capture does not read or encode source/wire bytes.

### Legacy evidence is not a differential yet

- The current standalone `compile` runs the **ten-hook candidate** with
  both authored Go suites and #502. `TestCuestaceanImportFreeWire` has literal
  v1–v4 bytes for max-i64 plain/package inputs, **with zero batches**.
  `TestCuestaceanEqualityWire` and `TestCuestaceanHistoryWire` have a full
  nonempty `*1|2` v4/v3 line; v2 is checked by selected fields and v2-to-v1
  stripping, not a full nonempty literal v2 line. Go tests also cover
  v4-to-v3 stripping, repeated observations, exact/one-over synthetic
  encoder lengths (v1 and v4, including LF), and import-vs-field diagnostic
  precedence via `observe` (nil bytes, not a subprocess stdout assertion).
  The static review found no new legacy regression, but this is not a
  private-disabled overlay test, a candidate Rust run, or a parity proof.
- Require the unchanged Go controls **in both** scratch lanes: exact
  ten-hook baseline and twelve-hook overlay with private mode off. Otherwise
  a passing baseline cannot detect a routing/charge leak in the overlay.
  Compare complete nonempty v1–v4 bytes, including a separately authored
  nonempty v2 line, error precedence, no private metadata/charges, and the
  actual forward/reverse branch fixture. The existing #502 witness uses v4
  only: add v1–v3 controls on its same ADT shape (replacement leaves a normal
  result snapshot in those modes), and check v4 still fails at Results for
  the forward direction even if another append completes first. Assert
  evaluator destination/occupant separately from diagnostic success/failure.
- The retained Rust consumers are still pinned. The v1 reader uses
  `deny_unknown_fields` and re-encodes exact bytes; the v4 `Value` validator
  checks phase structure, counts and terminal acceptance, not survivor
  identity. Full phase goldens can catch extra fields on their rows; the
  structural check alone cannot. The coalescing projection both erases
  comparison kind and ignores unused metadata, and checks a native
  **first-retained** origin from independently authored input. The two #502
  directions have different pre-mutation snapshots, but neither the projection
  nor public output certifies which context survived. None of these readers
  can consume the private report as evidence for source reachability or
  native admission.

**Remaining decision before code:** explicitly accept or revise the checked
receipt/Results contract, per-completion charge, exact anchors and two-lane
control scope, then give a scoped GO (or leave v4 fail-closed with no private
implementation). No GO is inferred from either review or the merged proposal.
Candidate source reachability or a reviewed exclusion boundary, any new wire
or reader, and provider/pin routing remain separate decisions.

## Review and promotion gates (none passed by this design)

1. **Before code:** two focused reviews of the capture contract and live anchors
   (including lifetime/token isolation, budgets, consumers and controls), then
   explicit scoped GO. Review the resulting immutable implementation and
   independently authored expectations before any candidate-only execution.
   Missing hooks, mixed provenance, accounting discrepancies or semantic
   perturbation block the private slice. Success yields diagnostic evidence only.
2. **Before candidate source use or provider routing:** separately approve the
   source lane and resolve whether replacement needs representation in the
   supported profile. Supply affirmative admitted-source evidence or a reviewed
   boundary for a fail-closed v4-only provider; absence in sample runs is not a
   boundary proof. If a new format is needed, settle exact schema, charges,
   producer/version provenance, explicit reader routing/rejection and independent
   bytes/phase controls first. Preserve v1–v4 and old consumer expectations;
   instrumented vs uninstrumented observations must agree on scoped public
   semantics. If approved readers need native comparisons, run authored native
   inputs first; no trace-fed trial/IR, no treating a failed provider as semantics.
3. **Before pin promotion:** satisfy the broader
   [#401 upgrade gates](upstream-v0.18-review.md#staged-upgrade-gates-not-run)
   separately, including the independent construction blocker, conformance and
   fixed-provenance source/CLI/oracle evidence. Require explicitly authorized
   retained Go and Rust research checks, exact-head preflight/sandbox and CI,
   and recursive derivation **and** output exclusions for provider/consumer
   artifacts from native constructors/seed and appropriate runtime closures.
   No silent fallback to pinned providers and no relabeling old evidence. A
   protocol receipt cannot clear #175, change #293, or justify native equality,
   default/readiness or production admission.

**Open decisions:** approval of the private lane, exact anchors and surcharge;
replacement reachability or exclusion within admitted source; whether a new
wire/consumer contract is needed and which consumers would opt in; authorization
for any provider or pin promotion. Only static inspection and the cited
historical evidence support this proposal; no new validation runs are claimed.
