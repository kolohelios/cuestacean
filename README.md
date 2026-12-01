# Cuestacean

Cuestacean is an experimental implementation of [CUE](https://github.com/cue-lang/cue).
It aims to describe the implementation in a CUE-hosted executable DSL and
compile it to Rust. Full self-hosting is the goal, not the current state.

See the [documentation index](docs/README.md) for current contracts, runbooks,
and historical evidence.

## Try it

From the repository root, with Nix:

```sh
printf 'answer: 40 + 2\n' | nix run ./infra/tooling#cuestacean -- export -e answer -
nix run ./infra/tooling#source -- bootstrap/source/valid/nested.cue
```

Both print `42`. The first uses the public CLI; the second uses the bootstrap
expression frontend. Neither invokes Go CUE at runtime. See the
[CLI compatibility matrix](docs/cli-compatibility.md) for installation and the
supported commands, operands and flags.

| Profile | What it supports |
| --- | --- |
| [Bootstrap expressions](bootstrap/source/README.md) | Bounded expressions with checked signed-64-bit arithmetic, scalar constraints and closed collections. This is not a file or package loader. |
| [Public CLI](docs/cli-compatibility.md) | Bounded `export` for ordinary CUE files, stdin, JSON and local packages; concrete selection and bounded `vet`. It is not a drop-in replacement for `cue`. |
| [Local packages and providers](docs/vacation-package-loading.md) | Bounded local modules, sibling files and file-local imports, including selected record and list constraints, preferred strings and computed fields. The unchanged City and Coast vacation packages pass native export and vet. This does not imply general references, defaults, open-record solving or registry support. |

## How it builds

[Follow one expression through the architecture](docs/architecture.md).
CUE-authored programs govern scanning, parsing, AST construction and evaluation;
CUE-authored lowering policies drive Rust generation. Rust still owns typed
validation, checked primitives, value storage and resource guards. Building the
implementation is separate from evaluating a user's input.

Nix assembles a build-only JSON bundle. Six canonical compiler-policy **DATA**
inputs are produced independently of Go CUE. Five isolated compiler
constructors build six compiler binaries, then the build joins those binaries
into a seed. The seed regenerates Rust; committed generated Rust is a drift
baseline, not a seed input. Go CUE still produces remaining build inputs and
serves as an independent test oracle. See the [bootstrap checkpoint](docs/bootstrap-status.md)
for current routing and the remaining work before Go-free construction.

## Develop

```sh
nix develop ./infra/tooling#ci --command shaka preflight
nix build ./infra/tooling#exports --out-link result-exports
nix run ./infra/tooling#generated -- result-exports/addition.json
```

The last command prints `42` using the generated evaluator and its compiled-in
rules. For regeneration, other workspaces and build commands, see the
[tooling guide](infra/tooling/README.md) and [development guidelines](AGENTS.md).
The required CI check is `cuestacean validate`.

The [upstream conformance report](docs/upstream-conformance.md) tracks tested
cases and unsupported or unadapted inputs separately. A passing bounded profile
is not full CUE compatibility. The [performance baseline](docs/performance-baseline.md)
likewise measures particular CLI cases and build targets, not CUE as a whole.

## License and upstream

Licensed under [Apache-2.0](LICENSE). Material copied or translated from
upstream CUE retains applicable copyright, license, and notices.

Cuestacean is an independent experiment, not an official CUE project.
