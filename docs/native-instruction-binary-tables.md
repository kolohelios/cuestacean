# Native instruction Binary tables

> **Historical delivery record.** The native Binary table cut shipped in
> [PR #253](https://github.com/kolohelios/cuestacean/pull/253), commit
> `1464e6700c90faae93292cb0d9ae2c7a02e9e884`. See the [native Runtime delivery](native-instruction-binary-runtime.md)
> and [current policy DATA contract](native-instruction-lowering-policy.md).
> Isolated Go validation prevents `select.op` backfill; it is not a native input.

## Selected actual dependency after #250

Move ONLY the original eleven-row Binary map and TWO CUE comprehensions (eleven
aliases and the binaryRuntime select expression) into native partial DATA. Existing
#234/#238 capabilities suffice: NO Rust/parser/evaluator/admission/ABI/Cargo changes.
Keep L/R/V, every reused-R preference, binaryRuntime concat/operand shell, all other
cases/module controls/text and full policy/schema construction unchanged in Go.
FIVE complete policy DATA inputs/FIVE independently native compiler binaries remain;
#175 remains OPEN, no reuse/default/closure/PROGRAM/schema/self-hosting claim.

Read-only original-derived probe constructs1429-byte native DATA with CURRENT
exporter9/raw2 and independently matches pinned Go JSON. Go helper embedding plus
native import matches original canonical/left-twice/reverse FULL sorted policy JSON.
Alias embedding changes Go presentation order only; production already canonicalizes
with jq-S. No observation/captured Rust/JSON/expected/oracle output is a seed.

## Source and consumer interface (review before implementation)

NEW bootstrap/instruction-binary-tables.cue: ordinary explicit-brace root with the
original literal let Binary map, aliases comprehension and select expression,
fields aliases and select. Select stays {op:"select",field:"op",cases:{for ...}}
with ORIGINAL key/method interpolation. Raw TWO files = this source plus unchanged
native-policy-package.cue. No definitions, preferences, split/preexpanded method
answers, source scraping, jq construction projection, filename/opcode privileges.
Use original closed literal strings; current work/syntax/copy/source/output/depth/
item guards unchanged, no reset/refund/raised guard/stack/lint/cfg suppression.

Bridge removes ONLY original Binary let, alias comprehension and select expression.
Add REQUIRED Go-only #InstructionBinaryTables:close({aliases:close({...}),select:
close({op:string,field:string,cases:close({...})})}); aliases requires ALL11 names
as string, select cases requires ALL11 names each close({op:string,value:string}).
Exactly35 required scalar slots (11aliases +2selector fields +22case fields). NO
literal defaults/constants supplied by schema. Embed helper.aliases inside existing
aliases struct, preserving native unary slots; binaryRuntime.parts[0] becomes
helper.select. Preserve EVERY other original source token including R/default/use
sites, concat order, punctuation, L/V, module text/control references and cases.
Go embedding of closed helper aliases must still admit existing unary aliases.
IMPORTANT actual probe: without separate validation, #LoweringPolicy fills a missing
select.op with its singleton "select"! Therefore ALL Go consumers MUST first cue
export schema.cue + bridge + placed helper -e '#InstructionBinaryTables', with NO
full-policy selector/context loaded, discarding successful stdout. This isolated
helper has only required strings, no supplied op answer: missing slot eval succeeds
but export fails/no JSON. Only after this stage succeeds may full policy export run.
Wrong types/extras likewise fail before consumption. This is Go-CONSUMER validation,
never native construction or semantic projection/seed. No retry on stage failure.
Verify actual closedness/extras and phase precedence, not struct-merge assumptions.

Canonical Go consumer imports whole native JSON via cue import -p bootstrap
-l '#InstructionBinaryTables:'; no semantic JSON projection/reconstruction.
RAW oracle independently cue-exports the SAME original table CUE with Go, then
imports that JSON under the SAME helper, runs the SAME isolated completeness stage
BEFORE full policy/context. This table is
fully concrete/default-FREE: Go-only export/import is verification, NOT a constructor
seed or unresolved-default substitute. No general late table refinement claim.
ALL actual unresolved R/first/step preference owners still load BEFORE contexts;
never replace those with selected defaults, retry/fallback or pretend materialized
preferences refine. Canonical/left-twice/reverse and BOTH mixed cursor states stay
byte-identical. Table Go oracle must not load old inline Binary owner as assistance.

