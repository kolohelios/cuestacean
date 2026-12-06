# #401: Pratt whole-owner omission phases

The [exporter suite](upstream-v0.18-exporter-other-failures.md#pratt-real-raw-source-refusals-including-one-wrong-phase)
stops on the second whole-owner omission in
[`all_47_required_slots_are_incomplete_without_raw_provider_filling`](../bootstrap/spec-export/tests/pratt_policy.rs):
without Add, the original candidate export refuses at closedness, not
incompleteness. The opt-in `cue-v018-candidate-pratt-owner-phase-replay`
confirms that phase boundary and reaches the Tables omission the suite never
reaches on the candidate. No existing assertion is changed.

## Raw vs closed meet

The raw route uses the Rust helper's exact files and forward order:
`schema.cue`, `bridge.cue`, `selector.cue`, `body.cue`, `add.cue`, `tables.cue`.
Omit exactly one owner operand, without editing or replacing it. The replay
also reverses the actual argv and checks the three omissions with focused
`eval -e FIELD` and `export -e FIELD`. These are follow-up controls, not steps
that the failed Cargo test ran. The staged counterfactual uses the
[existing closed projection](upstream-v0.18-pratt-raw-proof.md): only the
present raw owners are joined to the 40-case/seven-alias meet, and no selected
JSON is supplied. Its reversal swaps the schema and staged file; it is not a
reversal of three independent provider operands.

| Omitted owner | Reviewed raw whole export | Candidate raw whole export | Both staged whole exports | Focused field |
| --- | --- | --- | --- | --- |
| None | Complete | `aliases: field not allowed:` | Complete | — |
| Body | `cases.action: incomplete value` | Same phase and field | Same phase and field | `cases.action` |
| Add | `cases.add: incomplete value` | `aliases: field not allowed:` | Incomplete at `cases.add` | `cases.add` |
| Tables | `aliases.parseGroup: incomplete value` | `aliases: field not allowed:` | Incomplete at `aliases.parseGroup` | `aliases.parseIndex` |

All refusals are exit 1 with empty stdout. These classifications and tested
headings hold in both orders. For each reviewed raw omission and every
staged omission, the focused field can be evaluated but not exported. In
particular, when Tables is absent, the whole export names `parseGroup` first;
the separate `parseIndex` export refuses on that alias and `eval` yields
`!=""`, not a concrete string. Candidate raw without Body preserves the
focused split. Candidate raw without Add refuses even focused `eval` with
`cases.selectorAction: 9 errors in empty disjunction:`. Without Tables,
focused candidate `eval` and `export` still refuse at `aliases: field not
allowed:`. Neither is evidence of a missing-value refusal before staging.

Restoring every owner gives complete `jq -S` output on reviewed raw and both
staged routes, matching the [existing independent canonical DATA digest](upstream-v0.18-pratt-raw-proof.md).
Candidate raw still refuses on the restored control. The 47 materialized JSON
slot deletions, renamed-body positives, contextual preferences and typed
compiler controls are outside this replay. A bounded staged omission proof
cannot qualify a raw negative or the full exporter suite.

## Reproduction

From the repository root with the locked tools:

```sh
nix build --offline --no-link --no-substitute --option sandbox true \
  --option sandbox-fallback false ./infra/tooling#cue-v018-candidate-pratt-owner-phase-replay
```

The [driver](../infra/tooling/replay-pratt-owner-phases.py) locks the test and
source bytes and reuses the fixed projection without modifying the staging
API. The report records 40 calls per pin: ordered argv, status, asserted
phase and field, and input/output hashes. On x86-64 Linux, the isolated host
and strict sandbox build/rebuild reports match byte for byte; `phases.json`
has SHA-256 `6501a90da0377757ed9b989e8eae5785055f2c239f0cbedb60ad1b21dd5c8d37`
and NAR hash `sha256-jEDQXfB9UROHh8U0LHERuNC43wcrw+yZY+KbnYh2kpA=` for
its containing output. The package does not run Cargo, native compilers, or research providers. It
is not a required check, constructor input, baseline update, or pin change.
