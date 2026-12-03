# Cuestacean documentation

## Current contracts

- [Bootstrap checkpoint](bootstrap-status.md): current capabilities, boundaries, and continuation guide.
- [Native scanner PROGRAM proposal](native-scanner-program-plan.md): scope and proof requirements for replacing five Go construction edges.
- [Architecture](architecture.md) and [DSL/native ownership](dsl-boundaries.md): implementation and runtime paths.
- [CLI compatibility](cli-compatibility.md), [ordinary files](ordinary-file-fields.md), and [local packages and providers](vacation-package-loading.md): separate public input profiles.
- [Instruction compiler construction](native-instruction-codegen.md) and [instruction lowering policy](native-instruction-lowering-policy.md): current constructor and DATA contracts. See the checkpoint for the other constructors.

## Development and verification

- [Tooling](../infra/tooling/README.md), [regeneration](../bootstrap/generated/README.md), and [contribution workflow](../AGENTS.md).
- [Upstream conformance](upstream-conformance.md): pinned cases, outcome accounting, and report publication.
- [Relative-link check](#relative-link-check).

## Research and historical evidence

- [Bootstrap research inventory](../bootstrap/spikes/README.md): experiment status, live callers, oracle dependencies, and focused tests.

- [Default admission](native-default-admission-design.md) and [contextual preference](contextual-preference-spike.md): unresolved default semantics, not a supported profile.
- [Solver experiment](solver-spike.md) and [recursive scheduling](recursive-default-scheduling.md): test-only evidence, not runtime fallbacks.
- [Instruction compiler split](instruction-compiler-boundary.md), [operand-case split](instruction-operand-cases-boundary.md), and [binary-runtime split](instruction-binary-runtime-boundary.md): historical source cuts that precede current native instruction compiler construction.
- [Native string concatenation](native-string-concatenation.md): historical prerequisite and scoped constraints.
- [Milestone index](bootstrap-status.md#recent-merged-milestones), [closure inventory](bootstrap-closure.md), and [performance baseline](performance-baseline.md): evidence for specific revisions or build roots.

## Relative-link check

From the repository root, run:

```sh
nix build --no-link ./infra/tooling#checks.x86_64-linux.markdown-links
```

The check validates relative inline link and image destinations in tracked
Markdown outside fenced code blocks. It checks files and directories, not URL
availability, fragment anchors, raw HTML, or reference-style links.