NEW native-instruction-binary-tables package/check: exporter9 and exactraw2 only,
clear-env absolute regular/readable/executable tools first, owned HOME/unusable PATH,
repeat/both orders/64KiB publication, build-only instruction-binary-tables.json.
NO Go/CUE source/source drv/fullbundle/executor/legacyjoined/BOTH oracle outputs+
drvs/provider environments/expected/goldens/generated inputs in construction.
Both independent Go table export/import and full policy/compiler controls remain
verification ONLY and never feed native construction.

## Ownership and independent evidence

Kernel/build owner ONLY new raw table CUE, lowering-fragments.cue, flake.nix. ZERO
Rust/CLI/façade/Cargo/schema/composer changes. Coordinator docs/original-derived
projection/integration/source/artifact/graph/fullvalidation/CI. Evidence owner NEW
spec-export/tests/instruction_binary_tables.rs; OLD instruction_unary_tables.rs,
instruction_module_text.rs,instruction_module_controls.rs ONLY necessary Go-oracle
binary-provider setup/include/input lines; old assertions/expected values untouched.
No duplicate source map/native answer seed for old helper setup: standard Go raw
export/import as above. Mandatory Cargo native CLI/existing Cue-jq tools absolute
REGULAR/readable/executable BEFORE env-clear; setup failure not semantic negative.
No new compiler-provider ABI. Full spec-test source includes raw table source.

Independent COMPLETE11 aliases/select expression/cases tree, both file orders,
repeats/nativeCLI/pinnedGo/renamed binders, generic arbitrary keys/methods/affixes,
source-only actual method/affix changes and key SWAP (existing required slots stay
present). All source effects must reach full policy and COMPLETE independently
predicted tiny Rust. Canonical/left-twice/reverse/mixed states preserve actual
scoped R effects: only sum's right becomes left, other R consumers remain right.
Missing provider/ALL35 scalar slots individually => Incomplete/no JSON (eval
successful on the ISOLATED helper), wrong type/extras => schema rejection. Retain
an explicit counterfactual showing that bypassing the isolated stage can backfill
missing select.op; the actual consumer must stop at the failed stage/no full output.
Malformed opcode/shape must fail full Go schema/no JSON. Separately Go-schema-
accepted unknown alias target and129-byte selector field must reach typed compiler
exit2 EMPTY stdout; verify actual categories before claiming them. Do not call a
Go-schema rejection a typed failure. Do not invent an unbound-get witness through
this deliberately fixed35-slot shape;
retain all existing independent binding/unused-template negatives unchanged.
Selected table data has no preferences; no invented default-state proof.

Retain all123 exporter tests, run added tests/four profiles+strict all-targetClippy4.
Full real instruction policy/evaluator/six-driver/escaped/adversarial/compiled
semantics goldens preserved. No generated source/fixture/Go/native result supplies
construction/independent expectations. Guard/error/recovery evidence uses existing
class, no language extension or weakened old boundary assertion. Required interface
probes include the helper's closedness under alias embedding and missing-slot phase
(eval/export/typed), with valid setup distinguished from semantic negatives.

## Gates and receipts

TWO independent focused source/consumer/semantic/resource and independent-evidence/
closedness reviews + explicit coordinator GO BEFORE edits. Max2 stable-main isolated
workers, distinct ownership; immutable saved handoffs and NEW-child fixes/overlays,
never amend/rebase onto mutable coordinator, integrate ONLY owned paths. Cross+
final immutable exact-tree reviews; retire workers/workspaces BEFORE PR.

Approx<=1500 additions+deletions incl raw moves/test/docs; pause rather than compress
proof or widen scope. Existing exporter9 source/ABI/identity unchanged, all four
façade source/test cuts and six binary names/origins unchanged. All249 JSON/12builders/
old DATA/generated Rust byte-identical. Twenty old NONDEFAULT package IDs should
stay stable; only exports among the21 baseline packages legitimately changes.
BOTH Go oracle PACKAGE IDs stable (verification/full executor/legacy IDs may change).

