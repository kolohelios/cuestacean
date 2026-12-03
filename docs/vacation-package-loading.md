# Vacation package loading (#326)

The [vacation oracle](../infra/tooling/cli-parity/vacation_check.py) exercises the
unmodified module with both Cuestacean and pinned Go CUE. It compares full
JSON and silent vet success for City and Coast. Each of the seven mutations
checks the exit status, empty stdout, and an engine-specific diagnostic for
both commands. The nested sibling mutation reaches a conflict on
`vacation.nights` in Go but is unsupported in native file admission (duplicate
field); it is not a semantic parity pass. A separate admitted top-level sibling
literal control proves that both engines accept agreeing values and reject
conflicting ones across files. Native budget and day failures report an integer
bounds conflict without a field path; Go identifies the field and bound.

## Source discovery boundary

Package `export` and `vet` inventory the target directory inside the nearest
local module. Loading `.` from a package directory and loading its relative
path from the module root select the same files. Discovery skips directories,
files beginning with `.` or `_`, non-`.cue` files, and `*_test.cue` and
`*_tool.cue`. Explicit file operands do not use this filter. Eligible source
entries and module markers must be regular, non-symlink files. Source buffers
remain separate, in deterministic filename order.

## Declaration boundary

`package_sources::prepare` parses the module identity and every sibling's
package/import header. It requires one package name across the directory, keeps
aliases local to their declaring file, and returns the original buffers plus
body offsets. It does not parse or rewrite those bodies. Malformed declarations
report their source path and byte location rather than dropping a file.

For each entry or imported package, preparation also checks eligible files in
parent directories up to and including the module root, nearest first. It
rejects same-package ancestor files as unsupported rather than evaluating only
the target's files. An ancestor file with a recognized different package name
is ignored without parsing its imports or body. Empty or comment-only files,
and files beginning with an ASCII letter but not the `package` prefix, are
classified as anonymous and ignored. Other unrecognized prefixes (including
leading attributes) fail closed. Discovery never inspects directories
above the module root. The 4,096 directory entries, 256 source files, and 8 MiB
of reads (including module metadata) are shared across the target and ancestor
checks for each package, with the existing 1 MiB per-file and 128 ancestor-probe
limits.

The bounded profile accepts `module: "path@vN"` (or a domain-qualified
`module: "path"` with implicit `@v0`) and `language: version:
"vX.Y.Z"` (also with a braced language object), a named `package`, and single
or grouped imports with optional aliases. Names are visible ASCII identifiers;
paths are plain quoted ASCII components with no escapes, parent segments,
version or package suffixes on imports. The header consumes at most 64 KiB and
256 import specs per file. This is not the complete CUE declaration grammar.

Module admission accepts canonical numeric language versions through `v0.16.1`
(the native ceiling), independently of the module path's `@vN`. Newer versions
are rejected before body evaluation. Admission only covers the documented
language subset, not every feature of the declared version. Revisit this
ceiling when reviewing a Go CUE pin update; the oracle pin does not set it.

## Import resolution boundary

`package_graph::resolve` follows imports of the module's exact path or its
slash-delimited descendants. It preserves file-local aliases and reuses a
single package ID when two imports reach the same package. IDs follow
first discovery; a cycle fails with the importing file and path. Imported
package names must match the final import-path component in this profile.
External imports, aliases through directory symlinks, nested modules, and
imports under `cue.mod` are excluded. Only `list` is recognized as a standard
library identity; there is no filesystem or registry lookup for it.

