# Complete native instruction lowering policy DATA (#280)

## Current publication contract

The complete native `lowering.json` shipped in
[PR #281](https://github.com/kolohelios/cuestacean/pull/281), commit
`f37451f4418014d0a4e8c5cc1af23035a0aaf77a`; its merge-commit
[validation passed](https://github.com/kolohelios/cuestacean/actions/runs/45508695775/job/138850484935).
The [native policy producer](../infra/tooling/nix/instruction-lowering-policy.nix)
composes five materialized parts (Core, Unary, Group placement, shell and Module).
This is disjoint DATA composition, not a CUE meet or schema evaluation.

Production exports copy canonical `lowering.json` from that producer, and the
[current instruction compiler constructor](native-instruction-codegen.md) consumes
it directly with native meta-lowering DATA. The
[policy verifier](../infra/tooling/nix/instruction-lowering-policy-check.nix)
retains the independent canonical Go consumer and its completeness/identity
checks; its results never feed construction. Raw left-twice/reverse exports
still use the unresolved owners before context. Selected DATA is not a
late-refinement interface. See the [bootstrap checkpoint](bootstrap-status.md)
for remaining Go dependencies and the held #175 research boundary.

## Historical delivery plan: slice-specific authority

The rest of this page records the proposal, early pauses, proof obligations and
resumption for #280. Those checkpoints are not pending implementation tasks or
validation receipts for today's tree.

Baseline merged #279: `3b38ecf74e4ac40be207afc172931e76c791cb5d`.
Two complete assessments exceeded the ordinary1500 allowance:2100–3410 and
1720–2575, including BOTH relocation sides, independent proof, ALL docs and
UNSPENT repairs. Implementation stopped and workers retired. The user now approves
approximately3500 changed lines for THIS full policy publication/consumption slice.
Old #278 permission/reviews do not transfer. Budget approval is NOT implementation
GO: exact feasibility/accounting, TWO fresh ENTIRE-contract GOs and explicit
coordinator GO precede production edits. This contract is UNDER REVIEW, not GO.

Read [the checkpoint](bootstrap-status.md), [lowering](../bootstrap/lowering.md),
[module](../bootstrap/module.md), [compiler boundary](instruction-compiler-boundary.md),
[Module publication](native-instruction-module.md), [Runtime](native-instruction-binary-runtime.md),
[Group](native-instruction-operand-cases.md), [Binary](native-instruction-binary-tables.md),
[Unary](native-instruction-unary-tables.md), [Core](native-instruction-core-cases.md),
[container projection](native-literal-container-projections.md) and the complete
[Pratt policy precedent](native-pratt-lowering-policy.md) before implementation.

Construct the SIXTH complete native compiler-policy DATA input, canonical
lowering.json. FIVE independently native compiler binaries/SIX origins remain.
Full schema/PROGRAM/six-seed closure and #175 stay held. No Rust production/parser/
evaluator/admission/API/CLI/Cargo/feature/guard/composer/façade change, performance
or self-hosting claim. Generated JSON stays build-only; generated Rust unchanged.

## Exact source ownership and native interfaces

Keep ALL existing raw CUE owners, lowering-fragments.cue, lowering.cue and the
TWELVE old Rust helpers BYTE-IDENTICAL. No new inverse or native struct embedding.
The residual bridge assembles26 cases/21 aliases/module/version; it contains no
remaining executable case body to move. Preserve that raw Go oracle separately.

NEW bootstrap/instruction-policy-group.cue, package bootstrap and ordinary root:
`{cases: #InstructionOperandCases.cases}`.
NEW bootstrap/instruction-policy-shell.cue, package bootstrap and ordinary root:
`{formatVersion: 1, aliases: #InstructionBinaryTables.aliases,
cases: {binaryRuntime: #InstructionBinaryRuntime}}`.
Exact raw union THREE: those TWO owners plus UNCHANGED native-policy-package.cue.
Each native invocation still takes EXACTLY TWO files: its owner plus an OWNED
writable package-derived adapter. Append ordinary definitions with WHOLE native
Group JSON, or WHOLE Binary and Runtime JSON respectively. No jq projection,
source scraping, expanded instruction body, captured/expected/Go/golden seed.
Names are ordinary definitions, not a privileged compiler/provider ABI.

Version1 is an explicit ordinary DATA declaration tracing the existing
#LoweringPolicy singleton, NOT native evaluation of schema.cue. The Go bridge/
schema are unchanged. A missing version may be backfilled by the independent Go
schema; distinguish that from the real typed decoder requiring the version.

Preserve WHOLE original-target validation, including Group.leftOperand and
Binary.select even though they are not output fields. Selected nested containers
retain definition closedness; do not meet them with extra native cases/aliases or
erase closedness. Materialize the TWO programs separately under existing guards.
Group placement emits ONLY cases8. Shell emits version1/aliases11/case1. Unused
helper fields must not leak into the final policy.

Five materialized parts are fixed: Core(cases16), Unary(aliases10/case1), Group
placement(cases8), shell(version1/aliases11/case1), Module(module array). Original
Right→R→Group→Runtime and Text/First/Step→Module native chains remain unchanged.
The shell's Binary is EXACTLY the Binary consumed by its Runtime constructor;
Group placement and Runtime likewise share the actual Group constructor. Prove
actual derivation references, selected artifact paths and whole bytes, not flags.

NEW native-instruction-lowering-policy package publishes ONLY lowering.json.
Constructor inputs: exporter10/raw3, these fixed native providers, pinned jq and
UNCHANGED compose-policy.jq. No Go/schema/bundle/executor/compiler/oracle/verifier/
expected/generated/golden input or environment provider override. No reverse edge
from old constructors to this policy. Existing provider constructor IDs stay stable.
Mandatory tools absolute REGULAR/readable/executable BEFORE cleared invocation;
owned HOME and unusable PATH. Read/usage failures are setup, not semantic negatives.

Bound EVERY raw source/provider/adapter, combined two-file input, materialized part,
composition intermediate and final output to65536 BEFORE publication. Both native
file orders/TWO repeats, arbitrary helper/filename renames, deterministic output.
Derive each exact arena/projection preparation charge from the unchanged ledger
BEFORE GO. Lowered A-1 preparation failure and hard4096 recovery are later API
witnesses, not threshold searches. Exact hard-bound feasibility remains a separate
read-only prerequisite; partial-input success is not a new-adapter success claim.
Keep work4096/tokens4096/syntax2048/depth32/width64/definition/binding/copy/encoded
limits and all exclusions. No reset/refund/stack/lint/cfg/guard suppression.

## Disjoint materialized composition, not a CUE meet

Use the existing TWO-object composer unchanged: shared objects are namespaces;
EVERY shared nonobject is a collision EVEN equal; arrays atomic. No schema/default
constraint merging or stripping native closure certificates to simulate solving.
A small private Nix shell wrapper validates inputs/output and every intermediate,
rejects input/output aliasing, propagates EACH failure under normal/if/||, and
publishes only after successful composition/bounds. No partial result is accepted
because a later command returns0. No new generic composer syntax or n-ary ABI.

Retain ALL120 permutations and ALL14 ordered binary associations for FIVE leaves,
FOUR binary calls per full tree:6720 calls per pass/13440 for TWO repeats. Enumerate
from independent fixed part labels/tree shapes; assert unique order/tree coverage.
Each complete result equals the independently expected full policy. Two folds are
NOT all14 trees. No silent memoization/reduced coverage to fit time/line budget;
any equivalent-coverage optimization requires a NEW reviewed contract. Bound every
intermediate and retain actual completion receipts. This finite algebra proof is
not evidence of native CUE conjunction/default equivalence.

## Actual canonical publication and conserved Go verification

Canonical jsonExports lowering branch copies the normalized native artifact and
continues BEFORE generic Go fixture assembly, like the other FIVE policy branches.
Production must execute NO export_instruction canonical-recovery/repeat/probe call.
A copy case alone is insufficient: current pre-loop code constructs canonical Go
policy before entering the fixture loop. Audit actual calls, not only declarations
or the presence of a native path somewhere in a drv. Bundle remains Go-backed for
PROGRAM/schema/other exports and explicit raw left-twice/reverse policy fixtures.

Move the old pre-loop probe/recovery block ONCE into a shared private Nix
instructionCanonicalVerification(pkgs,sources) helper, executed by NEW
nativeInstructionLoweringPolicyVerification in its OWN canonical-go directory/
subshell, with complete native imports/provider setup. Parameterize original
cueSources paths to the real selected sources; retain original argument meaning.
Move old canonical branch's TWO exports/determinism/recovery comparisons there;
compare with actual published native policy. Its old copy becomes a VERIFIER
receipt, never a constructor seed. Count BOTH added/deleted relocation sides.

Conserve EVERY old assertion/expected value: right/operand/core/runtime probes,
normal/if/|| fail-stop/recovery, Module-FIRST restoration, zero-argument rejection
BEFORE gate/marker, poisoned inherited selection, canonical/raw switch/restore and
whole-policy comparisons. No replacement with mocks, a mode flag or a duplicate
happy path. Shared instructionCanonicalConsumer remains the genuine closed Go
oracle; policy_gates keeps FOUR isolated Module exports, Core118, SAME Right→R→
Group and Binary35→Runtime39. Shape proves completeness/types, NOT value coherence.
Do not let a selected whole policy conceal absent/changed helper providers.

Existing Module verifier keeps ALL its actual-argv/poison/raw/phase/source-effect
assertions unchanged. Retarget ONLY its actual consumer-drv artifact-path checks
from jsonExports.drv to NEW policy-verifier.drv; retain native Module constructor
input checks. This names the actual relocated Go consumer, not self-drv metadata.
Dependency direction is ACYCLIC: policy constructor → native inputs; jsonExports →
policy constructor; executor → jsonExports; NEW policy verifier → those constructors/
exports/executor/raw sources, NEVER Module verifier; Module verifier may inspect
NEW policy-verifier drv. No constructor/bundle dependency on any verifier. Prove
actual scripts/paths/bytes and source selection, not invented cohort metadata.

Production raw left-twice/reverse paths load SAME unresolved Module/First/Step and
Right/R/Group/Runtime BEFORE arrays. Retain native Text/Unary/Binary and appropriate
Core providers as before. Remove only actually unused canonical-only production
imports/setup; keep all raw gates, generic unrelated fixture behavior and output
bytes. Actual copied canonical output is not an open refinement API. Unequal late
refinement conflicts without retry/fallback. Missing-provider inspection eval is
separate from EXPORT, without a Module export gate or full-export retry. Preserve
explicit Missing*/Legacy meanings and the direct-Go stale-hybrid negative control.

ALL nine standalone Nix instruction families, TWELVE old Rust helpers/assertion
tails, FOUR embedded pipelines and FOUR Module-FIRST deeper source inverses stay
byte-exact except the explicitly named Nix consumer relocation/path checks above.
If any broader source/caller/expected change is needed, STOP/review/reforecast.

## Complete independent new evidence

Evidence owner ONLY NEW bootstrap/spec-export/tests/instruction_policy.rs. Build
owner new CUE2/flake; coordinator docs/integration/full proof. No new compiler shim
or test-provider ABI. Existing176 exporter groups retained EACH FOUR profiles.
Coverage groups below are obligations, not proof caps or excuses to compress.

Independently author the WHOLE version/module/26-case/21-alias tree, complete header/
footer and expression constructors. Exact keys/subtrees, no leftOperand/select/
helper leaks. No native/Go/source-output/golden-derived expected baseline. Expected
source variants may modify that independently authored tree, never patch observed
policy output and call it independence. Nix also owns complete independent policy
and unformatted tiny Rust predictions; no production reads verifier expectations.

Verify library/real CLI/both orders/repeats/renames and a fresh native chain. Every
source owner must influence the final policy: Core, Unary, Binary method/key swap,
Right, R, Group, Runtime, Text, First, Step, Module, Group placement and shell/version.
Rebuild SAME affected native chain/cohort; compare WHOLE independently predicted
policy with all unaffected siblings and SAME raw Go source oracle. Pin all9 R uses.
Real existing bootstrap-codegen must emit COMPLETE predicted UNFORMATTED tiny Rust
BEFORE rustfmt, including original blank lines/punctuation/body/header/footer.
Distinct int/bool children and two rule keys distinguish left/right and ascending
BOTH/descending BOTH/LAST-only/FIRST-only. Emission-only variants are not execution;
retain actual compiled default/twice/reverse/adversarial controls/six regeneration.

Required47 alias/case slots come from the independent expected inventory, not
producer discovery. Test every missing slot plus missing module/version/wiring/
whole provider; strict composer wrong roots/overlap/equal leaves/atomic arrays and
actual normal/if/|| stop/recovery. Retain ALL old Core118/Binary35/Group89/Runtime39/
Module13 omission/type/object/array evidence, not a new smaller replacement matrix.
Native precise Unknown(actual name)/Syntax/Unsupported/Limit/CLI2 EMPTY/setup and
recovery remain separate from Go incomplete/schema/typed/assembly phases. Combined
raw marked targets remain unsupported; no contextual default capability is added.

Literal malformed DATA can materialize natively: unknown opcode/type must fail
real Go schema/typed decoder; Go-accepted129-byte selector must reach real typed
compiler2/EMPTY/precise diagnostic. Oversize Module text is verifier-only, NOT native
publication-cap bypass. Cursor protocol failure is assembly, not decode. Version1
schema backfill is labelled as such, not proof a missing DATA version is complete.
No broad diagnostic union, suppressed assertion or error-triggered raw fallback.

## Source, release and integration gates

Expected new32checks/29nondefault packages/61labels/60unique roots are FORECASTS;
actual discovery captured ONCE from filtered ./infra/tooling after code freeze.
Real sandbox BUILD then separate REBUILD ALL SAME explicit drv^* roots. Four real
façade matrices plus FOUR separate feature rebuilds/fresh metadata. Scanner27
PROGRAM/source-feature stays Go-backed VERIFICATION ONLY; core/unifier/Pratt fresh
generation stays native. FIVE façade cuts/every source byte and SIX origins stable.

All249 JSON/12builders/old DATA/generated Rust unchanged. All28 prior nondefault
package IDs except exports stay stable; add ONE policy package. Full/legacy source
and verifier IDs may change. Exporter10 unchanged; checker134/36integration files,
full+legacy1361 and raw3 are forecasts, not source audit results. Check exact FILE/
DIRECTORY sets/EVERY byte vs frozen tree; reject targets/untracked/symlinks/extra
directories. No final path:$PWD ambient source. Seeds cannot read committed outputs.

Refresh ALL25 existing retained graph inventories plus ONE new =26:25native and
ONE Go-backed seed control; four feature closures separate. Bind actual current
CLI-linked Go source producer/aliases/registered identity/DB-NAR-SRI/version and
schema/bundle/executor/legacy+joined/BOTH oracles outputs+drvs/provider environments/
expected/generated exclusions. No inherited unavailable-drv metadata or broad
composer exemption. Per-constructor allowlists/source cuts must match actual code.

Full executor775 debug/release/all-target strict Clippy; exporter176+new EACH FOUR,
research135 FOUR and THREE boundaries4 EACH FOUR. Independently audit exact source/
case/cfg/profile/suite/block membership, actual completion and EVERY progress line's
strictly LATER actual ok for SAME case/SAME block. Counts alone/status alone/pending
or cached-only outputs are not execution proof. Preserve every failed/setup/canceled
attempt separately. Long jobs own nohup/PID/log/status and TERM143/INT130 traps.

Two focused cross-reviews, TWO final immutable ENTIRE-tree GOs, pinned Shaka/full
preflight/whole whitespace/relative links. Retire only created workers/panes/
workspaces before PR or decision pause. Protected exact-head CI-gated REBASE
auto-merge, required CI watched through confirmed MERGED, exact merged-tree match
and clean fetched main. Linux x86_64 ONLY. No pending check relabelled successful.

## Budget, immutable ownership and stop conditions

Complete current assessments2100–3410 and1720–2575 include ALL proof/docs/generated0/
UNSPENT repairs (build upper docs380/reserve260). User3500 is slice-specific,
not a guarantee. Natural ALL additions+deletions, moves/formatting and whole caller
relocation count. Measure entire main delta EARLY plus all outstanding docs and
still-UNSPENT repairs BEFORE expensive validation. Do not spend reserve in advance,
select an optimistic midpoint, golf sources, compress/drop proof or silently split.
STOP FIRST credible excess, identity/design ambiguity or unresolved validation.

At most TWO isolated stable-main workers, exact cwd/pane verification. Agree root/
filename/consumer interfaces and disjoint ownership above before editing. Handoffs
immutable/bookmarked; corrections NEW children, never amend/rebase saved work onto
mutable coordinator or format another owner's paths. Integrate only owned paths;
coordinator alone regenerates/audits/final-validates. Native feasibility is read-only
until both full fresh reviews and explicit implementation GO. No such GO yet.

## Resolved feasibility and explicit coordinator implementation GO

The review-phase statements above describe the saved247-line contract045b03fb.
Coordinator read BOTH COMPLETE fresh ENTIRE-contract GOs for that exact tree,
including source/consumer/proof/budget: build review87d216ae and evidence1c9b5a5d.
Bounded read-only BOTH-order/TWO-repeat default exports and Go value comparisons
pass; one fixed composition matches retained15553-byte canonical DATA. These
observations are FEASIBILITY ONLY, never construction/expected seeds or exhaustive
composition/Rust/release proof. None of the 13,440 required compositions had
been executed at this feasibility checkpoint.

Independent source derivations agree: Group N164/A472/E2082/T2554, copied1013;
shell N118/A221/E1028/T1249, copied810. A-1 preparation failures and exact T-1/T
API boundaries must follow these predictions, not threshold searches, with4096
recovery. Final policy has EXACTLY512 original JSON values, not spare capacity:
shape-preserving positive variants remain within that unchanged typed ceiling;
additional-field negatives may fail the node guard before semantic decoding.

An accidental cross-worker scratch-manifest write is preserved as a setup mistake.
Independent read-only provenance audit0 finds mapping byte-identical to retained
metadata and never used by the original probe; no producer input/result changed
or rerun. A coordinator size/path confusion was withdrawn, not a product failure.
Future scratch writes use distinct BUILD/EVIDENCE-prefixed exclusive directories.

Coordinator now grants implementation GO ONLY for the exact247-line contract plus
these independently derived resource witnesses. Build owns flake/new CUE2; evidence
owns ONLY new instruction_policy.rs; coordinator owns docs/integration/regeneration/
all release proof. Old CUE/bridge/TWELVE Rust helpers/guards remain unchanged.
Current COMPLETE uppers3402 and2995 INCLUDE ALL docs400/380 and UNSPENT300/260;
accepted under THIS3500 allowance, not guaranteed fit. Measure full natural delta
EARLY plus outstanding docs/UNSPENT repairs BEFORE expensive validation. STOP FIRST
credible excess/identity ambiguity/unresolved failure; no advance reserve spending,
assertion relief or reduced composition proof. Cross-reviews/TWO final ENTIRE-tree
GOs and every execution/source/provenance/sandbox/CI/merge gate remain mandatory.

## Early budget stop and bounded reconciliation

Pinned formatting exposed Rust1529 versus forecast1200: credible whole3731>3500.
BOTH workers stopped BEFORE Cargo/builds. Immutable build06a307c9 has775 changes;
Rustaa9d316c has1529, total CODE2304. Original stop receipts remain, not relabelled.
Coordinator read BOTH complete read-only reconciliations and inspected frozen code.
Completed CUE10/constructor118 replace projections, not unexecuted proof; conserved
relocation is already counted. Highest complete upper is now2304+known remaining
code450+ALL docs400+UNSPENT repairs300=3454. No old smaller estimate/midpoint or
matrix deletion supplies the fit. Known gaps include new full-cut source effects,
real typed/assembly controls, native member/shape/target negatives and formatting.
At that checkpoint the coordinator resumed ONLY those identified obligations
under the unchanged contract, not validation. That decision required retaining
both saved full composition matrices; it did not authorize proof reduction or
advance reserve spending.
The plan required re-measurement before execution and a stop at the first credible
excess, identity ambiguity or failure. The narrow46 margin was not a guarantee of
final fit. The merged outcome is recorded above.
