# CUE-owned IR-to-Rust lowering

Canonical `lowering.json` is now [complete native policy DATA](../docs/native-instruction-lowering-policy.md):
Core/Unary/Group/Runtime/Module and explicit version wiring assemble disjointly.
All six canonical compiler-policy inputs are native DATA. The
[instruction compiler constructor](../docs/native-instruction-codegen.md) supplies
`bootstrap-codegen` to the joined seed without the mixed export bundle. The full
executor build still uses that bundle for Go-backed raw overrides, schemas and
PROGRAM exports; see the [bootstrap checkpoint](../docs/bootstrap-status.md).

[`lowering-fragments.cue`](lowering-fragments.cue) defines executable expression
lowering for the evaluation instructions, including scalar equality/inequality.
The [native unary module](../docs/native-instruction-unary-tables.md) retains the
original Unary map/two CUE comprehensions, including `runtime::\(method)` string
substitution. It supplies ten aliases/one case to the complete native policy DATA.
The [native Binary tables](../docs/native-instruction-binary-tables.md) likewise
supply eleven aliases and the select expression, without changing the operand/
concat shell or reused-R preference. Its isolated Go helper must export completely
BEFORE full policy composition; otherwise the policy schema can fill missing
select.op. Both native constructors remain schema/Go-free; full policy/default
constraints and actual schema checks stay separate.
The [native right-field input](../docs/native-instruction-right-field.md) separately
supplies R's original scalar preference. Its isolated completeness check runs before
any policy context: a context could otherwise fill all nine missing uses. Raw
refinements reload the same unresolved owner after that check. The
[native R wrapper](../docs/native-instruction-right-operand.md) now consumes whole
independently native Right DATA; per-use contexts remain Go-owned. The separate
[operand-case source boundary](../docs/instruction-operand-cases-boundary.md) owns
L/eight original bodies once, gated after Right/R before full composition. The
[fresh native publication](../docs/native-instruction-operand-cases.md) constructs
that unchanged whole Group from whole native R120 DATA and a sole-root companion;
canonical Go imports whole4549-byte DATA. Raw contexts reload SAME unresolved
Right/R/Group owners. No native reuse/default support or full-policy closure follows.
The [native module-text input](../docs/native-instruction-module-text.md) separately
constructs the original header/footer literals. The Go consumer imports that JSON
under the required closed helper and retains header + newline. The separate
[native cursor-control inputs](../docs/native-instruction-module-controls.md) supply
canonical first/step preferences; raw overrides load BOTH unresolved default owners
before context, not selected constants. Raw context composition remains Go-backed.
The Text-only milestone admits LF multiline
literal VALUES without backslash syntax, not native concat/default/module solving. [`lowering.cue`](lowering.cue)
selects the normal program. CUE chooses runtime calls, constructor layout,
recursive instruction-field selection, grouping and Result propagation.
`bootstrap-codegen` no longer contains a per-instruction emission match. The
[Pratt compiler backend](pratt-lowering.md) now reuses this same machinery for
numbers, predicates, statements and the generated parser-driver wrapper. The
[unification backend](unify-lowering.md) now also uses it for solver-control
emission and lexical binding layout. The [AST-builder backend](ast-lowering.md)
also uses it for constructors and ownership selection from checked native facts.
The [scanner backend](scan-lowering.md) adds scoped rendering and branch simplification.

The production generator now uses a **compiled CUE lowering driver**, not the
policy interpreter. `bootstrap-lower-codegen` compiles validated policy expressions
to Rust calls into a shared checked rendering kernel. The reference interpreter
uses that same kernel for seeds and explicit custom policies. This is not full
generator self-hosting: [complete driver source emission is CUE-owned](meta-lowering.md),
but typed decoding, canonical metadata projection, reference execution, checked
rendering and safety guards remain Rust. The policy's [module statement program](module.md) now owns
outer boilerplate and rule traversal as well. Go CUE still checks raw policies;
the original compiler migration preserved source-language/evaluator behavior.
The subsequent [shared AST evaluation budget](evaluation-budget.md) deliberately
adds runtime visit/depth limits: CUE owns entry-wrapper/context propagation source,
while native counters enforce bounds. It is separate from lowering/compiler fuel.

