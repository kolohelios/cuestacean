# Vacation package loading (#326)

The [vacation oracle](../infra/tooling/cli-parity/vacation_check.py) exercises the
original module with pinned Go CUE. It is not yet a native package test.

## Source discovery boundary

The native `package_sources` module inventories one directory inside the nearest
local module, starting from an explicit working directory. Loading `.` from a
package directory and loading its relative path from the module root return the
same files. Source buffers remain separate, in deterministic filename order;
module metadata is returned as source, not interpreted. This layer neither
concatenates source nor discards sibling files. It does no import resolution,
package selection by declaration, evaluation, or I/O beyond local source
inventory. No CLI invocation selects it yet.

## Declaration boundary

`package_sources::prepare` parses the module identity and every sibling's
package/import header. It requires one package name across the directory, keeps
aliases local to their declaring file, and returns the original buffers plus
body offsets. It does not parse or rewrite those bodies. Malformed declarations
report their source path and byte location rather than dropping a file.

The bounded profile accepts `module: "path@vN"` and `language: version:
"vX.Y.Z"` (also with a braced language object), a named `package`, and single
or grouped imports with optional aliases. Names are visible ASCII identifiers;
paths are plain quoted ASCII components with no escapes, parent segments,
version or package suffixes on imports. The header consumes at most 64 KiB and
256 import specs per file. This is not the complete CUE declaration grammar.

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
bodies. The CLI uses it for [import-free packages](cli-compatibility.md#import-free-packages),
then assembles ordinary sibling fields into one program for the existing evaluator.
## First imported-definition target

The [imported scalar oracle](../infra/tooling/cli-parity/imported_scalar_check.py)
uses the vacation module's unchanged `platform/policy.cue` and a small importing
package. `policy.#NightlyRate` is a constraint, not an already exported JSON
value. Both conjunction orders with a concrete rate succeed. Two references can
refine independently; an unrefined rate is incomplete, an out-of-range rate
conflicts, and a missing definition and unused import fail for distinct reasons.
The oracle runs upstream only until native support is available.

The package-body parser profile recognizes top-level `#Name` declarations and
contiguous `alias.#Name` references. A definition label retains its `#`, and a
reference gets an `importedDefinition` AST node with its alias and name. The
profile uses separate CUE-authored scanners; ordinary source, selectors and vet
schema parsing do not select them. The CLI does not select the new profile yet.

The linker must bind each use through the importing file's resolved alias, not the
package's global namespace or the alias spelling in another file. Resolve the
reference to a scalar constraint before generated evaluation; do not evaluate the
imported package to JSON first. Limit the first slice to literal scalars and the
already supported integer constraints, with a cumulative bound on expanded AST
work. Export ordinary fields only; a definition is not a JSON field. Keep
unsupported definition bodies, non-qualified references, and package cycles
explicitly out of scope for the first evaluator slice.

Record closure, defaults, dependent bounds, comprehensions, and `list.Sum`
remain separate. Enable native vacation parity only when the unmodified module
actually runs; time only successful native and upstream package commands.