The graph admits at most 32 packages, 1,024 import declarations, and 16 MiB of
retained source text (including the metadata held with each package), in
addition to the per-package limits. The resolver neither rewrites nor evaluates
bodies. The CLI uses it for [bounded local packages](cli-compatibility.md#local-packages),
then assembles ordinary sibling fields into one program for the existing evaluator.
In an import-free package, a file may consist of a single root struct with
unique ordinary labels and scalar literal values. Its fields participate in the
same assembly and resource limits as ordinary declarations. Mixed declaration
streams, nested or computed members, and definition-backed embeddings are not
admitted through this route. Explicit-file and provider parsing are unchanged.
## First imported-definition target

The [imported scalar oracle](../infra/tooling/cli-parity/imported_scalar_check.py)
uses the vacation module's unchanged `platform/policy.cue` and a small importing
package. `policy.#NightlyRate` is a constraint, not an already exported JSON
value. Both conjunction orders with a concrete rate succeed. Two references can
refine independently; an unrefined rate is incomplete, an out-of-range rate
conflicts, and a missing definition and unused import fail for distinct reasons.
Both native and pinned upstream CLIs run this matrix, including direct
refinement of the unchanged `#Currency` definition.

The package-body parser profile recognizes top-level `#Name` declarations and
contiguous `alias.#Name` references. A definition label retains its `#`, and a
reference gets an `importedDefinition` AST node with its alias and name. The
profile uses separate CUE-authored scanners; ordinary source, selectors and vet
schema parsing do not select them. The CLI selects this profile for importing
entry packages and their providers, leaving the import-free route unchanged.

## Scalar definition linking

Each use resolves through the importing file's alias to a local provider. The
linker substitutes the scalar constraint AST before evaluation; it does not
export a provider to JSON or cache a selected value. The entry package exports
ordinary fields only and cannot declare definitions. Scalar providers contain
only unique definitions of scalar literals, `int`,
`bool`, `string`, and scalar conjunctions. Literal integer bounds require an
explicit `int` in the same definition and cannot be exclusive at an empty i64
endpoint. Whole provider bodies must be admitted, even unused definitions;
definition syntax or reference errors are not skipped. A provider may also
contain exactly two distinct string literals joined by `|`, as in the original
platform's `#Currency`. A direct conjunction of that reference and a string
literal, in either order, checks membership before passing the refined literal
to the evaluator. A standalone top-level use is incomplete. Other choice
contexts, nested alternatives, duplicates, and marks/defaults are excluded.
The full definition charge still applies to every use, even when refinement
reduces the resulting AST to one node.

The 192-node linked entry allowance charges each expanded definition's nodes
in place of its reference node, and one MiB of compact definition AST bytes may
be copied cumulatively across all use sites. Each provider also has a shared
128-node source allowance across sibling files and a separate 192-node
linked allowance that includes source nodes, copies, and inserted
conjunctions. Unknown aliases, unknown definitions,
and unused imports fail before evaluation.

### Preferred currency fields

At the root of an ordinary entry field, `*"USD" | policy.#Currency` (or its
reversed form) selects the marked string if it already belongs to the imported
two-string definition. A single direct meet with a string literal may select
the other member instead, in either operand order. The linker charges the
imported definition before selection; the existing evaluator receives a
concrete string. In an imported record definition, a field may use the same
marked-string form against a two-string definition imported by that provider.
An open candidate that omits the field inherits the marked string; an explicit
literal must match one of the two members. A closed candidate cannot omit the
field. The linker retains the choice until the record meet and charges the full
imported definition. General nested disjunctions, other marked forms, and
general refinement across sibling declarations are not supported. In an imported
entry package, one sibling file may supply `outer: inner: value` for an open
candidate in a direct imported record meet. The inner field must be disjoint
from the candidate's fields, and its value must pass ordinary candidate
admission. The fragment is charged before assembly and cannot borrow the
importing file's aliases.

### Imported closed-record meets

A record field may constrain a concrete string to two or three distinct
literal choices, for example `mode: "train" | "car" | "flight"`. Without a
supplied member the field is incomplete; a wrong value or type conflicts.
These unmarked choices do not provide defaults or support general disjunctions.
A record field may also exclude one decoded string using `string & !=""` (or
reversed operands). The field remains incomplete without a supplied string.
Unqualified exclusions and chains of exclusions are outside this profile.

A record definition may use a direct `alias.#Name` reference as a field
constraint, including in a nested record. The imported definition must be an
explicit `int` with optional literal integer bounds. Providers are linked after
their dependencies; each reference uses the aliases of its own file. References
through a shadowed alias, imports not used in the file, and imports within list
elements or other expressions are excluded from this provider profile. The
provider node limit and graph-wide staging byte limit charge the expanded AST.

A definition may also be a record of scalar constraints, nested records, and
fixed-length lists, written as `{...}` or `close({...})`. The imported definition
closes its whole record tree, including records inside lists. An entry field
can meet it directly with a record of scalar literals and the same collection
shapes, in either order. Fixed lists must have the same length and match
positionally. A provider list may instead end in a typed tail such as
`[1, ...int & >=2]` or `[...{day: int & >=1}]`. A supplied fixed list must
cover the prefix, and each extra item meets the tail independently. Record
tails reject undeclared fields and may contain nested records and fixed lists.
A direct field such as `lodging: #Lodging`, or a tail such as
`[...#Activity]`, may name an inline record
definition in the same provider package, including a later or sibling file.
A tail can also meet that name with an open record containing one literal
integer bound, for example `[...(#Activity & {day: <=5})]`, in either order.
The target field must already constrain `int`. This adds a scalar conjunction
to the field without evaluating it until needed. In a direct list field of the
outer definition, `<=nights` can instead use a distinct outer field declared
as `int`. A demanded tail requires that field to be supplied as an integer
literal in the same candidate record. The linker resolves it separately for
each meet. A bare outer definition can also declare one uppercase-initial
binding of the form `let LastDay = nights + 1`, where `nights` is an unquoted
outer field constrained by `int` and optional literal integer bounds, such as
`int & >=1 & <=21`. The offset must be a signed 64-bit integer
literal. The binding must be used by a supported tail bound and does not
appear in the output. The sum is checked for signed 64-bit overflow only when
a tail position uses it. General `let` expressions, shadowing, and arbitrary
computed bounds remain outside this profile.
Alias chains, references
inside the target, and local references in other contexts are not supported. The provider-wide 192-node linked limit includes the resolved
copies, and at most 1 MiB of compact AST bytes may be copied during provider
linking across the graph. Omitted and prefix-only lists do not evaluate the tail. The 192-node linked entry and 1 MiB ledgers charge additional
tail copies before the linker emits them. At each level a `close({...})`
candidate requires exactly the same decoded ASCII labels at that level; a
bare `{...}` candidate allows omissions but not extra labels. An omitted literal
remains present, including inside an omitted subtree, while an omitted abstract
constraint must still become concrete for export or vet to succeed.

In a bare record, regular ASCII identifiers or quoted labels can be separated
by commas or line breaks. Bare-record syntax is package-only; the parser keeps
it distinct from `close({...})` until linking. The linker pairs leaves without
evaluating the definition on its own, and the generated evaluator checks each
scalar conjunction. The shared budget charges the full definition and one new
conjunction per matched scalar leaf. Bare imported record references, standalone open
records, open candidate lists, untyped ellipses, list-valued tails, typed
lists inside record tails remain excluded. An inline provider record may embed
one unmarked pair of flat record alternatives. The branches must share exactly
one field, holding distinct string literals, and must not overlap the enclosing
record's fields. Both branches are admitted and charged. The candidate must
supply the discriminator explicitly; ordinary record closure and scalar checks
then apply to the chosen branch. This is not general disjunction solving or
inference from a branch-specific field.

A provider record field may compute a product of two supplied integers: a
sibling field and one selected member of an inline sibling record, in either
order. Both inputs must be declared as integer constraints in the provider.
The generated evaluator checks the product and any supplied value of the
computed field. Missing inputs, chained selectors, and computed inputs are
outside this profile.

A provider record field may also use `list.Sum([for row in items {row.cost}])`
with any file-local alias for `list`. The source must be a supplied sibling
list of records; the provider must declare the projected member as an integer
constraint. Each supplied position charges the entry refinement budget. Empty
lists sum to zero, and the exact sum must fit signed 64 bits. A provider field may
combine these sums, the bounded products above, and integer member selectors
in an addition expression at most two additions deep. Addition and multiplication
keep their original grouping and run in the generated evaluator. A repeated field in an outer provider record may pair such an addition
with `<=limit`, where `limit` is a distinct, unquoted integer sibling supplied
by the candidate. Both declaration orders are accepted. The linker charges
the inserted conjunction, and the generated evaluator checks the bound and
any supplied result. Other repeated-field forms, general comprehensions, and
computed threshold expressions remain outside this profile. Entry-package fields, scalar provider
definitions, and fields of inline provider records can call `list.Sum` with a
fixed list of signed 64-bit integer literals, including an empty list. The
import and alias are file-local. A provider record field that shadows the alias
blocks the call. The parser charges the call and all argument nodes before
linking; the result must fit signed 64 bits. Whole-provider admission still
checks unused definitions, which Go CUE may defer. General calls and computed
list elements are outside this profile.
The linked allowance does not change the 64-node entry source budget, the
63-declaration limit, or the generated evaluator's own visit and depth limits.
