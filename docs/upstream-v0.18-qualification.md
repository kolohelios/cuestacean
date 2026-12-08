# #401: v0.18.0 qualification status

[Issue #401](https://github.com/kolohelios/cuestacean/issues/401) is open.
Cuestacean still requires the v0.16.1 oracle and baseline. The opt-in v0.18.0
paths demonstrate construction and selected verification, not a pin change,
full CUE parity, or Go-free construction. The original nine-package receipt
comparison below is tied to `0e3a25df660f4aaeaf6e812918acbef183a8f747` on `main`;
later evidence is linked separately.

| Gate | Evidence | What remains |
| --- | --- | --- |
| Source, build and executable identity | [Fixed source and vendor, verified CLI](upstream-v0.18-candidate-cli.md) at upstream commit `81b90d2963ed1d60b99306e45507fe6d73f37bb5`. | Keep the same identities in any future required build, oracle, inventory and report. |
| Mixed construction | [Instruction-meet route](upstream-v0.18-candidate-build.md#opt-in-instruction-meet-follow-up): strict sandbox build and rebuild, final invalid-fixture loop, all 266 files byte-identical. The route retains live Pratt, decimal, string and instruction owners. | The direct and earlier partial routes still fail as documented. This is proof for the opt-in route, not authorization to replace existing inputs. |
| Executor, goldens and runtime | [Candidate executor](upstream-v0.18-candidate-executor.md): shared six-binary seed, independent Rust drift replay and byte-identical installed output. The separate [live-check oracle package](upstream-v0.18-executor-check-oracle.md) replays the normal Cargo check with v0.18.0. | The normal required executor remains on the reviewed pin. Keep the live test tool, construction graph and installed output separate; the opt-in package does not qualify research or the exporter suite. |
| CLI, source and values | [Paired CLI](upstream-v0.18-candidate-cli-parity.md) and [source/value gates](upstream-v0.18-candidate-source-values.md) built and rebuilt in strict Linux sandbox. Six Go arithmetic diagnostics, the Go-only `[1][0,]` syntax admission, and the distinct module language ceilings are explicit. | Do not raise the native ceiling, accept syntax implicitly, or reinterpret a refused case as parity. |
| Delimiter scanner and Pratt file/vet overlays | [Delimiter round trip](upstream-v0.18-delimiter-scanner.md) and [file/vet profile verifier](upstream-v0.18-candidate-pratt-profile.md) passed with v0.18.0. | Neither gate changes construction or qualifies another raw schema route. |
| Native policy verifiers | [Paired policy checks](upstream-v0.18-policy-verifiers.md) cover AST, meta, scanner and unifier, plus an opt-in closed Pratt meet for both table and lowering-policy recipes. | The untouched Pratt route still rejects on the candidate. The [opt-in Unary gate](upstream-v0.18-instruction-verifier-survey.md#opt-in-unary-verifier) stages a closed bridge for full policy evaluation. The [Binary verifiers](upstream-v0.18-instruction-binary-verifier-survey.md#opt-in-closed-bridge-verifiers) also pass with that bridge. The [opt-in Core verifier](upstream-v0.18-instruction-verifier-survey.md#opt-in-core-verifier) passes too. The [Module Text and Controls gates](upstream-v0.18-instruction-module-verifier-survey.md#opt-in-text-and-controls-gates) pass with the checked bridge. [Full Module](upstream-v0.18-instruction-module-verifier-survey.md#full-module-exact-argv-follow-up) passes its opt-in sandbox gate with the staged path in its independent argv expectation. [Operand Cases](upstream-v0.18-instruction-operand-verifier-survey.md) and [Right Field](upstream-v0.18-instruction-right-conflict.md) pass in opt-in sandbox gates. [Right Operand](upstream-v0.18-instruction-right-operand-legacy.md) qualifies its historical comparison only for three fixed selectors in both orders; the old extra-case admission is deliberately not equivalent. |
| Complete instruction policy and minima | The [complete policy verifier](upstream-v0.18-instruction-policy-verifier-survey.md#opt-in-verifier) stages the checked bridge only for full exports. [Primary minima, primary control minima, and slice lower](upstream-v0.18-minima-verifier-survey.md) and [Pratt minima](upstream-v0.18-pratt-minima.md) stage only the exact candidate language-version assertion. | Their original oracle swaps still fail before staging. These opt-in verifiers leave the required recipes, native producer closures, and separate runtime checks unchanged. |
| Native compiler verifiers | The [scanner, unifier and Pratt replays](upstream-v0.18-compiler-verifiers.md) match all 195 output files, including generated Rust and closure receipts. Scanner source-feature tests also run on candidate PROGRAMs. | These verify candidate inputs, not new native constructors or general raw-export parity. |
| Builder and demand verifiers | [Atom, builder family, and demand verifiers](upstream-v0.18-builder-verifier-survey.md#opt-in-sandbox-verifiers) have opt-in candidate sandbox gates. | These do not qualify the full exporter Rust suite. |
| Full exporter suite | The [all-target sandbox survey](upstream-v0.18-exporter-suite-survey.md) records 41 candidate failures at the same assertions in debug and release. The [readiness CLI matrix](upstream-v0.18-container-readiness-matrix.md) finds ten changed cases across 53 source recipes. The [semantic-drift sandbox replay](upstream-v0.18-exporter-semantic-drift.md) reproduces those and the lexical-admission split. | Mostly raw Go policy refusals, with separate wrong-phase, readiness, and lexical-admission changes. The [Core opcode replay](upstream-v0.18-core-opcode-phases.md) separates full composition from an isolated nested leaf witness. The [cursor replay](upstream-v0.18-cursor-phases.md) recovers inspectable whole `eval` while preserving isolated export refusals. The [Pratt owner replay](upstream-v0.18-pratt-owner-phases.md) distinguishes raw closedness from incomplete missing owners after staging. The separate reviewed release control passed with the same outcomes as reviewed debug, despite the earlier combined-run timeout. Keep the required test and native semantics unchanged pending explicit dispositions. |
| Public observer | [Both paired Go and Rust consumer suites](upstream-v0.18-candidate-observer.md) passed, with v1/v2 expectations unchanged. The [separate host CLI replay](upstream-v0.18-public-observer-cli.md) preserves all 48 exports and 25 eval controls. | These are distinct API and CLI observations, not full research-suite or trace qualification. |
| Candidate corpus | [Paired sandbox pilot](upstream-v0.18-sandbox-pilot.md) reproduced four fixed reports; [coverage](upstream-v0.18-candidate-coverage.md) accounts for 3,446 inventory paths, ten with selected CLI evidence. | [Dispositions](upstream-v0.18-candidate-dispositions.md) bind every explicit required case to the relevant receipts; held cases still need decisions. This is not a candidate baseline. |
| Instrumented trace | [Ten-hook replay and private ADT witness](upstream-v0.18-candidate-trace.md) establish the replacement gap; v4 stays fail-closed. Two [design reviews](upstream-v0.18-trace-replacement-design.md) identify checked receipt, teardown, budget and legacy controls for a possible private probe. | A scoped decision is required before implementing the private probe. Admitted-source replacement reachability and any wire, reader, provider or pin routing remain separate decisions. |

At the indexed revision, offline no-IFD evaluation of the nine candidate
packages above matched the derivations in their linked receipts on
`x86_64-linux`. All nine outputs were already valid locally. A recursive byte
comparison of both mixed bundles agreed (shared NAR SHA-256
`sha256-cxWmj/eAQieiTvGkfVpL2CFYrnzvYlcqgUiCKAzjnRE=`). The installed CLI
binaries and recursive runtime dependencies (excluding each root) also
matched. The committed required baseline SHA-256 remained
`c95edf72a6be735589fd54066ad092dbd3d4dde7999a5fb0a7dbbf84f3e2f900`.
These receipt checks did not execute the candidate builders again;
build and rebuild evidence is in the individual notes.

The [exporter evidence ledger](upstream-v0.18-exporter-ledger.md) tracks all
41 census failures by exact target and test, including what each follow-up
proves and what remains open. The [promotion review](upstream-v0.18-promotion-review.md)
distinguishes keeping the pin from separately approved transitional
isolation. Before promotion, settle
the exact candidate adapter and baseline dispositions (including
`resolve/023`), and qualify or explicitly isolate the trace consumer
with named provenance and a follow-up. Then validate the final paired source,
oracle, and runner in sandbox on the proposed tree, run full preflight,
recheck closure exclusions, and require green `main` validation and reporting.
Do not treat the matched bundle, an optional report, or two design reviews as
satisfying those remaining gates.
