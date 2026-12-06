# #401: Complete container-readiness CLI replay

Base `0fcace0c58cef1704e3483f927a1bb0370f81879`, Linux x86-64. This expands
[the candidate suite stop](upstream-v0.18-container-readiness.md) past the first
failed Go assertion in each affected test. It covers every Go-backed input in
[`container_readiness.rs`](../bootstrap/spec-export/tests/container_readiness.rs),
including the direct `Files::run` calls outside the shared `check` helper. It is
a **host CLI replay**, not a Cargo suite run or Nix sandbox check. No builds,
required checks, fixture edits, or pin changes were needed for this replay.
The [standalone sandbox replay](upstream-v0.18-exporter-semantic-drift.md)
subsequently reproduced this table without changing the recipes.

**Ten two-disjunct rows change category:** six reviewed/native successes turn
into candidate incompleteness, and four reviewed/native incomplete cases turn
into candidate successes. The four first stops were L04, S01, W04 and R01;
L05, L08, S02, W06, W07 and R02 also differ. Both Go pins still report conflict
in every conflict control. No exact success tree differs between lanes that
succeed on the same input. None of the semantic classifications changes under
the tested operand swaps, file argv swaps, or filename changes.

## Replay and reading the matrix

- Each row stages **two distinct files**. Except for T02/T03's literal scopes,
  the first is `package p\n{definitions}\n` (including the blank line for no
  definitions); the second is `package p\n{value:{expression}}\n`. Keep the
  displayed declaration order. `A` vs `B` means both `(A)|(B)` and `(B)|(A)`,
  including the test's identical twins. Other expressions are used literally;
  `\|` in a table escapes a Markdown pipe, not a byte in the source.
- For each expression, use both names `schema.cue`, `program.cue` and
  `unrelated-z.cue`, `unrelated-a.cue`. File content stays attached to its role;
  test both argv permutations under each spelling. Go receives exactly `export`
  then the two relative filenames; native receives just the two filenames.
  There is no combined file, package operand, extra flag, or native fallback.
  Both spellings still sort the program filename before the schema filename;
  they are not a test of reversing lexical filename sort.
- Coverage is 53 source recipes: 32 `alternatives` rows and 21 single-expression
  rows, giving 85 ordered occurrences per layout (including the identical
  twins), 340 fresh processes per lane, 1,020 total. T02, T03, D02, D03, O01 and
  O02 originally invoke Go under one layout each; their other layouts here are
  additional observations on the same source bytes, not required assertions.
- Read outcome columns in **reviewed / candidate / native** order. One code
  means all three agree. `S` = exit 0 and exact complete JSON `{"value":<payload>}`
  with empty stderr. Payloads are independent expectations from the Rust test,
  or, for candidate-only successes, handwritten from the source fields and
  literals. JSON comparison preserves types, list positions, integer precision,
  and decoded object keys; it does not require object member order. `—` means
  none succeeded.
- Failures always have empty stdout and nonempty stderr. `I` means incomplete
  (Go exit 1 with `incomplete value`; native exit 2 with `incomplete export
  demand`). `C` means conflict (Go exit 1 with `conflicting values` or `field
  not allowed`; native exit 2 with `conflicting constraints`). `D`, `B`, `U`
  are native exit 2 limits or profile rejections, defined below, **not**
  semantic negatives for Go.

### L — List bounds, not projected JSON

All first files have empty definitions.

| ID | Expression or operands | Outcome | Exact success payload |
| --- | --- | --- | --- |
| L01 | `[1,...int]` vs `[1]` | I | — |
| L02 | `[...int]` vs `[]` | I | — |
| L03 | `[1,...int]` vs `[1,...int]` | S | `[1]` |
| L04 | `[1,...int]` vs `[1,...string]` | S / I / S | `[1]` |
| L05 | `[...int]` vs `[...string]` | S / I / S | `[]` |
| L06 | `[1]` vs `[1]` | S | `[1]` |
| L07 | `[]` vs `[]` | S | `[]` |
| L08 | `([1,...int]&[1,...string])` vs `[1,...int]` | S / I / S | `[1]` |
| L09 | `([...int]&[...string])` vs `[]` | I | — |
| L10 | `([1,...int]&[1,...string])` vs `[1]` | I | — |
| L11 | `[1,...(int&string)]` vs `[1]` | I | — |
| L12 | `[1]` vs `[2]` | I | — |
| L13 | `true` vs `true` | S | `true` |
| L14 | `1` vs `1` | S | `1` |
| L15 | `[1,...int]&[1,"x"]` | C | — |

