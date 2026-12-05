# Cuestacean CLI compatibility

Cuestacean implements a small `cue export` invocation profile, tested against
Go CUE v0.16.1. This is not an upstream `cue` replacement, a Go library API,
or a claim of Go-free construction. The installed Rust CLI does not invoke Go
CUE at runtime.

Build, run, or install from the repository root:

```sh
nix build ./infra/tooling#cuestacean
nix run ./infra/tooling#cuestacean -- export bootstrap/source/valid/nested.cue
nix profile install ./infra/tooling#cuestacean
```

The installed name is `cuestacean`. To use `cue` in an interactive shell without
replacing an existing executable, opt in with `alias cue=cuestacean` in that shell.
The existing `bootstrap-source` command is unchanged.

## Supported invocation profile

Both commands below print `42` followed by a newline:

```sh
printf '40 + 2\n' | cue export --out json -
printf '40 + 2\n' | cuestacean export --out json -
```

| Surface | Status |
| --- | --- |
| `export` with one explicit UTF-8 `.cue` file (case-sensitive suffix) or `-` for stdin | One supported expression or [ordinary fields with expression values](ordinary-file-fields.md). |
| `export cue: FILE` or `export cue: -` | Parse one explicit file or stdin as CUE, regardless of file extension. This does not load packages. |
| `export` with one `.json` file, `json: FILE`, or `json: -` | One [bounded JSON value](#explicit-json-input). The marker overrides the file extension; bare `-` still selects CUE. |
| `export ./package`, `export` from a package directory, `vet -c ./package`, or bare `vet` | One [bounded local package](#local-packages) inside a CUE module. |
| JSON on stdout | Default, or `--out json` / `--out=json`. `-o -`, `--outfile -`, and `--outfile=-` explicitly select stdout. |
| Argument order | Supported options may precede or follow the input. Use `--` to end option parsing. Duplicate options and multiple inputs are rejected. |
| Field selection | `-e path`, `--expression path`, or `--expression=path` selects a value along a field and list-index path through fully concrete data. |
| Other `export` options | Unsupported, including `--escape`, `--force`, injection, `--list`, `--merge`, `--name`, package/path/schema flags, protobuf options, `--with-context`, and global error/ignore/simplify flags. Non-JSON formats and output files are unsupported. |
| `vet -c file.cue` | Check concreteness in the same bounded CUE file profile as `export`, with no stdout. No stdin or schema-selection flags. |
| `vet [-c] schema.cue data.json` | Validate one JSON object against a [scalar, closed-record, and list schema](#vet-schemas). |
| Other commands | Unsupported: `cmd`, `completion`, `def`, `eval`, `fix`, `fmt`, `get`, `help`, `import`, `login`, `mod`, `trim`, `version`. |

An empty export operand or an unsupported input filetype marker is rejected
before reading input. There is no glob expansion or general imported package evaluation. In the single-file
profile, `value: 42` exports `{"value":42}`, but references between fields and
within-file duplicate declarations are unsupported. See the
[source frontend](../bootstrap/source/README.md)
for language and resource limits. A file that binds `int`, `bool`, `string`,
`len`, `and`, or `close` and uses that name as a predeclared type or call is
rejected as unsupported before `export` or `vet` evaluates it. A harmless field
label, string value, or quoted record label is not a predeclared use.
The existing expression evaluator has known semantic boundaries, including
checked 64-bit integers; accepting the same invocation does not establish
general language parity.

For example, both commands select `42`:

```sh
printf 'close({"answer": 42, "other": 99})\n' | cue export -e answer -
printf 'close({"answer": 42, "other": 99})\n' | cuestacean export -e answer -
```

Start with a field name, then use dotted field names or list indices, as in
`-e scope.items[0].answer`. Field names start with an ASCII letter and contain
only ASCII letters, digits, and underscores. `true`, `false`, and `null` cannot
start a path but can be field names after a dot. A list index is a nonnegative
decimal integer up to 268435454, without a leading zero unless it is `0`.
Bracket steps apply only to lists. Quote paths containing brackets in the shell.

Repeated selections, whitespace in paths, quoted labels, slices, computed
indices, hidden fields, definitions, and general expressions are unsupported.
Field lookups are exact: the full path is never looked up as a literal key.
Missing fields, out-of-range indices, and intermediate values of the wrong
container type are errors; a terminal `null` is a successful selection.
Unlike Go CUE, Cuestacean must evaluate the entire record first: even an unrelated
incomplete or conflicting field prevents selection.

## Explicit JSON input

Use `cuestacean export data.json`, use `cuestacean export json: FILE` to select
JSON regardless of the file extension, or pipe an export directly into
`cuestacean export json: -`. Input must be one
UTF-8 JSON value, at most 1 MiB including whitespace, with at most 64 nested
arrays and objects (the outermost container counts as one). Strings, booleans,
null, arrays, and objects with unique decoded member names are supported.
Numbers must be decimal integers in the signed 64-bit range, without a fraction,
exponent, or negative-zero spelling. Repeated keys are rejected instead of
being overwritten or unified.

Malformed input reports `invalid JSON:`; inputs outside the supported profile
report `unsupported JSON:`. The byte limit is checked before UTF-8 validation.
Within that limit, invalid UTF-8 is rejected before parsing. Parsing stops at
container level 65 without inspecting its contents, so malformed syntax or
Unicode escapes past that point need not be diagnosed.

Go CUE accepts some inputs outside this profile, including floats, larger
integers, negative zero, and some repeated keys. Cuestacean does not try another
format when explicit JSON is invalid or unsupported. Bare `-` continues to
parse CUE and is not a portable way to feed JSON into Cuestacean. Use `-e path`
to select a value after the entire JSON input has been decoded and validated.

## Local packages

Use `.` or a `./`-prefixed directory path (not ending in `.cue` or `.json`),
or omit the export input to select the current directory. Module metadata and
file headers must satisfy the [bounded loader profile](vacation-package-loading.md).
Sibling files may contribute distinct ordinary fields; repeated top-level
fields across files must all be scalar literals. Equal literals unify and
conflicting literals fail. Repeated collections and unqualified references are excluded. Files may use
`alias.#Name` to import scalar constraints from a local definition-only
provider, or directly meet an imported record definition with an open or
closed record containing scalar literals, nested records, and fixed-length lists. See the [linking limits](vacation-package-loading.md#scalar-definition-linking).
Providers may import integer constraints as direct record fields. Entry
package definitions are unsupported; `list` is limited to the documented
`Sum` forms.
Header-only siblings contribute no fields. The combined program uses the same
64-node parser allowance across all files, including inserted conjunctions, and admits at most
63 field declarations before assembly. Failure produces no JSON; successful
package `vet` is silent. The native module-language ceiling is `v0.16.1`,
independent of the Go oracle. Admitting a module version does not imply support
for all syntax or semantics of that version.

Package export and vet reject shadowed uses of `int`, `bool`, `string`, `len`,
`and`, and `close` before evaluation ([#481](https://github.com/kolohelios/cuestacean/issues/481)).
The guard checks ordinary labels across all admitted siblings and unquoted
labels in lexically enclosing bare records, including provider records.
Quoted record labels do not introduce bindings, and fields contributed by a
literal root embedding do not introduce package bindings. Same-package
ancestor files are still rejected at discovery. Imports bind only in the
declaring file: they can hide predeclared names, take precedence over labels
in other files, and cannot be redeclared as ordinary labels in the importing
file.
An enclosing bare record label that hides an import alias also blocks its
qualified use. Linking does not rebind names across source scopes. These
are unsupported-use diagnostics, not general reference resolution.

### Module-language admission matrix (#401)

The required package check exercises native admission and the reviewed Go CUE
v0.16.1 oracle separately. It does not use the
[packaged Go CUE v0.18.0 candidate](upstream-v0.18-candidate-cli.md).
The [opt-in CLI parity gate](upstream-v0.18-candidate-cli-parity.md#opt-in-sandbox-gate)
checks the same rows with both Go pins. To run just the matrix using already
realized artifacts, run from the repository root with absolute paths to the
respective executables:

```sh
python3 -I -B infra/tooling/cli-parity/module_language_check.py \
  "$NATIVE_CLI" "$REVIEWED_CUE" "$CANDIDATE_CUE"
```

The standalone probe changes only `language.version` in an import-free local
module and runs both `export ./trip` and `vet -c ./trip` for each row:

| Module version | Native | Reviewed Go v0.16.1 | Candidate Go v0.18.0 |
| --- | --- | --- | --- |
| `v0.14.0`, `v0.16.1` | Accept | Accept | Accept |
| `v0.16.2`, `v0.17.0`, `v0.18.0` | Native ceiling | Too new | Accept |
| `v0.18.1` | Native ceiling | Too new | Too new |
| `v0.016.1` | Noncanonical version | Not probed | Not probed |

Every acceptance requires status 0, exact engine-specific JSON bytes on export,
silent vet, and empty stderr. Every rejection requires status 1, empty stdout,
and the corresponding module-language diagnostic. Each invocation has a
10-second timeout, stdin from `/dev/null`, and no inherited environment: a
temporary `HOME`, unusable `PATH`, and `CUE_REGISTRY=none` are set explicitly. The Go
roles require successful version readback: the reviewed Nix CLI reports
`(devel)` with language `v0.16.1`; the candidate reports `v0.18.0` for both.
Version readback guards against mixing roles; artifact provenance still comes
from the Nix pins. This is admission evidence only, not a pin change or a claim
of parity at newer language versions.

## Vet schemas

For example, `cuestacean vet -c schema.cue data.json` accepts
`{"age":42}` against `age: int & >=0`. Success is silent. The only supported
form takes `-c`, one explicit `.cue` schema, then one explicit `.json` instance.
This two-file schema form does not support stdin, schema selection, or `-c=false`.

The schema must be ordinary top-level fields, not a standalone `close(...)`
expression. Within a field, use explicit `close({...})` for a closed record,
for example `person: close({"age": int})`. Nested labels must be quoted in
source and decode to names matching `[A-Za-z][A-Za-z0-9_]*`, at most 64 bytes
and unique within each record. A list such as `items: [int, "kg"]` constrains
exactly two positions. A typed tail, as in `items: [42,...int]`, constrains
extra positions beyond the required prefix; `[...int]` has no required prefix.
Lists and closed records can nest within one another in explicit positions.
A tail must be one final scalar constraint, with no trailing comma. Untyped
ellipsis, collection tails, collection conjunctions, and bare nested records
are unsupported. Scalar constraints may be scalar literals,
`int`, `bool`, `string`, literal integer bounds, or combinations of these with
`&`. A scalar constraint with a bound must also contain an explicit `int` in
that same constraint; an
untyped CUE bound can admit nonintegers. Computed bounds and exclusive bounds beyond the signed 64-bit domain are unsupported. Write a
space after `<` before a negative literal (`< -1`): Cuestacean also accepts
`<-1`, but Go CUE does not. Supplied values must have the expected shape:
scalars for scalar constraints, JSON objects for closed records, and arrays for
list fields. Fixed lists require exactly the declared length; typed-tail lists
require at least the prefix length. A supplied short array is not filled from
the schema. Extra fields are allowed at the root but forbidden inside closed records. The entire JSON
input, including extras, must still pass the JSON input checks.

A concrete schema value can supply an absent field. An absent field without a
concrete result is incomplete. Incompatible values, types, or bounds are
conflicts. Missing lists and records are checked recursively: concrete children
can supply values, but abstract children remain incomplete. Explicit `null` is
not absence. An absent list or one supplied at exactly the prefix length does
not evaluate its tail, even if that tail is contradictory. The entire schema
must still be supported, including unused tails.

After admitting both inputs and checking the JSON object root, Cuestacean
reserves work for all supplied tail positions. It then checks known scalar
positions for unsupported container values, checks collection structure, and
evaluates scalar leaves in schema and array-index order. A fixed list's extra
positions have no schema in the shape pass, but the JSON decoder still checks
every value. The first failure can differ from Go CUE when several constraints
fail. For example, Cuestacean may report a length mismatch before a conflicting
list element.

Both files are limited to 1 MiB. The schema retains the ordinary parser limits,
including 64 AST nodes and 32 parsing levels. JSON retains the limits described
above. Validation uses the existing generated evaluator; it does not run Go CUE.

The shared allowance for additional tail work is 16,777,216 units per invocation,
inclusive. Each supplied tail position charges 128 units plus the tail's AST
node count and compact JSON AST byte count, plus six times the decoded byte
length of a supplied string. This accounts for repeated serialization as well
as evaluation; it is not a wall-clock or total memory limit. The ledger is
shared across all nested and sibling lists. An over-limit input is rejected
before any scalar evaluation, even if an earlier scalar would conflict. Fixed
lists and unused tails incur no additional charge.

## Output and failures

Successful exports terminate with a newline. General parity checks compare
representative scalars byte-for-byte and lists and records as JSON values, not
by indentation or field order. The module-language matrix checks bytes for its
fixed fixture. Invalid arguments or input, conflicts, and incomplete
results return status 1, no stdout, and a diagnostic on stderr. Diagnostic
wording need not match Go CUE. Unsupported features never fall back to Go CUE.
