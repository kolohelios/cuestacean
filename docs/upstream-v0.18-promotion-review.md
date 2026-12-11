# #401: Promotion decision and remaining contracts

**Proposal, not approval.** Review base: Cuestacean
`d4705ca3d93f66c3b997e0f3b1b8b1d57d22a228`. Keep v0.16.1 required. The
[qualified candidate routes](upstream-v0.18-qualification.md) justify
testing an explicit migration, not replacing `pkgs.cue`, changing the native
profile, or regenerating the required conformance baseline.

## Why a single oracle swap is not ready

The [raw exporter census](upstream-v0.18-exporter-suite-survey.md) tested the
actual required source cut with one live Go check input exchanged. The
reviewed debug and separately completed release runs agree (192 passes and
one ignored); the candidate debug and release runs agree (151 passes, 41
failures, one ignored). Checked by exact target and test, not totals alone.
The current tree retains that census's `bootstrap/` tree and
[`spec-exporter.nix`](../infra/tooling/nix/spec-exporter.nix) unchanged.
The tests stop at the first failed assertion, so fixing the 41 observed
failures is not evidence about the assertions that did not run.

The candidate passes a different [normal executor check](upstream-v0.18-executor-check-oracle.md).
At this base, evaluation without IFD or eval cache and inspection of direct
Linux derivation inputs show these are independently attributable roles:

| Root | Derivation prefix | Direct Go/observer/trace inputs |
| --- | --- | --- |
| `packages.spec-export` | `ck2rsjdllhi6863pxibi1205bcfzv29y` | None; the test derivative is separate. |
| `checks.native-spec-tests` | `374w79mwkcnp36v7wpnaxaj5cr0r4mc5` | Reviewed Go only. |
| `checks.bootstrap-research` | `gf66ahcda4la9i3g9ll07hyk5zpcqzl4` | Reviewed Go, reviewed observer and private trace. |
| `packages.cue-v018-candidate-executor-check-oracle` | `cz3sabdlmsjxrjlq6x88zlf4wr2jw0w0` | Candidate Go as the live test tool; reviewed Go remains transitive through the mixed bundle's independent comparison input. |

Direct edges identify test roles, not proof of recursive closure exclusion or
new execution. The exporter constructor sources, compiler seeds, runtime
closure and installed binary checks remain independent obligations.

## Exporter decisions to review

The [disposition proposal](upstream-v0.18-exporter-disposition-proposal.md)
records the exact readiness and lexical expectations for review, and
separates pin differences from restrictions introduced by staging.

| First failed assertions per candidate profile | Proposed treatment before moving the required oracle |
| --- | --- |
| 21 current instruction full exports | Qualify bounded full-export adapters per exact operand tuple, including live raw, unresolved context, native placement, and selected DATA. Keep independently authored whole outputs and mutation effects. A native JSON import cannot stand in for a raw owner. |
| Five instruction bypass exports and one Module cursor `eval` | Preserve the ordinary fail-stop gate and the separate counterfactual with only the named gates bypassed. Missing First/Step must still reach successful inspectable `eval` and then refuse export for incompleteness. Closedness or setup failure cannot count as either. |
| Three reconstructed historical instruction exports | Preserve each exact historical construction and both operand orders. Approve specific differing admissions rather than redirect to the current bridge. The Right Operand proof is bounded and does not cover all legacy cases. |
| Two Go acceptance sides of typed-boundary controls | Require whole Go export success before crediting the separately owned native typed refusal. In [Core](upstream-v0.18-core-opcode-phases.md), the isolated nested opcode check and the staged full-export failure are not interchangeable. |
| Three Pratt positive exports and one whole-owner omission | Qualify actual raw/renamed/context operands separately from materialized inputs. [Staged omissions](upstream-v0.18-pratt-owner-phases.md) recover the intended eval/export split; missing Add and Tables in the original candidate route refuse at closedness. Preserve the owner gates and the separate 47 materialized slot checks. |
| Four readiness assertions and one lexical admission assertion | Retain the authored native expectations. A candidate comparison needs separately reviewed upstream expectations, not an inverted assertion or a native result used as its own oracle. The [sandbox replay](upstream-v0.18-exporter-semantic-drift.md) finds ten changed readiness inputs (including six after the first stops) and one change in token admission. |

A proposed adapter must check the exact source/argv role and binary identities
before staging, reject a missing, extra or unqualified operand as setup
failure, and change only the documented full-evaluation input. Track setup,
timeout, success, incomplete export, semantic rejection, and typed rejection
separately. Keep original forward/reverse, raw/current/historical and
positive/negative comparators. Independently test that a masked diagnostic or
failed prerequisite cannot satisfy a negative assertion. Re-run the **whole**
exporter suite in both profiles with the proposed wiring, keeping all existing
assertions and the reviewed control alive. Do not qualify a suite by aggregating
standalone checks or by skipping, xfail-marking, or downgrading its cases.

## Options for #401 and #368

1. **Keep the required pin (recommended now).** Land candidate evidence and
   review adapters only for individually specified routes. This neither
   changes the default nor creates a new legacy exception.
2. **Explicit transitional isolation (separate approval).** If qualifying
   the remaining routes would delay a later, reviewed baseline change, propose
   a named and time-bounded compatibility check for the exact reviewed raw
   exporter root and, separately, the exact private trace research consumer.
   Both would retain their proven v0.16.1 source/executable roles visibly in
   the check graph and documentation. Candidate checks are additional and
   strict; there is no retry with v0.16.1 after a candidate result. Require
   named follow-ups, exact source and tool provenance, coverage of all other
   required roles, and a removal gate: complete approved candidate exporter
   and trace obligations. Do not call this a single-pin migration. A version
   check or staged alias error must not choose a provider at runtime.

The [conformance dispositions](upstream-v0.18-candidate-dispositions.md)
under [#368](https://github.com/kolohelios/cuestacean/issues/368) retain the
reviewed `resolve/023` pass and hold the three changed absolute operands. The
candidate's annotated `resolve/023` stops at native source admission, not at
the conflict. Two root directory operands now succeed in Go; the third
(extensionless file) rejects at a different stage. Native still refuses the
absolute operands at admission. Do not add candidate native parity until
there is an independent contract and matching process result, or explicitly
approve a candidate coverage hold with the reviewed comparison retained and
no parity credit. Keep unsupported/harness-only rows and Linux-only evidence
labeled. Do not strip annotations, rewrite paths or generalize unmeasured
Windows behavior.

The [private trace proposal](upstream-v0.18-trace-replacement-design.md)
requires its own decision: approve a narrowly scoped probe, or explicitly
isolate the unchanged provider and record what would retire that exception.
Neither option silently changes v4 fail-closed behavior, a Rust reader,
provider routing, or research admission. Public CLI evidence does not
qualify the 14-target research check or the private trace. Any broader
research routing needs separately qualified checks.

## Promotion checklist after those decisions

- Specify current and candidate executable, source, vendor, fixture, adapter
  and runner roles in the PR; explicitly enumerate any approved old roles.
- Audit every live/build/check path, then independently compare complete
  expected and rejected cases. Retain original fixtures and exact integer
  results. Confirm no Go edge in the native compiler seeds or installed
  runtime closures. Revalidate the production construction bundle and every
  required check instead of inheriting old sandbox results.
- Update the official inventory, report, reviewed baseline and
  [upgrade procedure](upstream-conformance.md) only in the approved cut.
  Run strict offline build and rebuild, full preflight, three-system output
  comparison, exact-head protected CI and merged-tree/main verification.

This review does not approve a hold, an adapter or a new pin. It adds no
fallback, native semantic change, route, or required result.
