# #401: Exporter test-suite stop at container readiness

Base `78d2f77d8f0d3c422540022a2cebd011715f08b5`, Linux x86-64. A strict
local offline sandbox build of the full `checks.x86_64-linux.native-spec-tests`
recipe with the [fixed candidate](upstream-v0.18-candidate-cli.md) exits 1.
The scratch derivation `fwgg1amli3y354c357jc7b7d9k8hkl6r` changes only the
Go input in `nativeCheckInputs` and the package name. The unchanged reviewed
check is `374w79mwkcnp36v7wpnaxaj5cr0r4mc5`. It remains the required check.

The candidate passes formatting, Clippy, and the preceding debug unit, AST
policy, binding, and builder tests. Debug execution stops in
[`container_readiness.rs`](../bootstrap/spec-export/tests/container_readiness.rs).
Four tests fail at their **Go** export assertions before the native assertions
for those cases. Later debug targets and the release suite were not reached.
No candidate full-suite output is published.

## First divergent input in each failing test

| Test | Definition text | Expression | Reviewed Go | Candidate Go |
| --- | --- | --- | --- | --- |
| `list_bounds_not_projected_json_determine_readiness` | Empty | `([1,...int])\|([1,...string])` | `{"value":[1]}` | Exit 1: `value: incomplete value [1] \| [1]:` |
| `productive_recursive_definitions_keep_inherited_closures` | `#R:{children:[...#R]}` and `#S:{children:[...#S]}` | `(#R)\|(#S)` | `{"value":{"children":[]}}` | Exit 1: `value: incomplete value {children:[]} \| {children:[]}:` |
| `structural_closedness_is_not_definition_identity` | `#D:{a:1}`, `#E:{a:1}`, and `#Empty:{}` | `(#D)\|({a:1})` | Exit 1: incomplete | `{"value":{"a":1}}` |
| `witnesses_preserve_positions_not_just_number_of_open_containers` | `#D:{a:1}` | `({a:#D,b:{a:1}})\|({b:#D,a:{a:1}})` | Exit 1: incomplete | `{"value":{"a":{"a":1},"b":{"a":1}}}` |

The backslashes in the table escape Markdown pipes, not CUE syntax. The
paired Go-only follow-up uses the same two scopes as the test: write
`package p\n{definitions}\n` and `package p\n{value:{expression}}\n` into
`schema.cue` and `program.cue`. Use the original declaration order with one
definition per line. From that directory run the fixed oracle with argv
`export schema.cue program.cue`, with a private HOME and no ambient PATH.
Re-run with each disjunct order, each file argv order, and both the original
and `unrelated-z.cue`/`unrelated-a.cue` names. Keep the files separate. All
eight variations per pin and row preserve the status and the accepted tree
or the incomplete diagnostic category; error bytes need not match.

The follow-up covers 13 rows (208 calls). Useful controls include unchanged
incompleteness for `[1,...int]` versus `[1]`, unchanged success for identical
open lists, and unchanged incompleteness for separately positioned open-list
witnesses. The candidate also makes different empty open-list tails
incomplete (`[...int]` versus `[...string]`) and accepts the positioned
closed-record witness nested under lists. These are observed contract
differences, not a diagnosis of upstream internals or a change to native
readiness, defaults, or admission.

## Hold

Keep both kinds of divergence visible: a candidate refusal of a reviewed
complete value, and candidate success where the reviewed check expects
incompleteness. Skipping the target, broadening the assertion, changing the
fixtures, or treating the sandbox failure as a success would conceal that
boundary. The separate AST atom, builder-family, and demand verifier receipts
exercise other paths and cannot qualify this suite. A candidate suite needs
explicit disposition of the paired assertions and a full replay of both
profiles; no production test, source, or conformance pin is changed here.