## Typed policy

`#LoweringPolicy` version 1 maps opcode strings to expressions. Optional one-hop
`aliases` reuse canonical cases without modifying the input node; collisions,
unknown targets/chains/duplicates reject eagerly. Cases plus aliases total ≤64.
The exclusive-bound extension factors nine unary runtime calls through one
canonical template plus aliases and `select(op)`. CUE owns all fixed method
names/grouping/Result layout; old rendered Rust stays unchanged. This avoids
exceeding the unchanged 512-original-JSON-value policy guard. The checked
arithmetic calls (difference/product/divide/modulo/quotient) now share a binary template
through the same existing aliases/select mechanism. Fixed CUE method names,
operand selection, grouping and rendered Rust stay identical; sum retains its
separate selectable-right-child alternate.

| Operation | Meaning |
| --- | --- |
| `path {value}` | Emit a fixed policy path, e.g. `runtime::Value::Int` |
| `call {path, args}` | Render a fixed function/constructor and ordered arguments |
| `ok {value}` | Wrap an expression in `Ok::<_, Error>(...)` |
| `group {value}` | Parenthesize an expression |
| `try {value}` | Append Rust `?` |
| `lower {field}` | Select a child instruction and recursively run this policy |
| `string {field}` | Read a string and quote it with Rust Debug escaping |
| `boolean {field}` | Read a bool and emit its literal spelling |
| `text {value}` | Append trusted target-source text |
| `concat {parts}` | Ordered concatenation with no separator |
| `unsigned {field}` | Stream a u64 as exact decimal |
| `signed {field}` | Stream an i64 as exact decimal |
| `list {field}` | Lower each array child with the selected driver/shared budget |
| `ifEmpty {field, then, else}` | Select a branch using array emptiness |
| `join {field, separator}` | Lower array children with trusted separators (≤128 bytes) |
| `ifZero {field, then, else}` | Select a branch using a u64 zero test |
| `select {field, cases}` | Select one trusted expression by string-field value |
| `bind {name, value, body}` / `get {name}` | Lexically cache/copy one rendered value |
| `ifEqual {left, right, then, else}` | Compare rendered operands, select one branch |
| `ifTrue {field, then, else}` | Select one branch using a bool field |
| `bytePattern {field}` / `charPattern {field}` | Bounded sorted Rust pattern rendering |
| `identifier {field, snake?, upperFirst?}` | Checked ASCII component; mutually exclusive snake/initial-capital styles |

The instruction is the current input to every expression; recursive `lower`
changes that input to the selected child. There is no native sum/product/etc.
case tree behind these operations. The existing typed instruction decoder still
validates the entire rule document before policy execution, even if a policy
ignores some fields. Every policy template is validated, including unused cases.
Bindings have checked lowercase ASCII names (1..64 bytes), with eager lexical
reference validation and scoped shadowing; child opcode dispatch starts fresh.
See the scanner backend contract for pattern bounds and exact evaluation order.

Paths originate only in the trusted implementation policy, never instruction
string fields. They allow ASCII identifier segments separated by `::`, not raw
Rust snippets. This is lexical validation, not Rust name/type resolution;
the downstream compiler checks those. Policies are executable compiler inputs,
not a security boundary for compiling untrusted implementation code. Instruction
strings cannot become paths or unchecked Rust source. The explicit `identifier`
operation is a bounded ASCII component exception, not keyword/name/type resolution;
CUE supplies its surrounding syntax and Rust checks the result. Both style
flags default false and conflict eagerly, including unused templates. Upper-first
changes only the initial ASCII byte; see [identifier rendering](identifier-rendering.md). Fixed
`text`, like module `text`, is instead trusted implementation source and may
contain arbitrary Rust syntax; it is not subject to the path grammar.

