# First source frontend

Run a real CUE expression from the repository root:

```sh
nix run ./infra/tooling#source -- bootstrap/source/valid/nested.cue
```

It prints `42`. `bootstrap-source <expression.cue>` reads source, parses it into
the existing version-1 expression tree, then invokes the compiled generated
evaluator. Success prints exact JSON scalars or bounded closed collections and newline; errors print to stderr and
exit 2 without a result. No Go process is invoked at runtime.

`../grammar.cue` describes atoms, bound prefixes, infix operators, precedence,
associativity, grouping, and AST constructors for a bootstrap Pratt parser.
It exports to `grammar.json` in the Nix `exports` output and is compiled into
the frontend. [Whitespace, decimal, and ASCII identifier scanning](../scanner.md)
are CUE-authored statement programs compiled to Rust, including start-byte
recognition, scanning loops, decimal lexical rejection, operand-newline policy,
parenthesis-token handling, and bound/infix token recognition. The native parser
no longer peeks directly at source bytes. Checked i64 conversion, grammar
validation/lookup and frame safety remain native;
grammar configuration alone is not self-hosted parser machinery. The
[Pratt expression loop](../pratt.md) now executes CUE-authored control flow for
operator repetition, binding-power checks, associativity and recursive-right
sequencing. The separate [primary program](../primary.md) owns dispatch among
groups, bounds, atoms and integers, plus the grouping minimum and close order.
This is not yet a fully self-hosted parser.
[AST construction](../ast.md) now uses CUE-defined builder expressions compiled
to typed Rust functions, rather than native JSON-map assembly.

## Deliberately small subset

[Null/top boundaries](../lattice-values.md) add concrete `null` and abstract `_`
through the existing CUE atom table and builder. `_ & value` selects that value;
null agrees only with null/top. Bare `_` remains incomplete. Null is concrete
for scalar equality and ignored logical RHS selection, not arithmetic or ordering.
These do not introduce bottom values, references, structs or general solving.

[Closed-record source expressions](../source-records.md) add
`close({"name": expression, ...})` with quoted UTF-8/escaped labels, explicit or
trailing commas, and empty/nested/mixed values. A separate CUE record-primary
program owns the field loop and binding minimum; scanners/builders own tokens
and AST fields. All four selected parser engines propagate through recursion.
One record costs one AST node; labels/field wrappers are data, so 63 scalar fields
fit the unchanged 64-node budget. Runtime uniqueness/name/shape/admission checks
still apply after parsing; bare/open structs, unquoted/computed labels, references
and general field solving remain absent.

[Source conjunction](../source-conjunction.md) `and([expression,...])` constructs
one conjunction node directly, not a list or general function application. Abstract
scalar operands refine incrementally through existing CUE control; empty is top.
A selected fourth CUE primary driver owns required brackets, loop and minimum;
all existing hooks stay compatible. Explicit/trailing commas are supported; no
computed list argument, implicit commas or abstract-container widening. See the
contract's pinned upstream composition boundary, not a full equivalence claim.

[Source lists](../source-lists.md) add `[]` and `[expression,...]` with explicit
commas (trailing comma allowed), leading/after-comma trivia, and concrete results.
[Nested values](../../docs/nested-list-values.md) use immutable acyclic sharing,
32 value levels and 4096 logical nodes. No open/abstract lists or implicit commas. The
container costs one node: 63 scalar leaves fit the unchanged 64-node source limit.
[Indexing](../collection-indexing.md) adds `operand[indexExpression]` with CUE
list+i64/range or record+text/presence policy, and no negative/from-end list
indices, string indexing or coercion. Postfixes chain left-associatively above unary/binary operators.
[Record selectors](../source-selectors.md) `.name` / `."quoted label"` interleave
with brackets. A selector adds one AST node, not a label child; regular ASCII
identifiers exclude leading underscores/definitions, while quoted labels admit
Unicode/punctuation and regular quoted underscore names. Hidden fields/references
remain unsupported.
Each adds one node; index expressions share selected drivers and recursion limits.
[Explicit slices](../source-slices.md) `operand[lower:upper]` interleave with these
postfixes and lower directly to listSlice with two ordinary endpoint AST children.
Both endpoints are required and parse at CUE minimum0 through all selected engines;
CUE selects half-open list ranges after ordered three-child evaluation. Optional
slice constructor metadata requires index syntax; removing slice alone leaves
indexing intact. Text slices, omitted endpoints, stride and coercion are excluded.
[Unary calls](../unary-calls.md) now select `length` for text bytes, list elements or record fields;
text length counts decoded bytes, not Unicode scalars/graphemes. Argument evaluation is
eager and CUE selects minimum 0. Spaces before `(` are allowed; LF/CR after the
name reject conservatively, including LF through comments. There must be exactly
one parenthesized expression. Empty/multiple arguments, function values, other
builtins (apart from separate close/and syntax) and bytes length
remain outside the profile.
Optional grammar `calls` metadata selects names/kinds/operand fields or disables
registration, without native builtin fallback. Calls add one wrapper node and one
recursive argument level under the unchanged parser limits.

