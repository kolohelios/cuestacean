# Go CUE v0.18.0 public observer: blocked at compile

[#401](https://github.com/kolohelios/cuestacean/issues/401), Cuestacean base
`a7c8c2bc89d315fe6330b6aaa2e521a5797162da`. The unchanged public observer
**does not compile** against the [candidate CLI's fixed inputs](upstream-v0.18-candidate-cli.md).
This is public Go API drift, not evidence of semantic drift. No candidate test
binary or observer executable was produced. Neither v1 observations nor v2
relations were measured against the candidate. The existing
[public observer](default-observer.md) and [relation](default-subsumption-observer.md)
contracts remain in force.

## Isolated compile receipt

One focused `x86_64-linux` Nix build targeted an opt-in scratch derivation, not
an oracle provider or required check. It used one local job, two cores, a
420-second build cap, strict sandboxing without fallback, `--offline`,
`netrc-file=/dev/null`, and the existing lock without lock updates. Both
fixed-output inputs were already realized; neither preparation nor compile
needed a fetch. Their realized NAR hashes were checked independently with
`nix hash path`:

| Input | Identity |
| --- | --- |
| CUE source | `81b90d2963ed1d60b99306e45507fe6d73f37bb5`; `sha256-PRnJ3xNrS7Pn1RmqgHFcQK1CVwrlAbdNCaUik5Vc53c=` |
| Candidate CLI vendor tree | `sha256-zjZnSMNSqphwQcPFZbuI0D/Xj/Pns+/ow5mI0HH9V9E=` |
| Go toolchain | Locked `pkgs.go_1_26`, Go 1.26.10 |

The derivation used the CLI recipe's `src` and `vendor` directly. It linked
both read-only trees into scratch, copied upstream's `go.mod` and `go.sum`,
and replayed the CLI's build-only module setup (`example.invalid/cuestacean/cue-candidate`,
`require cuelang.org/go v0.18.0`, `replace cuelang.org/go => ./upstream`). It
copied just the repository's [`main.go`](../bootstrap/oracles/default-observer/main.go)
and [`main_test.go`](../bootstrap/oracles/default-observer/main_test.go)
into `observer/`; both derivation file inputs byte-match the original files.
With fresh build/module caches, `CGO_ENABLED=0`, `GOTOOLCHAIN=local`, and Go
proxy, sum DB, workspace config, authentication and VCS access disabled, the
first build command was:

```sh
go test -c -p "$NIX_BUILD_CORES" -mod=vendor -trimpath -buildvcs=false \
  -o observer.test ./observer
```

It exited 1 before executing any tests. No upstream scripts or tests ran. The
local log (`nix log` with the derivation path below) records:

```text
/nix/store/2ssr0v8v597ngcqsgd3jnk10bdzmlkmf-cue-v018-candidate-observer-probe-0.18.0.drv
# example.invalid/cuestacean/cue-candidate/observer [example.invalid/cuestacean/cue-candidate/observer.test]
observer/main.go:146:16: parsed.Imports undefined (type *"cuelang.org/go/cue/ast".File has no field or method Imports)
```

The derivation directly references the same source and vendor `.drv`s as the
candidate CLI plus Go 1.26.10. The vendored `cuelang.org/go/cue/ast/ast.go`
byte-matches the candidate source file.
[`ast.File` in v0.16.1](https://github.com/cue-lang/cue/blob/6d609d768f1686f9a3a2a20197cacdbb70e5c79d/cue/ast/ast.go#L1087-L1095)
has the deprecated `Imports` field; the
[v0.18.0 declaration](https://github.com/cue-lang/cue/blob/81b90d2963ed1d60b99306e45507fe6d73f37bb5/cue/ast/ast.go#L1261-L1273)
does not. Both versions expose the public `File.ImportSpecs()` iterator. This
identifies a possible future compatibility edit, not a tested port. The
existing guard rejects imports before `BuildFile`; dropping the guard or
weakening admission is not a way to claim compatibility.

## Independent v0.16.1 witnesses (not candidate output)

Separately invoked the already-built pinned observer, without a rebuild, from
`/nix/store/kziagf7r5z1vzjymrxsfwsqm5h1qimzl-cuestacean-default-observer/bin/cuestacean-default-observer`
(production `default-observer` derivation `303m6ck2yx0dx5p2ljs1pxypxyds5nzn`).
Each call used a fresh process in a temporary directory, a 10-second timeout,
and `env -i` with a temporary home, unusable `PATH` and `CUE_REGISTRY=none`.
These were host invocations of the sandbox-built pinned binary, not runs in
the failed candidate build. Complete stdout bytes (including field order,
explicit nulls, exact integer and final LF) matched literal expectations from
the [Go tests](../bootstrap/oracles/default-observer/main_test.go) and
[#176 Rust controls](../bootstrap/executor/tests/default_observer.rs#L250-L257).
All successful calls had empty stderr.

| Input and observation | Operand flags | `defaultSelected` | `status` | `value` |
| --- | --- | --- | --- | --- |
| `a: *1\|2`, `inspect a` | null / null | true | concrete | 1 |
| `a: 9223372036854775807`, `inspect a` | null / null | false | concrete | 9223372036854775807 |
| Opposite defaults (`a: *1\|2`, `b: 1\|*2`), `unify a b` | null / null | false | incomplete | null |
| Same opposite defaults, `default-unify a b` | true / true | false | conflict | null |
| #176 (`a: (*1\|2)\|*3`, `b: *2\|1`), `unify a b` / `unify b a` | null / null | false / true | incomplete / incomplete | null / null |
| #176 inline source conjunctions below, `inspect forward` / `inspect reverse` | null / null | false / true | incomplete / incomplete | null / null |

```cue
forward: (((*1|2)|*3)&(*2|1))
reverse: ((*2|1)&((*1|2)|*3))
```

The v2 `raw-subsume` control on `a: 1|2` and `b: *1|2` returned
`accepted:false` for `a b` and `accepted:true` for `b a`, each matching the
complete three-field wire expectation. The separate setup witness
`import "math"` followed by `a: 1`, with `inspect a`, exited 1 with empty
stdout and exactly `imports are outside the profile` plus LF on stderr.

## Decision

Keep the slice docs-only: the scratch package and flake wiring were removed.
No test was filtered, patched or rebaselined; no fallback pinned output counts
as candidate evidence. Production observers and tests, trace, pin, corpus,
CLI parity and seed graph are untouched. A separately reviewed port must
preserve import/setup rejection, the complete v1 wire and default-flag
semantics, and the v2 relation expectations, then run the unchanged suites
and the witnesses against the fixed candidate. This result clears no upgrade
gate. No full preflight was run.