The candidate still accepts identical open tails and still refuses fixed/open
alternatives. Different tails and the contradictory unseen tail in L08 are
incomplete, not conflicts; L15 exercises an incompatible **present** element
(`value.1: conflicting values` on both Go pins).

### S — Structural closedness, not definition identity

S01–S04 and S06 use `#D:{a:1}`, `#E:{a:1}`, `#Empty:{}` in that order. S05 has
empty definitions. S07 uses `#D:{a:1}`, `#F:{x:{a:1}}`, `#H:{x:#D}` in that order.

| ID | Expression or operands | Outcome | Exact success payload |
| --- | --- | --- | --- |
| S01 | `#D` vs `{a:1}` | I / S / I | `{"a":1}` |
| S02 | `#Empty` vs `{}` | I / S / I | `{}` |
| S03 | `#D` vs `#E` | S | `{"a":1}` |
| S04 | `#D` vs `(#D&{a:1})` | S | `{"a":1}` |
| S05 | `{a:1,b:2}` vs `{b:2,a:1}` | S | `{"a":1,"b":2}` |
| S06 | `#D&{b:2}` | C | — |
| S07 | `#F` vs `#H` | S | `{"x":{"a":1}}` |

Both Go pins reject the actual extra field in S06 (`value.b: field not
allowed`). Candidate success for S01/S02 is not evidence that it dropped that
conjunction check.

### W — Positions of open and closed containers

W01–W06 use the same `#D:{a:1}` definition, even where unused. W07 has empty
definitions.

| ID | Operands | Outcome | Exact success payload |
| --- | --- | --- | --- |
| W01 | `{xs:[1,...int]}` vs `{xs:[1]}` | I | — |
| W02 | `{a:[1,...int],b:[1]}` vs `{b:[1,...int],a:[1]}` | I | — |
| W03 | `[[1,...int],[1]]` vs `[[1],[1,...int]]` | I | — |
| W04 | `{a:#D,b:{a:1}}` vs `{b:#D,a:{a:1}}` | I / S / I | `{"a":{"a":1},"b":{"a":1}}` |
| W05 | `[{a:[1,...int]},[1]]` vs `[{a:[1]},[1,...int]]` | I | — |
| W06 | `{a:[#D],b:[{a:1}]}` vs `{b:[#D],a:[{a:1}]}` | I / S / I | `{"a":[{"a":1}],"b":[{"a":1}]}` |
| W07 | `{z:[1,...int],a:{x:[2]}}` vs `{a:{x:[2]},z:[1,...string]}` | S / I / S | `{"a":{"x":[2]},"z":[1]}` |

Positioned closed-record witnesses change category even under lists (W06).
Positioned open-list controls still fail to yield one complete value
(W01–W03, W05); equal open prefixes with different tails at the same nested
position no longer suffice in W07.

### T — Lexical capture and separate template instances

`\n` denotes a literal newline; T02 and T03 show the complete file pairs.

| ID | Definition text and expression, or literal file pair | Outcome | Exact success payload |
| --- | --- | --- | --- |
| T01 | `let X={a:1}\n#Open:X\n#D:{a:1}`; `#Open` vs `#D` | S | `{"a":1}` |
| T02 | `package p\n` and `package p\nlet X=[1,...int]\n{value:X\|[1]}\n` | I | — |
| T03 | `package p\nlet X={a:1}\n#D:X\n` and `package p\nlet X={a:2}\n{value:{captured:#D,local:X}}\n` | S | `{"captured":{"a":1},"local":{"a":2}}` |
| T04 | `let X=[1,...int]\n#L:X`; `{fixed:#L&[1,2],open:#L,again:#L&[1]}` | S | `{"fixed":[1,2],"open":[1],"again":[1]}` |

### R — Productive recursion and inherited closure