The default grammar accepts signed decimal and [prefixed i64 integers](../radix-literals.md) (0b/0o/0x/0X), `true`/`false` and `bool`/`int` atoms,
[inclusive/exclusive i64 bounds](../exclusive-bounds.md) (`>=`, `<=`, `>`, `<`),
addition, subtraction, multiplication,
integer division/remainder (`div`, `mod`, `quo`, `rem`), scalar comparisons
(`==`, `!=`, `<`, `<=`, `>`, `>=`),
logical `&&` / `||`, unification (`&`), parentheses and `//` line-comment trivia. Multiplication and integer division/remainder bind more tightly than
addition/subtraction, which share a precedence and bind more tightly than
the comparison operators, which in turn bind more tightly than `&&`, then `||`,
then `&`;
binary operators are left-associative, and unary negation binds more tightly.
These choices live in CUE grammar data, not in the parser algorithm.
`1 + 2 * 3` produces `7`, while `(1 + 2) * 3` produces `9`.
`1 + 2 & 3` produces `3`; `3 & 4` fails without printing a result.
`int & 3` produces `3`, `(int & 3) + 1` produces `4`, and bare `int` is incomplete.
A digit-adjacent minus stays part of a signed integer literal, including radix prefixes. Other minus
prefixes use expression negation, allowing spaces or newlines after the sign.
Spaces and tabs are allowed;
line breaks can precede operands or follow an opening parenthesis, but cannot
follow an operand before another token. This avoids silently ignoring CUE's
implicit comma insertion at line breaks. The check and its diagnostic now live
in the CUE after-operand program. Trailing whitespace, including newlines at
EOF, is allowed. This is still conservative rejection, not full comma insertion.

### Booleans and typed scalar output

`true`, `false`, and `bool` use the existing CUE atom grammar and AST builder;
there is no native keyword dispatch. `bool & true` and `true & true` produce
`true`; `false & bool` produces `false`. Bare `bool` and `bool & bool` are
incomplete, not conflicting. `true & false` conflicts, as do all boolean/numeric
mixes such as `int & true` and `>=0 & false`. CUE unification control owns these
decisions before numeric identity. Arithmetic still requires concrete integers:
no boolean-to-number coercion is added. [CUE logical selection](../logic.md)
now supplies `&&` / `||`. Both children evaluate eagerly, left-first, and must
be concrete; only a concrete RHS's type can be ignored if the left determines
the result (`false && 1` is false). RHS errors and abstract values still fail.
The default levels are `&` 5, `||` 6, `&&` 7, comparisons 8, `+`/`-` 10 and
multiplication/division 20. The comparison level moves from 7 to 8 without
changing any earlier relative precedence. [Unary logical `!`](../logical-not.md) now recurses at minimum 101 and requires
a concrete boolean; abstract/nonboolean operands reject. Its CUE scanner does
not consume `!=` as a prefix. Optional grammar `logicalNot` metadata can disable
or rename its constructor without changing minus prefixes or signed literals.
See the [executor API/output contract](../executor/README.md) for the preserved
integer API and JSON scalar APIs. Strings use owned shared values
([design](../../docs/string-values.md)); graph ownership still requires design.

### Scalar equality

[CUE equality control](../equality.md) compares concrete i64, boolean and text
values. Concrete mixed types compare unequal; abstract types and bounds reject
without propagation or coercion. Text equality is content-based, with no Unicode
normalization. Both children evaluate left-first before the CUE concreteness
check. These are scalar `==`/`!=`, not structural/reference equality.

[Ordering control](../ordering.md) implements `<`, `<=`, `>` and `>=` for matching
concrete integer or text pairs. Booleans, mixed types, abstract values and bounds
reject. Text uses lexicographic UTF-8 order without normalization or locale rules.
Ordering shares equality's precedence and left associativity. Prefix `>=`/`<=`
constraints remain separate and unchanged; prefix `<`/`>` constraints remain absent.

### Single-line strings