25 named checks/22 NONDEFAULT packages,47 namedattrs/46 expected unique derivations:
capture actual drv paths ONCE then BUILD AND REBUILD SAME explicit drv^* roots;
confirm actual unique count, never infer from discovery/cache totals.19 fresh
recursive derivation AND full --requisites --include-outputs retained inventories/
CURRENT exclusions above; all FOUR genuine feature matrices plus separately rebuilt
EXACT feature roots matching refreshed discovery. Core/unifier/Pratt generation
Go-free; scanner source-feature positively Go-backed VERIFICATION ONLY.
Full executor/default debug-release strict all-targetClippy, exporter4profiles,
research135four, both old boundary4groups EACHfour. Pinned fullpreflight/whitespace/
relative links, protected exact-head rebase auto-merge and required CI watched to
confirmed MERGED. Linuxx86_64 only. No pending/timedout/canceled/setup attempt counts
as pass/semantic negative; fixes preserve evidence and final roots/inventories refresh.

Implementation GO: BOTH independent focused reviews approve the refined exact
source/consumer interface. Each independently confirms native1429-byte DATA/full
canonical-lefttwice-reverse comparisons, all35 isolated missing-slot phases/35 wrong
types/five extra-field levels, closed alias embedding, genuine missing-select.op
backfill counterfactual and Go-accepted/typed-rejected alias-target/129-byte selector
controls. Coordinator GO authorizes ONLY the owned paths above. Mandatory fail-stop
isolated helper validation in EVERY consumer, default-free table-only Go oracle,
unchanged R/other preference ownership and ALL final source/profile/graph/actual
captured-root/immutable review/CI gates remain. No semantic/resource/API extension.

## Local evidence

Kernel923a4e2/receipts9dea759, tests6984dc9/Cell126bcf2/fixture97e99cb integrate
as0ac7874/d3e3eba. Cell import and a generic iterator/field collision were corrected
in immutable test children, not native semantics or expected answers. Independent
source projection recovers the original Binary map/TWO comprehensions exactly and
ALL old bridge bytes outside the new35-type-only helper/three documented replacements,
including EVERY L/R/V/preference/reuse/concat/module/case token. No Rust production,
parser/evaluator/admission/Cargo/ABI/guard changes. All old test assertions retained.

130 exporter tests (123 retained+7 new) EACHfour profiles/strict all-target Clippy4,
full executor/default debug-release strict Clippy,135 research groups EACHfour,
both old boundary4groups EACHfour pass. Real compiler verifies Go-accepted alias/
selector-limit controls with exit2 EMPTY stdout; Go opcode/shape failures remain a
separate phase. All35 missing slots eval-success/export-failure,35 wrong-types/five
extra levels, bypass select.op backfill and all FOUR consumer fail-stop probes pass.
Complete independent source-effect tiny Rust/each variant source/DATA/full-policy/
raw-oracle pair and mixed cursor pairs retained verifier-only. Initial Cell/fixture
failures and120/600-second interrupted runs excluded; completed explicit reruns pass.

47 namedattrs=25checks+22NONDEFAULT packages/46 actual unique derivations captured
ONCE, SAME explicit drv^* roots built AND rebuilt. Pinned preflight13/13(seven skips),
1397-file whitespace/624 relative links pass.19 fresh recursive derivation AND full
retained inventories/exclusions pass; native Binary1407derivations/3392full paths.
Binary raw2 /nix/store/s8cbrxfapglibvhgzl2dyzgix266lqyh-source produces1429-byte DATA.
ALL20 old package IDs other than exports unchanged, including exporter9 and BOTH Go
oracle packages; exports/full legacy/verification IDs legitimately change. All249
JSON/12builders/old DATA/generated Rust/four façade source cuts/six origins unchanged.
Three native feature generators Go-free; scanner source-feature positively Go-backed
VERIFICATION ONLY. At this local checkpoint, separate feature rebuilds, refreshed
final identities/inventories/preflight, two immutable exact-tree reviews and
protected CI through merge were still release gates, not passes. FIVE complete native
policy DATA/FIVE native compilers and broader #175 obligations remain unchanged.

After [#254 right-field extraction](native-instruction-right-field.md), full Go
policy helpers additionally validate the isolated right input and reload its raw
unresolved owner before raw contexts. The Binary constructor remains exact raw2/
exporter9; right preferences/Go completeness never enter its construction closure.