All rows use `#R:{children:[...#R]}` and `#S:{children:[...#S]}` in that order.

| ID | Expression or operands | Outcome | Exact success payload |
| --- | --- | --- | --- |
| R01 | `#R` vs `#S` | S / I / S | `{"children":[]}` |
| R02 | `#R&{children:[{}]}` vs `#S&{children:[{}]}` | S / I / S | `{"children":[{"children":[]}]}` |
| R03 | `#R&{children:[{}]}` vs `{children:[{children:[]}]}` | I | — |
| R04 | `#R&{children:[{extra:1}]}` | C | — |
| R05 | `{one:#R&{children:[{}]},two:#R}` | S | `{"one":{"children":[{"children":[]}]},"two":{"children":[]}}` |

Both the empty and populated recursive disjunction become incomplete. In R02
candidate stderr starts `value: incomplete value {children:[{children:[]}]}`
and names the same displayed value for the other alternative. R04 remains a
conflict (`value.children.0.extra: field not allowed`); R05's two independent
instances still export, so R01/R02 are not a general recursion failure.

### C — Contextual refinement and recovery of fixed shapes

Empty definitions except C06's `#D:{a:1}` and C09's `#L:[1,...int]`.

| ID | Expression or operands | Outcome | Exact success payload |
| --- | --- | --- | --- |
| C01 | `([1,...int]\|[1])&[1]` | S | `[1]` |
| C02 | `[1]&([1]\|[1,...int])` | S | `[1]` |
| C03 | `([1,...int]\|[1])&[1,2]` | S | `[1,2]` |
| C04 | `[1,2]&([1]\|[1,...int])` | S | `[1,2]` |
| C05 | `([1,...int]&[1])` vs `[1]` | S | `[1]` |
| C06 | `(#D\|{a:1})&#D` | S | `{"a":1}` |
| C07 | `({xs:[1,...int]}\|{xs:[1]})&{xs:[1]}` | S | `{"xs":[1]}` |
| C08 | `([1,...int]\|[1])&[2]` | C | — |
| C09 | `{first:(#L&[1])\|[1],second:#L,third:(#L&[1,2])\|[1,2]}` | S | `{"first":[1],"second":[1],"third":[1,2]}` |

The incompatible meet remains a conflict (`value.0: conflicting values` on
both Go pins). The successful contextual refinements are not qualifications
of the unrefined disjunctions.

### D and O — Go-backed resource and profile boundaries

For D01/D02, `chain(n)` has one `#Ni:[#N{i+1}]` definition per line in ascending
`i=0..n-1`, ending with `#Nn:1` (indices substituted as decimal). `J(n)` is the
exact integer `1` nested inside `n` singleton JSON arrays, before the outer
`value` wrapper. D03's `X34000` is exactly 34,000 ASCII `x` characters: use
`#D:{a:"<X34000>"}` with the literal string, not an identifier, in the first
file. `D` is `resource limit: output depth`, `B` is `resource limit: copied
strings`, and `U` is `unsupported: syntax outside export profile`.

| ID | Definition text; expression | Outcome | Exact success payload |
| --- | --- | --- | --- |
| D01 | `chain(30)`; `#N0` | S | `J(30)` |
| D02 | `chain(31)`; `#N0` | S / S / D | `J(31)` |
| D03 | Literal string definition above; `#D\|#D` | S / S / B | `{"a":"<X34000>"}` with the exact string |
| D04 | Empty; `{a:[1]}` | S | `{"a":[1]}` |
| O01 | Empty; `{a?:1}` | S / S / U | `{}` |
| O02 | `#Unused:{a?:1}`; `{a:1}` | S / S / U | `{"a":1}` |

The added root object is part of the native depth accounting. Both Go pins
still succeed past the native depth and copied-string limits, and on both
optional-field inputs, including the unused definition. These are preserved
Go-vs-native boundaries, not changes between Go versions.

## Byte-level sensitivity within a lane

Changing **file argv order alone** changed no stdout or stderr bytes. The
following differences preserve exit status, JSON tree, and diagnostic category
as applicable. These lists exhaust the observed byte variations within each
lane; they are not cross-pin comparisons of diagnostic strings.

