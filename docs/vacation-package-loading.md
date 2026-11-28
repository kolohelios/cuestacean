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

Next, resolve local imports against the parsed module identity while preserving
file-local bindings and sibling field origins. Do not
resolve `list` through a filesystem search, load a registry, or rewrite source to
fit the existing expression parser. Package validation and evaluation will need
separate evidence for definitions, closure, defaults, dependent bounds and
comprehensions. Enable native vacation parity only when the unmodified module
actually runs; time only successful native and upstream package commands.