The [string profile](../strings.md) admits double-quoted raw UTF-8, empty strings,
the common escapes `\"`, `\\`, `\b`, `\f`, `\n`, `\r`, `\t`, four-digit
Unicode `\uXXXX` with valid surrogate pairs, eight-digit scalar `\UXXXXXXXX`,
and the abstract `string`
atom. CUE scanner/primary/builder programs own lexical selection and AST construction;
native checked conversion decodes the admitted subset. Raw controls/BOM reject.
[CUE-owned addition](../sum.md) concatenates two concrete strings using `+`,
with existing precedence and associativity. No coercion or abstract propagation
is added. Lone surrogates reject; escaped controls/BOM/noncharacters are allowed
while raw controls/BOM still reject ([contract](../unicode-escapes.md)).
Wide surrogates reject rather than pairing ([wide contract](../wide-unicode.md)).
Hex/octal escapes, interpolation, hash/raw/multiline forms and
other string arithmetic remain unsupported. JSON output escape spelling may differ from Go CUE;
comparisons canonicalize strings only, retaining exact numeric checks.

### Line comments

Shared CUE trivia skips `//` through LF or EOF, including Unicode comment text.
Comments work before operands, after operators and at EOF. They do not join
split tokens: `qu//...` followed by `o` is not the operator `quo`.
Only LF ends the comment; CR alone stays inside it. The LF is processed by the
outer whitespace loop, so an operand followed by a comment and another token
on the next line still triggers conservative newline rejection. Trailing
comment/newline at EOF remains valid. Pinned CUE rejects newline after a word
operator (`8 quo//...` followed by LF and `2`); the CUE parser control now
selects a word-operator trivia policy with its own rejection reason. Symbol
operators may still be followed by comment/newline before the next operand.

NUL and embedded BOM inside comments are rejected at their byte offsets by
CUE-owned policy. Non-ASCII identifiers/whitespace and `/* ... */` block comments
remain unsupported; pinned upstream CUE also rejects block-comment syntax.

### Checked subtraction

`50 - 8` produces `42`; `10-3-2` produces `5`, while `10-(3-2)` produces `9`.
Binary minus and signed integer primaries are distinct parsing contexts, so
`1--2` produces `3` and `-2-3` produces `-5`. The CUE infix scanner recognizes
minus; the existing CUE grammar, Pratt control and AST builder supply its meaning.
No special subtraction branch is added to parser control.

The rule `difference` evaluates left before right and calls native checked i64
subtraction. Subtracting i64::MIN from itself yields zero; overflowing intermediates
fail even if later subtraction would bring the mathematical result into range.
There is no wrapping or arbitrary precision. Abstract arithmetic such as `int - 1` still needs concrete
operands rather than backward constraint propagation.

### Integer division and remainder

`div` and `mod` use Euclidean division: the remainder is nonnegative and less
than the divisor's magnitude. `quo` truncates toward zero and `rem` has the
same sign as the dividend (or is zero). Thus `-7 div 3` is `-3`, `-7 mod 3`
is `2`, while `-7 quo 3` is `-2` and `-7 rem 3` is `-1`.

All four share multiplication's precedence and are left-associative. The CUE
scanner requires complete keywords: `quo2` and `div_name` do not consume any
operator bytes. Whitespace is not required at a number boundary (`8quo 2` is
`4`), and a signed RHS remains intact (`7quo-3` is `-2`). This does not enable
rational `/`, which remains unregistered in the default grammar.

All zero divisors fail without output. The two quotient operators reject
i64::MIN divided by `-1` as overflow; both remainder operators correctly return
zero for that pair. A divisor of i64::MIN is valid: `-1 mod -9223372036854775808`
produces i64::MAX, without taking an overflowing absolute value. Values and
intermediates remain i64; arithmetic still requires concrete operands. Integer
zero is printed canonically as `0`, even where upstream CUE spells it `-0`.

### Unary negation