## Limits

- A streaming structural check counts original JSON values, including overwritten
  duplicates, before typed decoding. Original-text decoding then rejects duplicate
  record fields and case keys; generic JSON maps cannot erase that evidence.
- A policy has at most 512 JSON nodes and 32 levels, counting the root. It has
  1–64 canonical cases, with cases plus aliases ≤64; keys are 1–64 bytes,
  selectors 1–128 bytes and paths at most 128.
  Nested `select` maps have the same case/key limits and eager validation.
- Each instruction lowering shares a budget of 4096 dispatch/expression steps,
  at most 64 instruction levels, 128 combined dispatch/render frames, and 1 MiB
  rendered bytes, including intermediate copies. Duplicate-child expansion cannot reset these budgets.
- Selected string values are limited to 64 KiB before allocating quoted output.
  Debug quoting writes directly through the byte budget, without an uncharged
  quoted-string temporary. Output-budget checks precede appending. These are bootstrap bounds, not
  comprehensive hostile-input hardening. Module assembly has its own cumulative
  output/step bounds; see the [module contract](module.md).

## API, seeds and evidence

`generate(rules)` uses `compiled_lowering::Compiled` under the default
`compiled-lowering` feature. `generate_with_policy(rules, policy)` and the optional
`bootstrap-codegen <rules.json> [lowering.json]` override use the reference engine.
`lowering::generate(policy)` / `bootstrap-lower-codegen <policy.json>` compile a
policy to a complete Rust driver using the CUE meta compiler. An optional second
CLI argument selects an alternate compiler policy, which must handle the whole
`driver` metadata root; there is no native header/module fallback. ONE compiler
context now covers all cases, shell and module statements (4096 steps, 128 combined
frames, 1 MiB including copies). This intentionally replaces per-expression resets
and uncharged native assembly: otherwise-valid combined policies can fail emission.
The meta contract describes self-regeneration and compiled alternate-policy evidence.
Both compilers return before printing partial source.

Generated matches own opcode dispatch and expression sequencing; recursive
`child` calls retain the selected driver, including alternate policies. The
shared native `Context`/`Call` kernel owns lexical rendering, field projection,
quoting, ordered argument append and guards. Interpreted and compiled execution
charge each dispatch/expression, delimiter and intermediate copy identically.

Six native compiler seeds build with `--no-default-features`, excluding generated
lowering, semantics and frontend. The seed rule generator interprets fresh
**native policy DATA from the Go-backed bundle**; it does not contain a
handwritten instruction policy. Seeds generate normal/alternate lowering and assembly drivers and all evaluator/frontend
Rust before the final default-feature build uses compiled lowering. The final
compiled generator regenerates the same evaluator bytes in drift checks.

`compiled-lowering` is independent of `semantics`/`source`; semantics-only and
compiler-only profiles do not require the compiled driver. Sandbox feature
checks remove all lowering drivers before checking semantics-only binaries.
Exports depend only
on CUE sources, never seeds or committed Rust. Both sandbox stages delete staged
JSON/Rust first. JSON remains build-only and Rust goldens stay committed.

The normal policy reproduces all existing evaluator modules byte-for-byte.
`lowering-left-twice` changes only sum's right-child selection to lower the left
instruction twice. Normal rules plus this policy produce exactly the existing
`evaluation-left-twice.rs` module, whose compiled tests independently expect 40
instead of 42. Nix regenerates, compares and compiles that policy-produced module,
not merely a string snapshot. Tests also cover all opcodes independently, literal
escaping, duplicate/unused-invalid rejection, exact structural boundaries,
shared expansion limits, determinism and CLI policy failures. A compiled
adversarial policy checks escaped case/selector strings and empty calls. Fixed
frame/byte-boundary tests pin acceptance, unwinding and delimiter-vs-field-error
precedence independently of interpreter/compiled agreement. Reverse assembly
has its own compiled evaluator golden, without changing the normal evaluator
artifacts.
