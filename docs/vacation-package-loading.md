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

Next, parse the module declaration and package/import headers with an explicit
admission contract. Resolve local imports against the parsed module identity and
keep file-local import bindings while preserving sibling field origins. Do not
resolve `list` through a filesystem search, load a registry, or rewrite source to
fit the existing expression parser. Package validation and evaluation will need
separate evidence for definitions, closure, defaults, dependent bounds and
comprehensions. Enable native vacation parity only when the unmodified module
actually runs; time only successful native and upstream package commands.