`-(1+2)` produces `-3`, `-(1+2)*3` produces `-9`, and `--1` produces `1`.
CUE primary control selects the prefix, recursively parses with minimum 101
(above the grammar's maximum binary precedence 100), then builds a unary AST.
The separate CUE prefix scanner leaves digit-adjacent minus to integer parsing,
so `-9223372036854775808` remains a valid literal without constructing its
out-of-range positive magnitude. Negating that value as an expression overflows.
The native `negate` primitive uses checked i64 negation; abstract operands still
require concreteness. Optional grammar metadata controls prefix registration
and constructor names/fields, without disabling signed literals when absent.

The former rejected double-sign, sign-space and sign-newline fixtures are now
supported upstream-compared cases. A dangling sign followed by a newline now
reports the missing operand at EOF, after unary whitespace processing.

### Inclusive bounds

`int & >=0 & <=10 & 3` produces `3`; replacing `3` with `11` conflicts.
Ranges can be intersected and retained as abstract intermediates. Empty
intersections conflict without a concrete candidate. Nonempty ranges are
incomplete, even `int & >=3 & <=3`: like upstream CUE, the evaluator does not
materialize a singleton from bounds alone. Adding `& 3` makes it concrete.
Missing endpoints are infinite, not clipped to i64: `int & >=9223372036854775807`
is still incomplete.

Bound operands are signed i64 literals (decimal or supported radix forms), or
[parenthesized expressions](../computed-bounds.md) evaluating to concrete i64s.
Spaces/newlines may separate a prefix from its operand. `>=(1 + 2) & 3` yields 3;
`>=1 + 2` keeps its old literal-bound parse and arithmetic rejection. Child errors
precede threshold admission; abstract/noninteger thresholds reject without backward
propagation. Grouped thresholds use CUE's recursive minimum and existing unary AST
builder; each adds one wrapper node as well as child nodes/recursion. Literal-bound
ASTs remain unchanged. Exclusive and fractional bounds remain unsupported.

Unification supports concrete integers/booleans, abstract `int`/`bool`, and
inclusive bounds, but no other types, general symbolic constraints, or
first-class bottom values.
Only scalar output requires concreteness. Arithmetic requires concrete operands,
so `int + 1` cannot produce a result. Full declarations, packages,
references, unsupported number spellings/operators, and other unary operators
are unsupported. Concrete numeric values, thresholds, and arithmetic results are bounded
to i64, narrower than upstream CUE's concrete integer domain. The parser limits
a source to 64 AST nodes and 32 recursive parsing levels; these are bootstrap
limits, not CUE limits. It rejects trailing input rather than a partial parse.

The `rejected/` examples include both invalid CUE and valid CUE outside this
subset, plus resource and arithmetic limits. They are not assertions that
upstream CUE should reject the same inputs. In contrast, every `conflicts/`
fixture is in the supported subset and must fail in both implementations.
`incomplete/` contains abstract outputs and arithmetic with non-concrete
operands; both tools must also reject these scalar exports.

## Checks and regeneration

Rust tests cover source execution, the existing nested AST, grammar-controlled
associativity, precedence and constructors, grammar validation, resource limits,
and CLI failures. The Nix `bootstrap-source` check compares all `valid/*.cue`
results with pinned upstream `cue export`. For numeric scalars it canonicalizes
only Go's integer `-0` to `0`; other numeric and boolean output is byte-exact,
without a floating-point JSON formatter. The check also requires both tools to
reject `conflicts/` and `incomplete/` with empty stdout. Outside the arithmetic
pairs below, failure status numbers and diagnostic text need not match.
Existing interpreter, generated JSON CLI, and code-generation checks remain.

The [arithmetic pair ledger](../../infra/tooling/nix/bootstrap-source-arithmetic.sh)
keeps native `div`/`mod`/`quo`/`rem` fixtures in infix form. Go CUE v0.17 removed
those infix operators, so the oracle reads separately authored function-form
expressions. The ledger pins exact integers on both sides, including sign,
precedence, left association, nested calls and i64 extrema. For failures it
checks exact exit statuses, empty stdout, the native diagnostic and the Go
semantic diagnostic line; a parser error is not an arithmetic failure. Add a
pair when adding an infix fixture to the comparison, rather than rewriting
source or sending the infix expression to Go.

The two `MIN` with `-1` quotient probes deliberately differ: Go succeeds with
`9223372036854775808`, while native reports overflow. The matching remainder
probes still succeed with zero. Other native-only rejections, including `/`
admission and malformed word operators, are not arithmetic parity claims.

The [v0.18.0 candidate CLI](../../docs/upstream-v0.18-candidate-cli.md) agreed on
status and values for all 29 pairs in a focused probe. The six division-by-zero
cases now start with `error in call to NAME: division by zero:`; the probe
checked those exact candidate messages separately. The required ledger still
checks the v0.16.1 messages. Reconcile that diagnostic change at pin promotion,
not by accepting either version's output indiscriminately.

Build grammar data from the repository root:

```sh
nix build ./infra/tooling#exports --out-link result-exports
```

The grammar is `result-exports/grammar.json`, not a committed JSON file. Fresh
Nix builds regenerate it before compiling the frontend. The devshell supplies
its directory as `CUESTACEAN_BOOTSTRAP_JSON` for local Cargo builds too. Source
fixtures must have an expression as their top-level value, not a field wrapper.
This is a narrow source path, not general CUE compatibility or self-hosting.
