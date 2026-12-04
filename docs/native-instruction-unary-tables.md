# Native instruction unary tables / bounded string templates (#238)

> **Historical delivery record.** The unary tables and bounded string templates
> shipped in [PR #239](https://github.com/kolohelios/cuestacean/pull/239), commit
> `2d316380e58798e5fd0b6ec9d1b15a0986cc1587`. The Go-built whole-policy dependency
> below describes that partial cut. See the [current policy DATA contract](native-instruction-lowering-policy.md).

## Actual dependency and delivery boundary

After #236 five complete policy DATA inputs/three compiler construction paths are
native. The remaining instruction/evaluator policy uses runtime::\(method) inside
finite map comprehensions, plus SEPARATE multiline/module/default/reused-R blockers.
Select ONLY its unary module: original Unary literal map, two CUE comprehensions,
ten aliases and unaryRuntime case. Full instruction policy remains Go-built; no
sixth complete policy, fourth compiler, general string interpolation/defaults/
schema/PROGRAM/six-seed/self-hosting claim. #175 remains OPEN.

Read-only actual-source module exports2107 bytes with pinned Go, identical to the
merged policy projection. The #236 native binary rejects it as unsupported string
escape/no JSON. This is feasibility/regression evidence only, NEVER constructor
seed or captured expectation. Preserve executable CUE interpolation; no preexpanded
method tables, jq semantic projection or opcode/filename/source-name privileges.

## Exact new class and private interfaces

Extend ONLY pure TEMPLATE values within the existing #234 sole-member field
comprehension class. Add a quoted string with exactly ONE raw interpolation:

    "constant prefix\(iterator)constant suffix"

Iterator is exactly the key or nonblank value binder, both known strings because
source remains a lexical let -> direct duplicate-free literal-STRING struct.
Empty affixes allowed, including exact "\(iterator)" as a TEMPLATE VALUE. Decode
literal prefix/suffix with the existing ordinary-string escape rules; no conversion
of bool/numbers/bytes, expression/selector/function/whitespace placeholder, multiple
placeholders, multiline/hash/bytes strings or outer reference/capture. Reject bad
body syntax eagerly even for empty maps/unselected syntax. Ordinary escaped literal
backslashes/comment text/unicode escape spellings MUST NOT activate interpolation.

Dynamic field labels remain EXACT "\(key)" with empty affixes; no affixed/value/
computed label admission. Any interpolation token outside a comprehension template
VALUE or that exact key label remains Unsupported. Preserve the inherited exact
empty-affix interpolation spelling's Syntax("literal inequality operand") category
inside a literal inequality; newly tokenized AFFIXED inequality operands remain
Unsupported, not Syntax. This exception admits no new interpolation/inequality form.
All prior source/iterator/
collision/initializer/unused/cycle, definitions/marked whole-document exclusions,
item/depth/token/source/syntax/materialized/copy/output caps remain. No general
runtime environment, changed default admission or error-triggered Go fallback.

Concrete private interface, to resolve in focused review BEFORE implementation:
- Lexer yields Token::Interpolation{prefix:String,name:String,suffix:String}, with
  literal segments decoded and raw one-placeholder syntax validated. Replace or
  adapt KeyLabel privately; ordinary Text behavior unchanged. Never regex-replace
  entire source or interpret escaped backslashes as syntax.
- Parser exact-key-label guard requires empty affixes/name==key. Template value
  resolves name to StringSlot::{Key,Value} locally; unknown/blank/outer names reject.
  New Template::Interpolated{prefix,slot,suffix}, no unresolved lexical edge/body ID.
  It is ONE bounded template syntax node and ONE generated literal Expr per row,
  same height as a literal. String segments are bounded token DATA, not general Expr.
- Instantiation substitutes the selected original row string directly between the
  two decoded affixes. No intermediate concatenation/snapshot/cache/environment.
  All original sources still prevalidated before ANY lowering, as #234.

Accounting: keep old non-interpolated work EXACT. Each interpolated node costs
ONE existing instantiate visit PLUS TWO segment-append steps, including empty
segments, charged BEFORE operations. Thus preparation per comprehension is
3 + rows*(3 + T + 2*I), where T counts template nodes and I interpolation nodes;
ordinary evaluation continues the SAME lowerable4096 ledger. Root n-row scalar
interpolation witness total7+13n (old direct scalar variable stays7+11n).
Original/template/generated syntax cap2048 has no refunds; interpolation is one
source template/one generated scalar, not three output nodes. Depth32/items64 remain.

Compute prefix.len + row.len + suffix.len with checked arithmetic, charge the FULL
result bytes to the shared copied-string64KiB allowance BEFORE allocating capacity,
then append three segments directly. Ordinary evaluation charges subsequent copies
again. Source decoding bounded by existing combined64KiB, final encoding64KiB.
No per-segment/row/case counter reset, uncharged rendered temporary or raised guard.
Public export/Error ABI unchanged; no suppression/stack/recursion overrides.

## Canonical raw owner and actual consumer

New bootstrap/instruction-unary-tables.cue: ordinary explicit-brace root, original
Unary literal let and BOTH original CUE comprehensions, aliases10/unaryRuntime case.
Instantiate ONLY its one use of literal V as original try(group(lower(value))) DATA.
No preference/definitions/schema/version. Native-policy-package.cue unchanged.
Raw cut TWO files. No source scraping/hand-expanded methods or Rust emission.

Original lowering-fragments.cue removes Unary let/unary alias comprehension/full
unaryRuntime body; requires all ten aliases and unaryRuntime via `_` within existing
#InstructionLowering:#LoweringPolicy. Retain Binary/its TWO Go comprehensions/V for
listSlice/all other helpers/default R/module statements/header EXACTLY. All actual
raw contexts (left-twice/reverse) remain live; fixed native unary DATA is not used
to freeze any unrelated preference. Go loads table provider BEFORE evaluation/context.
Independent raw oracle loads raw unary CUE instead of materialized table DATA.
Check actual schema names/default/ALL overrides before GO; no original-owner-assisted
comparison substituted for replacement bridge completeness. Missing11 required unary
slots with all other original body present => Incomplete/no JSON, not setup failure.

New native-instruction-unary-tables package/check: exporter selected NINE files
(file count unchanged; binary/derivation identities legitimately change), raw2 only.
Go/full schema/full bundle/executor/compiler/oracles/generated/goldens/expected absent
from construction. Tools absolute/readable/executable BEFORE cleared env, owned HOME,
unusable PATH; repeats/64KiB publication guard. JSON remains build-only. No new
Rust consumer/provider environment ABI. Five COMPLETE native policies/three isolated
compiler paths remain; this is only partial instruction DATA feeding existing Go.

## Independent evidence / ownership / gates

Kernel/build owner ONLY spec-export/src/{model,parser,comprehension}.rs, flake.nix,
new instruction-unary-tables.cue and lowering-fragments.cue. No Cargo/dependencies/
lib/eval/bindings/executor/façade/schema/composer/CLI edits. Evidence owner ONLY new
tests/string_templates.rs and instruction_unary_tables.rs; existing
map_comprehensions.rs ONLY if a newly admitted template spelling needs explicit
reclassification (no either-category weakening). Coordinator docs/projection/source/
integration/full graph/validation/CI. At most2 stable-main isolated workers; saved
handoffs immutable, fixes/overlays NEW children, integrate ONLY owned paths.

Complete independent arbitrary prefix/key/value/suffix and whole ten-alias/case
expected trees, not native/Go/scratch capture. Existing101 tests/four profiles stay.
Mandatory Cargo native CLI + existing pinned cue/jq discovery/absolute readable
executable validation before clear-env; setup failures never semantic negatives.
Both file orders/renamed binders/keys/methods/escaped and unicode/control strings/
empty affixes/maps/negative eager syntax/outer capture/all old field/default guards,
independent reuse/recovery. Exact shared work7+13n vs7+11n, cumulative syntax/depth/
items/copy/encoded/source/token limits; zero rows must not hide malformed templates.

Actual instruction compiler verifies complete policy/all evaluator and six driver
goldens/left-twice+reverse/compiled adversaries; key/method/affix raw variants ->
native DATA -> Go full policy -> COMPLETE independently predicted Rust. Emission
not execution except retained compiled controls. Native DATA invalid opcode/shape
schema+typed no Rust; schema-accepted quoted-name unbound-get DATA typed unknown-
binding/no Rust. Native DATA success is not policy schema evaluation.

TWENTY checks/SEVENTEEN packages actually build AND rebuild, full Rust/default strict
all-target Clippy debug-release, exporter/four profiles,135 research/four profiles,
BOTH genuine façade matrices/fresh modules/separate drv^* rebuilds. All249 JSON/
12builders/old DATA/generated Rust unchanged; core8-9/scanner7-8/experimental/other raw
cuts exact (exporter stays9, changed binaries/ctor IDs expected). Fresh FOURTEEN
recursive derivation AND full --requisites --include-outputs retained inventories
exclude current Go CUE/source outputs+drvs/full bundle/legacyjoined/executor/BOTH
oracle outputs-drvs/provider env from native construction. Core feature Go-free,
scanner PROGRAM/source-feature Go-backed verification ONLY. Source projection
outside quoted data only except documented one literal V instantiation; preserve
Apache/applicable notices. Pinned preflight/whitespace/links, two immutable cross+
final exact-tree reviews, workers retired BEFORE PR, protected exact-head rebase
auto-merge and required CI watched through confirmed MERGED. Linux x86_64 only.

Implementation GO: BOTH independent focused semantic/resource/lexer/interface and
source/consumer/evidence reviews approve the exact class, private interfaces,
raw-backslash/decoded-affix separation, one syntax/scalar node, shared work/copy
formula, checked pre-allocation charge and source/consumer ownership. Actual schema
canonical/left-twice/reverse comparisons and eleven-slot missing-provider probes
match without original-owner assistance. Coordinator GO permits ONLY this scope;
immutable implementation/final reviews and all release gates remain. Approximately1500
coherent changed lines; pause for ambiguity/validation rather than expand syntax,
raise guards, delete proof or claim full instruction policy/default closure.

## Completed local evidence

Kernel/raw handoff73e4c3d9, consumer-proof childaf4b1072, testsd3c828cf preserve
immutable parents. Review fixes6bcfc06a/95f6e8e4 add five tests-only CUE inputs and
pin inequality categories without new successful admission or constructor broadening.
109 exporter tests EACH four profiles/strict all-target Clippy pass; full Rust/default
all-target Clippy debug-release and135 research groups/four profiles pass. BOTH
genuine façade matrices/fresh modules and separate drv^* rebuilds pass; TWENTY checks/
SEVENTEEN packages actually build AND rebuild. Pinned preflight13/13 (7 skipped),
1365-file whitespace/600 relative links pass. Earlier superseded compile/diagnostic/
missing-test-input runs are not counted as passed final validation.
All249 JSON/12 builders/old native DATA/generated Rust unchanged. Strict original
source projection retains Unary map/two comprehensions/case plus one literal V
instantiation/eleven required slots only; Binary/V/default R/module/header unchanged.
Exporter9 source `/nix/store/minz58icwzmvwadrq437ilx1bp119qay-source`, unary raw2
source `/nix/store/ak5kdl6n50rc8na23cljg8rdl9rmvidf-source`; canonical2107 bytes.
Fourteen fresh recursive/full inventories MATCH retained inventories/exclusions;
native unary1407 derivations/3392 full paths, joined seed1453/3513. Core feature graph
Go-free; scanner source-feature graph positively Go/source/bundle-backed verification
ONLY. Five complete native policy DATA inputs/three isolated compiler paths remain;
full instruction policy construction and joined seed still Go-dependent. #175 OPEN.

After [#248 module text extraction](native-instruction-module-text.md), Go-only full
policy verifier/oracle helpers additionally load the concrete raw text definition
(or the imported native helper). The unary constructor remains its exact original
raw TWO inputs; no header/footer dependency is added to unary DATA construction.
After [#252 Binary extraction](native-instruction-binary-tables.md), Go full-policy
helpers independently export/import the default-free raw Binary tables and validate
the isolated required helper before policy composition. This is verification-only;
unary raw2/exporter9 and all unary constructor identities remain unchanged.
