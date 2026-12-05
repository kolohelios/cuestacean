# Go CUE v0.18.0 conformance pilot

This [#401](https://github.com/kolohelios/cuestacean/issues/401) pilot compares
three unchanged-archive rejections, four positive export/vet cases, five
`json_syntax_error.txtar` rejections, three ordinary-JSON `encoding_jsonl.txtar`
exports, four typed relative-file and three absolute package-operand
`cmd_filetypes.txtar` assertions, and one concrete-vet probe for
`resolve/023_correct_error_messages.txtar` across the existing packaged
Cuestacean, the required Go CUE v0.16.1 and the isolated Go CUE v0.18.0
candidate. It also replays the ten previously untested v11 `cmd_filetypes`
passes and observes the unsupported bare lookup. The unchanged `dotfile.txtar`
and `issue425.txtar` cohort records
one directory-export observation and one vet observation (both Go CLIs succeed;
native refuses admission). Two additional candidate-only `cmd_filetypes.txtar`
assertions observe the nested-module boundary without claiming reviewed or
native parity. The JSON syntax, encoding and relative-file filetypes
extensions started from `a895b5b1456e13ce8d18d17b85c8fd0ec7c1ae32`,
`a32f7e7d3e264c77e29deb157f40d4839f21cdb3` and
`fdb035b5d5192e4345919c358c93e2a14765c5b7`, respectively. All reuse the original
pilot binaries, including native from `0e627ec493966e56fc57420a5b7bbc0f4ae4a9e9`.
None changes the pin, assertions or baseline of the
[required runner](upstream-conformance.md). The pilot is not an upgrade verdict
or new conformance credit.

## Exact inputs

The pilot uses already-realized `x86_64-linux` outputs. The two Go CLI derivations
reference the source derivations that produce the respective roots below; both
CLIs were selected by read-only evaluation at the base with the locked Nixpkgs
`ac588ef1c914865dad517b337ea0eb9694a4021c`. The native package is the `cuestacean`
output selected at that same base. The pilot checks both full-tree NAR hashes and
all three executable SHA-256 digests before staging fixtures. The JSON report
includes the exact executable paths, source roots, hashes and source pins.

| Role | CLI derivation | Fixture source root (under `/nix/store`) |
| --- | --- | --- |
| Native | `xzz1amz1d47fs43w48fgw5m1bswxqv3j-cuestacean.drv` | Uses reviewed archive bytes unless explicitly observing candidate source |
| Reviewed | `cxgwbvkhgrz3jzy702jhqwm2ysxidi5b-cue-0.16.1.drv` | `f2wbig2h7zi6q39ynn7sakvp50m4j3i5-source` (`6d609d768f1686f9a3a2a20197cacdbb70e5c79d`) |
| Candidate | `7kcdn1rza8zrapmbq6n07yijcg37fja1-cue-v018-candidate-0.18.0.drv` | `7cbl1p0didfw4h2z2bk5lk1s09cmla2f-cue-81b90d2963ed1d60b99306e45507fe6d73f37bb5-source` (`81b90d2963ed1d60b99306e45507fe6d73f37bb5`) |

The candidate executable is
`/nix/store/23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue`.
Its [build receipt](upstream-v0.18-candidate-cli.md) records the fixed vendor
hash and why the version string alone does not identify the commit. The
candidate derivation references the fixed source, the vendor derivation
`9mnkk4mvd689vdgs1p0b6g8q7q4jv4ar-cue-v018-candidate-vendor.drv`, and Go 1.26.10.
Observed `cue version` output identifies the reviewed executable as `(devel)`
with language v0.16.1 and the candidate as v0.18.0 with language v0.18.0; both
report Go 1.26.10. The JSON syntax extension confirmed the CLI outputs and
source edges with read-only `nix-store --query` calls: the reviewed CLI
references `jma8gpdq79kgbrbfyyh895kpwicaizv8-source.drv`, and the candidate
references `l89q9qk2sbdfq6j0apswj6y59mrrvamv-cue-81b90d2963ed1d60b99306e45507fe6d73f37bb5-source.drv`.
The declared outputs of those source derivations are exactly the roots above.
Reproduction uses the fixed output paths and hashes, not the presence of local
`.drv` files or the version strings as authentication.

## Unchanged archives: rejection controls

All upstream fixtures in the pilot are Apache-2.0 and stay in the pinned source
trees. For these two script archives the pilot requires byte-for-byte archive
equality, then uses the reviewed copy for all three CLIs. It stages
every unchanged member, including the `issue174` enclosing module (language
v0.9.0), with the original typed argv.
No script, shell command from an archive, or upstream harness runs. Earlier
`vet_trailing` blocks are read-only; its JSONL and other command blocks are not
exercised.

| Upstream archive under `cmd/cue/cmd/testdata/script` | Case | Native | Reviewed | Candidate |
| --- | --- | --- | --- | --- |
| [`issue174.txtar`](https://github.com/cue-lang/cue/blob/6d609d768f1686f9a3a2a20197cacdbb70e5c79d/cmd/cue/cmd/testdata/script/issue174.txtar) | `reject-missing-package-declaration` | Pass: byte-zero package admission diagnostic | Pass: exact `expect-stderr` | Pass: same exact `expect-stderr` |
| [`vet_trailing.txtar`](https://github.com/cue-lang/cue/blob/6d609d768f1686f9a3a2a20197cacdbb70e5c79d/cmd/cue/cmd/testdata/script/vet_trailing.txtar) | `vet-trailing-garbage` | Pass: trailing JSON at line 4 column 1 | Pass: invalid `h` after top-level value at `4:1` | Known diagnostic drift: file wrapper omitted |
| Same | `vet-trailing-mismatch` | Pass: trailing JSON at line 4 column 1 | Pass: invalid `{` after top-level value at `4:1` | Known diagnostic drift: file wrapper omitted |

All nine fixture invocations exited 1 with empty stdout. In the vet rows the
reviewed diagnostic begins `invalid JSON for file "<workdir>/<file>": `;
the candidate begins `invalid JSON: ` and retains the same token, category
and relative filename/position on the next line. The original upstream regex
accepts both forms. The pilot additionally checks the complete Go diagnostics
(only the reviewed staging prefix can vary) and recognizes just this exact
candidate text change. Neither row is evidence of semantic drift, schema
conflict, or support for vet aggregation. A candidate result outside these
contracts stays an unexpected mismatch; it is not assumed to be semantic drift.

## Changed archives: literal export and concrete vet

The only evaluator archives admitted are `cue/testdata/export/000.txtar` and
`cue/testdata/export/003.txtar`. The reviewed archive must have a zero-byte
preamble and exactly `in.cue`, `out/compile`, `out/eval/stats` and `out/evalalpha`.
The candidate must have exactly the preamble line below (UTF-8, one final LF),
and the same member names except for the removed `out/compile`. Its
`out/eval/stats` changes `Disjuncts` from 1 to 0; `out/evalalpha` is unchanged.
These are changes to fixture metadata and evaluator dumps, not CLI differences.

```text
#inlinetest:exclude skip — tests export format, not evaluator semantics
```

Both archive SHA-256s must match the corresponding receipt and `in.cue` must
be byte-identical across the trees. Each Go CLI gets every original member of
its respective archive; native gets every member from the reviewed archive.
No members are removed, rewritten or overlaid; the preamble is checked, not
executed. Neither Go's output nor the archived dumps supply the expectation.
The pilot reuses the required runner's independently authored JSON string
literals and its silent vet contract. The required runner's own setup guards
are unchanged.

| Archive (`cue/testdata/export/`) | Reviewed SHA-256 | Candidate SHA-256 | Shared `in.cue` SHA-256 |
| --- | --- | --- | --- |
| `000.txtar` | `4f195886888dc4c5e5bc860b2dfe750b613e9cc2002876a8e413303ed98f6cdd` | `d65247000b152e3508221835f58b244c01fc578ac520cff02f0fd8dc783c0d7b` | `11fc90bd25a4139f105bf5c0423c47ba4b1066cd221fabd4e255bd7d0f1b3758` |
| `003.txtar` | `5bac57c6b371c1196544e677ac3f3dd7eebf4dbddacec8c175ead29193b804e1` | `e8b3cb7b32b19be6adf9959d085a5f8feb239ae5a97430f1432c79920c7a5f17` | `1b7c4694bfec86a372c8b3fbd31482797cba3d68a0721b205d30a23425602309` |

All twelve positive invocations passed, with exit 0 and empty stderr. All three
CLIs emitted the same bytes for `export in.cue`: `"hello"` for `000` and
`"hello\nworld"` (JSON-escaped line break) for `003`, each followed by LF.
`vet -c in.cue` produced no output on either stream. No positive case showed CLI
output or exit-status drift.

## Changed script: JSON syntax rejection

[`json_syntax_error.txtar` (reviewed)](https://github.com/cue-lang/cue/blob/6d609d768f1686f9a3a2a20197cacdbb70e5c79d/cmd/cue/cmd/testdata/script/json_syntax_error.txtar)
and [the candidate copy](https://github.com/cue-lang/cue/blob/81b90d2963ed1d60b99306e45507fe6d73f37bb5/cmd/cue/cmd/testdata/script/json_syntax_error.txtar)
contain the same five read-only `export` commands. Only the preamble changes:
comments describe Go 1.27's JSON v2 offsets, all stderr assertions gain end
anchors, and `x1`, `x2` and `x5` allow alternative columns (`2`, `5` and `11`
respectively). The pilot pins the raw preamble (all directives, comments and
whitespace) and the complete archive separately for each source role.

| Source role | Archive SHA-256 | Directive preamble SHA-256 |
| --- | --- | --- |
| Reviewed (also native) | `3009c000a94096745be4df99a21a8ad4a632af5d17720100cb6d5c3b3813e5b0` | `706af76e7fd2223df4be9fe649aaec91e090ecc40ee088b83263951ff426415d` |
| Candidate | `ef5e6c8889734aedfc862190b5ef2835cf01ffa14c1a3aa7c2d5634f3af3fbde` | `c311b0727d5f32a7304db622878345f7175f8b44255897d6701a70ea16b3d95b` |

The member set must be exactly `x1.json` through `x4.json` and `x5.jsonl`, and
all five member byte strings, including the zero-byte `x4.json`, must match
across sources. The pilot stages the complete original member map from each
role's source (reviewed for native) for every invocation. It passes fixed
`["export", FILE]` arguments; it does not interpret the script, apply its
regexes at runtime, rewrite a file, or run any command from the preamble.

All fifteen invocations exited 1 with empty stdout. Both Go executables
reported the same decoder message and `./FILE:line:column` per case, at the
exact Go 1.26.10 positions below. Reviewed stderr starts with
`invalid JSON for file "<workdir>/<file>": `; only the staging prefix varies.
The candidate starts with `invalid JSON: ` and must match the entire remaining
message and location, including its newline. Each candidate row is
`known-diagnostic-drift`, not `pass`. The alternative offsets in the candidate
script are **not** accepted for these binaries. The native column below gives
its exact message after `cuestacean: `.

| Operand | Go diagnostic and position (both roles) | Native diagnostic and outcome |
| --- | --- | --- |
| `x1.json` | `invalid character '"' after object key:value pair`, `4:3` | ``invalid JSON: expected `,` or `}` at line 4 column 3`` — pass |
| `x2.json` | `invalid character ':' after top-level value`, `1:6` | `invalid JSON: trailing characters at line 1 column 6` — pass |
| `x3.json` | `invalid character 'b' looking for beginning of value`, `1:1` | `invalid JSON: expected value at line 1 column 1` — pass |
| `x4.json` | `unexpected end of JSON input`, `1:1` | `invalid JSON: EOF while parsing a value at line 1 column 0` — pass |
| `x5.jsonl` | `invalid character ']' looking for beginning of value`, `8:12` | `input must be an explicit .cue/.json file or - for stdin` — unsupported |

The exact native file-format refusal is a required control for `x5.jsonl`, not
an acceptable malformed-input diagnostic from either Go role. No native JSON
Lines parsing or general JSON/JSONL parity is established.

## Changed script: ordinary JSON exports in `encoding_jsonl`

[`encoding_jsonl.txtar` (reviewed)](https://github.com/cue-lang/cue/blob/6d609d768f1686f9a3a2a20197cacdbb70e5c79d/cmd/cue/cmd/testdata/script/encoding_jsonl.txtar)
and [the candidate copy](https://github.com/cue-lang/cue/blob/81b90d2963ed1d60b99306e45507fe6d73f37bb5/cmd/cue/cmd/testdata/script/encoding_jsonl.txtar)
differ only in the script preamble. The two selected rejection assertions change
from `invalid JSON .* after top-level value` to
`invalid JSON: invalid character .* after top-level value`. An unadapted `import`
assertion also changes. The pilot guards the complete archive and raw directive
preamble separately for each source role:

| Source role | Archive SHA-256 | Directive preamble SHA-256 |
| --- | --- | --- |
| Reviewed (also native) | `921de86100a91d2da2b31ef81398ecadbdfaeb0988303e5b83ef25004354ef96` | `65e53cccbf6a46c078dda528625c16e2c6076b146dcc01164fcb5c2c0d4d64ed` |
| Candidate | `415188c57541f8dc3c1b10cce4fa19948eb71f150b7f266dc4f46e4525fd67f6` | `daa6bfa5dc907f9202b13d1cf28a226fb04d688f1ee6ed33491e02b388b8de57` |

All nine named members are byte-identical across pins and staged unchanged from
the respective archive (reviewed for native). Exactly the three existing v11
adaptations run. Preceding commands only read the fixtures; no JSONL export,
`import`, `rm`, or other script command is executed to prepare the rows. In
particular, `json:` is a separate argv element and `input-none.none` keeps its
original filename. The remaining script stays unadapted; these rows test no
JSON Lines support.

| Case | Exact argv | Native / reviewed | Candidate versus reviewed |
| --- | --- | --- | --- |
| `export-input-one` | `export input-one.json` | Both pass | Pass; no exit or stdout/stderr byte difference |
| `reject-input-many` | `export input-many.json` | Both pass | `known-diagnostic-drift`; only the file wrapper is omitted |
| `reject-json-input-none` | `export json: input-none.none` | Both pass | `known-diagnostic-drift`; only the file wrapper is omitted |

The successful export exits 0 with empty stderr. Each role's strict JSON must
match the independent original `export-one.stdout` (`{"a": "json one"}` as a
value), not the input or another executable's output. In addition, both Go
stdout byte strings exactly equal the archived golden (including indentation
and final LF); native emits the same value in compact JSON.

Both negative rows exit 1 with empty stdout. For either operand `FILE`, Go
stderr has the exact tail `invalid character '{' after top-level value:\n    ./FILE:2:1\n`
(where `\n` denotes LF). Reviewed prefixes the tail with
`invalid JSON for file "<workdir>/FILE": `; only the staging path prefix can
vary. Candidate prefixes it with `invalid JSON: `. Native stderr is exactly
`cuestacean: invalid JSON: trailing characters at line 2 column 1` plus LF.
A filename, filetype, setup or unrelated JSON error does not satisfy these
contracts. The two wrapper changes are diagnostic drift, not passes or evidence
of a semantic difference.

## Changed script: typed relative files in `cmd_filetypes`

[`cmd_filetypes.txtar` (reviewed)](https://github.com/cue-lang/cue/blob/6d609d768f1686f9a3a2a20197cacdbb70e5c79d/cmd/cue/cmd/testdata/script/cmd_filetypes.txtar)
asserts `invalid JSON for file` for both explicit `json:` operands;
[the candidate copy](https://github.com/cue-lang/cue/blob/81b90d2963ed1d60b99306e45507fe6d73f37bb5/cmd/cue/cmd/testdata/script/cmd_filetypes.txtar)
asserts `invalid JSON` instead. The candidate also changes the absolute path
assertions and adds a nested module and two module-boundary assertions. The
pilot pins the whole archives and raw directive preambles independently:

| Source role | Archive SHA-256 | Directive preamble SHA-256 |
| --- | --- | --- |
| Reviewed (also native) | `bfbf9f04c95c0c8e9fd0b2f35c8344bdc5b448d86a5a8ccaf893e54bf5dc8046` | `30684d005f88a032406aaecb67c9675c664a007dd9b61c4ed399699a446170b8` |
| Candidate | `ea8015255b35eb22e22349f06c7592201e8edbf53968d38ff7f4f047d27efe2b` | `e99080bda78a60d8a234851972fbc35284d162544a78cec688e07e5f0dfc445e` |

All four shared members (`cue.mod/module.cue`, `somefile.cue`,
`somepkg/somefile.cue` and `export.golden`) must be byte-identical. Each role
stages every member of its own archive unchanged (reviewed for native), including
`nested/cue.mod/module.cue` and `nested/x.cue` for the candidate only. Each
relative-file invocation starts at the archive root in a fresh directory.
Earlier exports are read-only, including the candidate's absolute directory
exports. The only preceding mutation is `cp somefile.cue somefile`.
The pilot checks the exact assertion pairs on the correct side of that one copy
and stages `somefile` from the original bytes only for those post-copy rows.
It runs fixed argv with the type as a separate argument. Nothing in the
preamble is interpreted or executed as a script, including `cp` and `cd`.

| Existing v11 case | Exact argv | State | Native / reviewed | Candidate |
| --- | --- | --- | --- | --- |
| `reject-json-file` | `export json: somefile.cue` | Before copy | Both pass | `known-diagnostic-drift` |
| `export-cue-file` | `export cue: somefile.cue` | Before copy | Both pass | Pass |
| `reject-json-extensionless` | `export json: somefile` | After copy | Both pass | `known-diagnostic-drift` |
| `export-cue-extensionless` | `export cue: somefile` | After copy | Both pass | Pass |

The two `cue:` rows exit 0 with empty stderr and strict JSON matching the
archived `export.golden` (`{"a": 5}` as a value). Both Go binaries also match
its exact bytes; native emits compact JSON. The two `json:` rows exit 1 with
empty stdout. Both Go binaries must report exactly
`invalid character 'a' looking for beginning of value:\n    ./FILE:1:1\n`
for the actual operand (`\n` denotes LF). Reviewed prefixes this tail with
`invalid JSON for file "<workdir>/FILE": ` (only the staging prefix varies),
and the candidate prefixes it with `invalid JSON: `. Native must emit exactly
`cuestacean: invalid JSON: expected value at line 1 column 1` plus LF. A missing
file, wrong filetype or setup failure is not a matching rejection, and the
wrapper change is not a pass or semantic drift.

### Absolute package operands in `cmd_filetypes`

This extension starts from `eab8971f08f64ce25413ffe03bcfc8d46ce75d72`. It reuses
both whole-archive and raw directive receipts above, the full per-role member
sets, and the same in-memory copy staging as the relative-file rows. The guard
checks each selected original assertion block, including both platform branches
in the reviewed preamble, and its position before or after the one literal
copy. The candidate's later absolute `somepkg` command inside `nested` is a
separate assertion, covered below.

For each role and row, a fresh physical temporary root contains `work/`, a
private `home/`, and the empty parent `cue.mod/` marker made by both upstream
harnesses. The current directory is `work/`, with the archive's unchanged root
module (`mod.test/test`, language `v0.9.0`). The candidate's original nested
module files are staged but not entered. Only the extensionless row stages
`somefile` from the original `somefile.cue` bytes. Earlier exports do not
supply state. The separate pilot launcher uses the runner's resource limits;
v11's launcher cannot bind these operands inside its private cwd without
expanding its allowlist. For these rows the launcher takes only the three fixed
operand forms, checks each staged directory or copied file, and passes
`[binary, "export", absoluteOperand]`, retaining the deliberate trailing `/`.
The report's `${WORK}${/}` notation is a receipt, not executable text. Neither
shell expansion nor upstream scripts run.

| Report case | Operand under fresh `work/` | Reviewed Go v0.16.1 (Linux) | Candidate Go v0.18.0 |
| --- | --- | --- | --- |
| `absolute-package` | `somepkg` | Exit 1, absolute-directory diagnostic | Exit 0, exact `export.golden` stdout, empty stderr |
| `absolute-package-slash` | `somepkg/` | Exit 1, same diagnostic with trailing slash preserved | Exit 0, exact `export.golden` stdout, empty stderr |
| `absolute-extensionless` | `somefile` (after copy) | Exit 1, absolute-directory diagnostic even for the file | Exit 1, `./somefile is a file and not a package directory` |

Every rejection above has empty stdout and matches the specified stderr,
including its final LF. The full reviewed message is `cannot use absolute directory "PATH"
as package path` with `PATH` equal to the actual absolute argv element, not
any matching filename or suffix. Only after matching does the report replace
that path with the symbolic operand. Both candidate exports match the original
archived `{"a": 5}` golden byte-for-byte (SHA-256
`a28d3b617d5c57c761c1fad5f6e0700ad57b0997e2f7a9da1af5b73a199f70aa`).
The two Go roles pass their own contracts, not a cross-version parity check.
Native exits 1 with empty stdout and exactly
`cuestacean: input must be an explicit .cue/.json file or - for stdin` plus LF
in all three rows. This is `unsupported` at operand admission, not a package
load or a pass. Candidate runs only after both the reviewed rejection and
that exact native refusal match.

Windows branches, harness cache/language-version settings, and proxy/registry
setup are not replayed. The local commands use the archived modules without
registries or `mod init`. The required v11 rows keep their original outcomes,
including `unsupported` for the three absolute package operands and bare lookup.

### Remaining explicit `cmd_filetypes` ledger cases

[#522](https://github.com/kolohelios/cuestacean/pull/522) reconciles required
v11 against the **fixed** v10 pilot. This extension replays exactly its eleven
previously unmapped `cmd_filetypes` rows; it does not update the
[ledger](upstream-v0.18-reconciliation.md) or give it a new input. The table
lists the unchanged assertion pairs by line in the two original archives.
`""` means one empty argv element, and `${WORK}${/}` denotes the physical
`work/` path plus `/`, not shell syntax to execute.

| Case | Exact argv after the executable | Reviewed / candidate lines | Copy staged? | Outcome |
| --- | --- | --- | --- | --- |
| `reject-empty-file-name` | `export ""` | 2–3 / 2–3 | No | Pass in all roles |
| `reject-unknown-filetype` | `export cue+date: somefile.cue` | 6–7 / 6–7 | No | Pass in all roles |
| `export-file` | `export somefile.cue` | 18–19 / 18–19 | No | Pass in all roles |
| `export-dot-file` | `export ./somefile.cue` | 20–21 / 20–21 | No | Pass in all roles |
| `export-absolute-file` | `export ${WORK}${/}somefile.cue` | 22–23 / 22–23 | No | Pass in all roles |
| `export-package` | `export ./somepkg` | 26–27 / 26–27 | No | Pass in all roles |
| `export-package-slash` | `export ./somepkg/` | 28–29 / 28–29 | No | Pass in all roles |
| `export-cue-dot-extensionless` | `export cue: ./somefile` | 46–47 / 43–44 | Yes | Pass in all roles |
| `export-cue-absolute-extensionless` | `export cue: ${WORK}${/}somefile` | 48–49 / 45–46 | Yes | Pass in all roles |
| `reject-bare-extensionless` | `export somefile` | 52–53 / 49–50 | Yes | Both Go roles pass; native `unsupported` |
| `reject-relative-file-as-package` | `export ./somefile` | 55–56 / 52–53 | Yes | Pass in all roles |

One closed allowlist binds these literal argv and checks the exact assertion
pairs, their order and their side of the single copy in both hash-pinned
archives. The bounded launcher starts each role in its own physical `work/`
with the same empty parent `cue.mod/` marker and private home as the absolute
package probes. It retains the original root module and all other members
for the selected source, including the candidate-only nested members (not
entered). Native uses reviewed members. The four post-copy rows stage the
original `somefile.cue` bytes as `somefile` before invocation. The reports
record cwd, copy state and staged member hashes per role. No harness, `cp`,
`cd`, registry, or shell runs. Only the two allowlisted absolute file argv
bind to physical paths; `cue:` stays a separate argument and `./somepkg/`
retains its slash.

The seven exports each exit 0 with empty stderr. Every role independently
matches strict JSON against the literal value `{"a": 5}`; each Go stdout also
matches the exact `export.golden` bytes, including indentation and final LF.
The native run emits `{"a":5}` plus LF. The four rejects each exit 1 with
empty stdout and exactly one of the following stderr lines plus LF:

| Case | Both Go roles | Native |
| --- | --- | --- |
| `reject-empty-file-name` | `empty file name` | `cuestacean: empty file name` |
| `reject-unknown-filetype` | `unknown filetype date` | `cuestacean: unsupported input filetype: cue+date` |
| `reject-bare-extensionless` | `standard library import path "somefile" cannot be imported as a CUE package` | `cuestacean: input must be an explicit .cue/.json file or - for stdin` |
| `reject-relative-file-as-package` | `./somefile is a file and not a package directory` | `cuestacean: expected a directory and relative target: ${WORK}${/}somefile` |

The last native diagnostic is matched against the actual operand's physical
path before recording the symbolic path. The bare lookup is observational:
the native CLI refuses the operand before package lookup, not a missing-file
error or a native pass. A reviewed or native control failure blocks the
candidate; no role accepts an alternate diagnostic as known drift here.
None of the eleven explicit cases remains untested in this pilot.

### Candidate-only nested-module package assertions in `cmd_filetypes`

From `77e20c91ef24590d591020068ee6f392927464a6`, this extension adds exactly the
candidate's two assertions between `cd nested` and `cd ${WORK}`. Both archives
and directive preambles must match the receipts above. The pilot additionally
checks the unique, ordered post-copy assertion block and the cwd transitions.
The reviewed archive has no corresponding assertions or nested module. Its
result is `not-applicable`; the reviewed binary is not invoked for these rows.

Each live invocation uses the full candidate member set in a fresh physical
`work/` and stages `somefile` as a byte-identical copy of `somefile.cue`, as in
the upstream post-copy state. Both module files are unchanged (`v0.9.0`):

| Candidate member | Module | SHA-256 |
| --- | --- | --- |
| `cue.mod/module.cue` | `mod.test/test` | `377166e9a1fb7bb45563af7a023210eeae1d26f7315f85dc1258fc82354b8a51` |
| `nested/cue.mod/module.cue` | `mod.test/nested` | `a7ceda31d790bdbfe36209ba36359045f226a6c53880a2055c67d5a8b79a8213` |

Both binaries start directly in `work/nested`, using the existing bounded
filetypes launcher and empty parent `cue.mod/` marker. No `cd`, script, module
rewriting or substitution runs. The relative argv element is literally
`./../somepkg`; the absolute element is the physical `work` path plus
`/somepkg` (no trailing slash). The existing candidate `absolute-package` row
must first export this same package from `work/` with exit 0, exact
`export.golden` stdout and empty stderr. This establishes that the target loads
from its own module; the nested stage separately verifies its cwd and the
post-copy member set. If the control does not pass, both observations are
`not-run` and the pilot fails.

| Report case | Exact argv (symbolic absolute path) | Candidate | Native on the candidate snapshot |
| --- | --- | --- | --- |
| `nested-module-relative` | `export ./../somepkg` | Pass: outside module root | `observed`, `outside-module`: `cuestacean: target outside module: ${WORK}${/}somepkg` |
| `nested-module-absolute` | `export ${WORK}${/}somepkg` | Pass: outside module root | `observed`, `absolute-operand-unsupported`: `cuestacean: input must be an explicit .cue/.json file or - for stdin` |

All four live invocations exit 1 with empty stdout. Candidate stderr must be
exactly `cannot determine import path for "./../somepkg" (dir outside of root)`
plus LF for **both** operands: the absolute argv is reported relative to the
nested cwd. Native must match the exact listed stderr plus LF; only after an
exact path match does the report replace the physical target with its symbolic
name. The native relative result observes a module-boundary rejection; the
absolute result stops at operand admission and is not a module-boundary test
for native. Neither is a parity pass. Setup errors, timeouts, and any other
exit or stream result fail the pilot.

## Changed evaluator archive: `resolve/023_correct_error_messages`

This probe started from `daf74cd90bbe109ca9b632a9b4fc8a01b2a567f6`. The
[reviewed archive](https://github.com/cue-lang/cue/blob/6d609d768f1686f9a3a2a20197cacdbb70e5c79d/cue/testdata/resolve/023_correct_error_messages.txtar)
uses `#name` and `#evalPartial` directives in a two-line preamble and contains
`in.cue`, `out/compile`, `out/eval/stats` and `out/evalalpha`. The
[candidate archive](https://github.com/cue-lang/cue/blob/81b90d2963ed1d60b99306e45507fe6d73f37bb5/cue/testdata/resolve/023_correct_error_messages.txtar)
has a zero-byte preamble and contains `in.cue`, `out/errors.txt` and
`out/eval/stats`. The candidate `in.cue` retains the conflict on `a` and adds a
multiline field attribute `@test` asserting an evaluation error. The pilot
neither interprets the inline assertion nor uses the archive's output members
as goldens.

| Source role | Archive SHA-256 | Raw preamble SHA-256 | Original `in.cue` SHA-256 |
| --- | --- | --- | --- |
| Reviewed | `7ee5c69f9b9ae877b117f67193f2096f014998d87b6edded999b09d1a8c4cb51` | `f71dcda7b11dde3b5300bae5122c9e81f8be17e8bc06def40a805d6b8ea2d509` | `d57bf84109ab789218b6ad666140b5597c81740b2a775a99e7d3ec23fb414f47` |
| Candidate | `4885e8da97fbe90573c222a255a42bdc4b43dd61c86b58256524b6596687bfff` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | `9bf27c668aac68d035f8e72a306ae680faedc3f624bc4144ac118d589fd338c4` |

The typed adaptation is `vet -c in.cue` for each observation. Each fresh
invocation stages every member of the selected archive unchanged. The role
receipts guard the complete archive, the raw preamble, the exact member set
and the original `in.cue` bytes (including the candidate's full inline `@test`).
There is no annotation removal or substitution. Both reviewed-source controls
must pass before either candidate-source invocation. Each of the four
observations exited 1 with empty stdout:

| Report result | Source | Outcome | Exact diagnostic |
| --- | --- | --- | --- |
| `reviewed` (Go v0.16.1) | Reviewed | `pass` | Go diagnostic below |
| `native` (Cuestacean) | Reviewed | `pass` | `cuestacean: conflicting value types` |
| `candidate` (Go v0.18.0) | Candidate | `pass` (CLI contract only) | Go diagnostic below |
| `nativeOnCandidate` (Cuestacean) | Candidate | `unsupported` | `cuestacean: source byte 13: expected LF between file fields` |

```text
a: conflicting values "a" and 1 (mismatched types string and int):
    ./in.cue:1:4
    ./in.cue:1:10
```

The Go expectation pins the whole stderr, including locations, indentation and
final LF. Native stderr is exact too, including the final LF. Byte 13 is the
`@` of `@test`: the native file parser never reaches conflict evaluation on
that source. Only this exact refusal on the guarded candidate bytes is
classified as `unsupported`; a setup error or another parser message is not a
pass. The live Go CLI surfaces the conflict but does not run the inline-test
harness. Its CLI diagnostic has no `[eval]` marker; this probe does not verify
harness error codes, structured arguments, relative positions or partial
mode. `evaluatorComparison` is `not-compared`, and no new native conformance
credit follows. The required v11 adapter still rejects the candidate's empty
preamble at its legacy fixture guard; its reviewed row remains a pass.

## Unchanged archives: directory export and top-level-list vet

This cohort started from `c25dfd9d2e59ff1e46c0f0671cc9270492ea1e3c` and
uses the same realized inputs above. For each of these two Apache-2.0 archives,
the pilot checks byte equality across pins and the fixed whole-archive digest,
exact directive preamble and member set before running any probe. It records
archive, preamble and individual member SHA-256s by role (native uses the
reviewed snapshot).

| Archive under `cmd/cue/cmd/testdata/script` | Shared archive SHA-256 | Shared directive SHA-256 |
| --- | --- | --- |
| [`dotfile.txtar`](https://github.com/cue-lang/cue/blob/6d609d768f1686f9a3a2a20197cacdbb70e5c79d/cmd/cue/cmd/testdata/script/dotfile.txtar) | `ecde39ec359998933727dfc06b97b83c4c28edb4267ce27f24321a548ec115fd` | `0a34501d290e1522ad87a66014efccc1796f6df706fcbf4c0bf2c289573d4d8d` |
| [`issue425.txtar`](https://github.com/cue-lang/cue/blob/6d609d768f1686f9a3a2a20197cacdbb70e5c79d/cmd/cue/cmd/testdata/script/issue425.txtar) | `d0cc9596e217ca163be44969ffb2d957f594a56bb038fb9c8fbc1e4e7b9ac327` | `744fc42de00484f187fb460ce3e0236686c931a7091efca9bae70f0b1bbcd22e` |

**`dotfile`: observational only.** This follow-up starts from
`6a90c5e9599c4d97b55f3b983e719c88bf40741b`. The sole assertion is
`exec cue export ./.foo` followed by `cmp stdout stdout.golden`. The
[reviewed harness setup](https://github.com/cue-lang/cue/blob/6d609d768f1686f9a3a2a20197cacdbb70e5c79d/cmd/cue/cmd/script_test.go#L350-L365)
creates `cue.mod` at `filepath.Dir(e.WorkDir)`. The
[candidate script entry point](https://github.com/cue-lang/cue/blob/81b90d2963ed1d60b99306e45507fe6d73f37bb5/cmd/cue/cmd/script_test.go#L304-L313)
delegates to [`cuetestscript.Setup` and `setupModuleRoot`](https://github.com/cue-lang/cue/blob/81b90d2963ed1d60b99306e45507fe6d73f37bb5/internal/cuetestscript/cuetestscript.go#L124-L159),
which create the same empty directory above `WORK`.

Each role gets a fresh physical `WORK` containing only the original members,
with its own empty `../cue.mod/` marker. The bounded package-export launcher
starts the fixed binary directly in `WORK` with `['export', './.foo']`. It
checks the cwd, empty marker, and exact member bytes before launch. No
`module.cue` is supplied, no package or file is added or rewritten, and no
script or harness is executed. Harness cache, Go tooling, language-version and
proxy setup are not replayed; the launcher's private environment disables the
registry. The source and golden receipts are:

| Member | Bytes | SHA-256 |
| --- | ---: | --- |
| `.foo/x.cue` | 19 | `90dbb2037fd887e38ce1fe8deca551e68e23bf65312f07f328c463a03d76e317` |
| `stdout.golden` | 15 | `5e382948898d50a1604949c2d16be30c176ef23db6c312c36c5d02418cff3a31` |

Both Go binaries exited 0 with empty stderr and stdout exactly equal to the
independent archived golden (`b'{\n    "x": 1\n}\n'`), not merely equivalent
JSON or the same output as each other. Native exited 1 with empty stdout and
exactly this stderr, including its final LF:

```text
cuestacean: no enclosing cue.mod/module.cue
```

The fixed native loader searches for `cue.mod/module.cue` before reading the
package; the harness's empty directory does not satisfy that admission step.
Only the exact native exit and streams record `unsupported`, not a native
pass or a missing-package result. All three roles are checked independently.
If either Go role fails the exact golden contract, or the native result differs
from the pinned refusal, the row stays `not-covered` and the pilot exits nonzero.

**`issue425`: observational only.** The sole command uses explicit,
import-free files, not package lookup or module declarations. No earlier script
commands supply state. Each invocation stages only `list.cue`, `list.json`
(both `[]` followed by two LF bytes) and the zero-byte `expect-stdout`, all unchanged
from its source snapshot. The typed argv is `['vet', 'list.cue', 'list.json']`,
without added flags. The pilot does not need the harness's empty parent marker
for these explicit files and refuses to run under an ambient `cue.mod`.
Both Go CLIs independently match exit 0, stdout exactly equal to the empty
golden, and empty stderr. Native exits 1 with empty stdout and this exact
stderr, including its final LF:

```text
cuestacean: invalid vet schema: source byte 0: ordinary file fields required
```

That is `unsupported` on the guarded original list schema, not parser parity
or a vet conflict: native refuses the root form before vetting the data. A
missing file, another parser diagnostic, a data-side refusal, or unexpected
native success does not match. A failed Go reviewed or native control leaves
the Go candidate `not-run` and fails the pilot.

Focused negatives reject archive drift (even when both copies change together),
wrong `dotfile` cwd, missing or populated marker, unexpected operands, and changed
archive or staged bytes. They reject launch errors, abnormal exits, timeouts,
missing-package diagnostics, Go output differing from the golden even in
formatting, and altered native diagnostics. For `issue425` the independent
empty golden, no-module setup and candidate gating remain unchanged. The
required v11 adapter still returns only `archive: unsupported` for each archive
without launching either CLI for those rows.

## Reproduce without building

From the repository root with the exact cited assets already in the local
store:

```sh
python=/nix/store/kp6p38x6zb21n7gdlnp9nsm2aagq7sg2-python3-3.13.17/bin/python3
dir=infra/tooling/conformance
"$python" -I -B "$dir/test_runner.py" "$PWD/$dir/run.py"
"$python" -I -B "$dir/test_candidate_pilot.py"
"$python" -I -B "$dir/candidate_pilot.py"
```

The [pilot](../infra/tooling/conformance/candidate_pilot.py) accepts no fixture
or tool overrides and does not fetch or build missing assets. It uses the
runner's isolated temporary working directories, cleared environment, disabled
registry, no stdin, five-second timeout and 1 MiB per output file. This is a
host probe, not an OS sandbox. Preflight failures (missing or wrong inputs,
archive, source or context drift, or a failed adapter guard) exit nonzero with
no JSON, before any fixture invocation. Each live case reports launch/staging
errors and abnormal exits as `error`, timeouts as `timeout`, and unexpected
process results as `mismatch`. Except for `dotfile`, the three-role rows require
both controls to match before the candidate runs, including the exact `unsupported` native
outcome for `x5.jsonl`, `issue425`, the three absolute package operands and
the bare `somefile` lookup.
Exit zero requires those controls, candidate Go results that match or show
the exact named drift, and the expected `unsupported` result for
`nativeOnCandidate` on resolve/023. The candidate-only nested rows instead
require the successful root export control, the exact candidate diagnostic and
the classified native observation; there is no reviewed invocation. `dotfile`
requires the two independent Go successes and exact native refusal described
above. Neither `unsupported` nor drift is a pass, and the report does not feed
a baseline.

JSON format v11 appends only the eleven
[previously unmapped filetypes rows](#remaining-explicit-cmd_filetypes-ledger-cases)
(38 total pilot rows). Two host reports, run from different cwd and temporary
parents (one via a symlink), were byte-identical, SHA-256
`d4fd78df7587d0d3ec6ebba5a154f1b2cafebe8e82fa460c00a037da04db1c6d`. The appended
IDs equal the eleven unmapped `cmd_filetypes` IDs in #522, and their native
outcomes match the v11 baseline (ten passes and one unsupported). Dropping the
last eleven rows and restoring `formatVersion: 10`, with the same sorted-key
JSON serialization, reproduces **all 27 v10 rows and the input receipts**
byte-for-byte. The unchanged ledger renderer on that projection reproduced
its fixed ledger SHA-256
`70b83a928cf712b0d7810154c4489e4b45b83e3ade18172ff27a9d89dcc19bf9`.

[`FiletypePilotTests`](../infra/tooling/conformance/test_candidate_pilot.py)
checks exact per-role argv and byte staging, the physical cwd and parent
marker, and the independent outcomes. Negative tests reject changed or
reordered directives, duplicate commands, incorrect copy state, a wrong
archive role or unlisted operand, altered golden/stdout bytes, wrong value,
role or path diagnostics, unexpected native success, setup failures and
timeouts. Failed controls leave the candidate `not-run`; contract violations
make the pilot exit nonzero. The pilot tests (48), required runner tests (14)
and [fixed ledger tests](upstream-v0.18-reconciliation.md#read-only-reproduction)
(6) passed. The unchanged required runner matched the full v11 baseline in
a no-build host run (29 passes, 7 unsupported, 1,998 harness-incompatible;
results JSONL SHA-256
`fd3e2a28b4f38f2e190496c467a740439889b51c5e6b62304ee0d1ca9633c2f4`).

JSON format v10 changes only the `dotfile` row, adding the cwd, parent marker,
golden hash and matched live receipts. Two live reports under different
physical temporary parents were byte-identical (SHA-256
`1525d6f2e74cc1d3bbcfc37a5212322390a7d0f247d13af33afca2da63fd8da0`). Restoring
that row and the version field to v9 reproduces the complete v9 report
byte-for-byte, including all 26 other rows and the input and adapter receipts.
The unchanged required v11 runner again matched the full reviewed baseline in
a no-build host run (results JSONL SHA-256
`fd3e2a28b4f38f2e190496c467a740439889b51c5e6b62304ee0d1ca9633c2f4`).

JSON format v9 appends only the two nested-module rows. They record literal or
symbolic argv, archive-relative cwd, the root control row, per-source archive
and directive hashes, and candidate post-copy member hashes. The live report
was byte-identical under two different temporary parents (SHA-256
`6da3b37a0c6a16c02861ef885f42a31d7fca1525661530fe4f6d9f53923abfd6`). Removing the
last two rows and restoring `formatVersion: 8` reproduces the byte-identical
v8 report (all 25 prior rows plus the input and adapter receipts). Focused
negatives cover role substitution, missing or misplaced assertions and cwd
transitions, module and copy drift, missing staged members, an unexpected cwd,
wrong role/location diagnostics, setup failures, timeouts and a failed root
control. The unchanged required v11 runner matched the full committed reviewed
baseline in a host run (results JSONL SHA-256
`fd3e2a28b4f38f2e190496c467a740439889b51c5e6b62304ee0d1ca9633c2f4`).

JSON format v8 appends only the three absolute `cmd_filetypes` rows. They
record the symbolic argv, per-role staged member hashes (including the original
modules and post-copy operand), the copy decision, and matched exit/stream
receipts. The live report was byte-identical under two different temporary
parents (SHA-256
`96950ebe7d540e25ee778b50bc7c16ba9e058ac5fa5cbf9cc81cef55c7be6789`). Removing
those three rows and restoring `formatVersion: 7` reproduces the entire live
v7 report, including all 22 prior rows and both input and adapter receipts.
Focused negatives reject missing, duplicate, changed or misplaced absolute
assertions, an unlisted operand, and a missing staged directory or copy before
launch. A wrong absolute path or dropped slash, wrong role/format, extra
output, unexpected native success, launch failure, abnormal exit or timeout
cannot satisfy a live contract. A failed reviewed/native control leaves the
candidate `not-run`. Required runner self-tests passed; a focused host run
with the reviewed archive and fixed binaries matched all 18 v11 baseline rows
(row-list SHA-256 `71aa1a7f7624398115ad37212d32b2d49b0ef29e9108a408c37a08304f2ddbd7`,
sorted-key JSON plus LF).

JSON format v7 appends only the `dotfile` and `issue425` rows. Two live v7
reports were byte-identical (SHA-256
`e2d1920ee04bce26e868c453bce457255562fb1844c094dda85ba6cca0928b07`). Removing those
two rows and restoring `formatVersion: 6` reproduces the entire prior v6 report,
including all 20 rows, adapter version and input receipts (SHA-256
`ca896dc2a4c8e4ff3c63ad627f64130c5ea613886826b71e9d83701a91efedc1`).

JSON format v6 appends only the resolve row. Its digest maps are keyed by
archive source role, and each result names its `sourceRole` and records exact
live stderr, exit and stdout status
when it matches its contract. Two v6 reports were byte-identical (SHA-256
`ca896dc2a4c8e4ff3c63ad627f64130c5ea613886826b71e9d83701a91efedc1`). Removing
that row and restoring `formatVersion: 5` reproduces the entire previous v5
report, including all 19 case rows and input receipts. JSON format v5 appended
the four filetypes rows with `directiveSha256` by role, the shared `operandSha256`,
the original `goldenSha256` for exports, and `fixtureCopy` (null before the copy,
`{"from":"somefile.cue","to":"somefile"}` after it). Two fresh v5 reports were
byte-identical (SHA-256
`0cf79d0ef66447be066dfe3cba11778e084f6d9fb0b3cf126bc4630d02b6387a`). The first
15 rows, input receipts and adapter version match the live v4 report (SHA-256
`b40b713e26fb8beb8237feed70bd85e0f071e2c121109258920a4e425992858f`). The first
12 rows of v4, its input receipts and adapter version match the v3 report
(SHA-256 `83c2440855ff4d4885ea6dcf56ebab5b5b6e7f7c6cc68e131637835086af0d9f`).

The earlier four-archive pilot checked both evaluator preambles, source drift
(even if both copies change together), missing or changed context, and
nonsilent vet. Its focused v11 run on the four reviewed archives matched the
committed baseline, including the unadapted remainder of `vet_trailing`.
The required runner rejected the two candidate evaluator archives at the
preamble guard before invoking either CLI.

For the JSON syntax extension, focused tests also checked role/directive
substitution, whitespace drift, missing or changed members (including equal
modifications in both trees), and whole-archive drift. Substituting the live
candidate source or executable for the reviewed input also failed before any
fixture launch. Process controls rejected alternate columns, a wrong filename
or category, truncated or extra stderr, nonempty stdout, and the old wrapper
in the candidate role. Launch
failures, abnormal exits and timeouts remained distinct. A focused live v11 run
on the reviewed JSON syntax archive matched the committed baseline (four passes
and one unsupported). The candidate copy still fails all five required v11
fixture guards before any CLI invocation.

For the encoding extension, negative controls reject role substitution,
directive whitespace drift, a missing golden, unexpected or changed context,
changed archive delimiters and a golden changed identically in both pins, before
launching a fixture or emitting JSON. Output controls reject wrong JSON, Go
formatting changes, wrong tokens or locations, extra or truncated diagnostics,
unsupported input/filetype refusals and nonempty rejection stdout. Launch/setup
errors, abnormal exits and timeouts remain distinct; failed controls leave the
candidate `not-run`. A focused live v11 run on the reviewed archive matched the
baseline: three passes and the `harness-incompatible` remainder. On the candidate
archive, v11 still admits the unchanged positive assertion, but rejects both
changed negative directives before invoking a CLI for those rows.

For the filetypes extension, focused tests check the full per-role snapshots
and reject directive substitutions, altered context or delimiters, changed
shared bytes, a preexisting copy target, a missing or misplaced copy, and a
duplicated assertion before launch or JSON output. Wrong diagnostics (including
missing files, wrong filenames or offsets, and nonempty stdout) do not satisfy
the wrapper-drift contract. Staging failures and missing-operand diagnostics
leave the candidate `not-run` when encountered in a control. In a separate live
negative check, deliberately omitting the copy made both extensionless rows
fail the matching contract for each binary. The unchanged v11 runner on the
reviewed archive matches all 18 baseline rows (14 passes, four unsupported).
A guard-only check of the candidate archive shows that v11 admits the two
unchanged `cue:` assertions but rejects both changed `json:` directives before
execution.

For resolve/023, focused controls swap roles, change the preamble or archive
context, and remove `@test` or modify source bytes. These fail before launching
any CLI or emitting JSON. Missing-file and parser diagnostics cannot pass the
conflict contract, the `[eval]` harness rendering cannot stand in for CLI
stderr, and an unexpected native conflict on candidate source does not satisfy
the pinned refusal. A failed reviewed control leaves both candidate-source
runs `not-run`. The unchanged required v11 runner was also run directly on the
reviewed pin with the committed baseline and existing binaries: resolve/023
passed and the full baseline matched. The host results JSONL SHA-256 was
`fd3e2a28b4f38f2e190496c467a740439889b51c5e6b62304ee0d1ca9633c2f4`; this was not
a fresh Nix sandbox run.

No other changed archives, language-version changes, broader corpus parity,
construction or research gates were tested. No builds or fetches were needed;
neither the full required Nix checks nor Shaka preflight were rerun. The remaining
[upgrade gates](upstream-v0.18-review.md#staged-upgrade-gates-not-run) still apply.