| Changed factor and stream | Reviewed | Candidate | Native |
| --- | --- | --- | --- |
| Filenames, stdout | — | — | — |
| Filenames, stderr | L15, S06, R04, C08 | Those same conflicts and every candidate `I` row | — |
| Disjunct order, stdout (object member order) | S05, W07 | S05, W04, W06 | — |
| Disjunct order, stderr (displayed alternatives) | L12, W02, W04, W06 | L12, W02, W07 | — |

For example, the candidate attaches a program source location to L04's
`value: incomplete value [1] | [1]`; it changes with the staged filename.
The rendered `|` alternatives in W02 change order but do not become a single
value. The native CLI's successful bytes are stable within each row; no
claim is made here about byte equality to a separately invoked Rust API.

## Native-only checks not replayed as Go cases

The library/API checks are still part of the required test, not additional
Go cases. The host CLI matrix does not execute `export(a,b)` repeatedly in
one process, compare its returned JSON/bytes with the CLI, or measure
`export_with_limit`. In particular, the minimum-work search using
`let X={a:[1,...int]}\n#D:X` with `#D`, `#D|#D` and `{a:#D,b:#D}` is native-only.
The cumulative child/branch work, baseline and minimum-minus-one rejections,
exact-minimum recovery and invalid work budgets `0` and `4097` have no Go
equivalent here. D04 replays the Go-backed recovery **input**, not a proof
of in-process recovery after a depleted budget. No scanner-boundary test is
folded into this matrix.

## Pinned executables and reproduction

The reviewed Go path is from the base's `native-spec-tests` derivation
`374w79mwkcnp36v7wpnaxaj5cr0r4mc5-cuestacean-spec-export-tests-0.1.0.drv`.
Its `cue version` says `(devel)` and its language version is v0.16.1; the
reviewed source is `6d609d768f1686f9a3a2a20197cacdbb70e5c79d`. The
[fixed candidate](upstream-v0.18-candidate-cli.md) reports v0.18.0 for both
executable and language; its source is `81b90d2963ed1d60b99306e45507fe6d73f37bb5`.
Both report Go 1.26.10. Native is the base flake's installed `spec-export`
package (`ck2rsjdllhi6863pxibi1205bcfzv29y-cuestacean-spec-export-0.1.0.drv`),
not a binary built for this replay. Offline evaluation at the base resolved
the existing outputs; the test source was byte-identical to the required
derivation's staged `container_readiness.rs`.

| Lane | Executable under `/nix/store/` | Executable SHA-256 |
| --- | --- | --- |
| Reviewed | `nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue` | `e67cd476bb3e54cab81b60a3a041fdc969377d659001984368bfe28a77ec294a` |
| Candidate | `23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue` | `9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb` |
| Native | `438z72jnsak73fqvyfmh2h6alqnbhhjx-cuestacean-spec-export-0.1.0/bin/cuestacean-spec-export` | `125cc07ab3e9a83f4f35662829c6a972ebe1a2ee14214f94757b075479c8f83c` |

From the repository root with these **already realized** inputs, run the
[checked replay](replay-container-readiness.py) in a new Linux user/network
namespace (`ip -brief link` showed only loopback, down). Do not fall back to
an unisolated run if namespaces or pins are unavailable. The script checks
the exact test source and executable hashes and compares the three lanes to
the independent values/classifications. Each invocation has a timeout and a
cleared inherited environment. Go gets a private temporary home and tmpdir,
an unusable `PATH`, and `CUE_REGISTRY=none`; native gets only the unusable
`PATH`, as in the test. The script makes no Nix or build calls.

```sh
python=/nix/store/1dhnkvvsw398m8haq18mjx6i95yid3dr-python3-minimal-3.13.17/bin/python3
env -i /run/current-system/sw/bin/unshare -Urn \
  "$python" -IB docs/replay-container-readiness.py
```

**Disposition:** keep the reviewed oracle and required assertions. Preserve
both directions of divergence as separate compatibility evidence; a candidate
incomplete result is not interchangeable with conflict, and a candidate
success is not enough to admit the same shape natively. The replay neither
explains upstream internals nor qualifies the candidate exporter suite in
debug/release, the full required checks, or a production upgrade.
