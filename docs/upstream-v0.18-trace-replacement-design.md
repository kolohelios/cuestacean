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
An independent review of the capture design and an explicit scoped GO remain
required before a private implementation.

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
