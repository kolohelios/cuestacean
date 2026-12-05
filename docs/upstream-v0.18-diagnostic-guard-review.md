# #401 review: rejection guards for a future candidate adapter

This is a review of the [fixed v11 pilot](upstream-v0.18-conformance-pilot.md)
and [reconciliation](upstream-v0.18-reconciliation.md) at Cuestacean
`c6d1709ea61f7314f200cc397f91c984f4a1963e`. The production runner still
requires the v0.16.1 archive and executable. This note proposes how to carry
the existing rejection evidence forward; it does not approve a new baseline.

## Keep three contracts separate

An upstream script assertion, a pinned Go process contract, and the native
process contract are separate. Read the original txtar directives as data;
run only the already-adapted argv with the original members and working state.
Pin the exact source and executable together. A changed source directive can
require a new setup guard even when its associated value and location are
unchanged. Conversely, an unchanged script regex can pass both releases
without proving exact diagnostic parity.

The v11 reconciliation records 12 diagnostic differences. Eleven are the
removed JSON filename wrapper, not a changed token or location on these Go
1.26.10 binaries. The twelfth is the absolute extensionless file rejected as
a package operand. The two absolute directory successes are separate
behavior differences, not part of the diagnostic group.

| Fixture group | Candidate assembly and Go contract | Native result to preserve |
| --- | --- | --- |
| `json_syntax_error` (`x1`–`x5`) | Guard each exact new directive, including end anchors and the alternative Go-toolchain offsets. Require the pinned candidate's unwrapped JSON diagnostic, original filename, error, and location: `4:3`, `1:6`, `1:1`, `1:1`, `8:12` respectively. Do not allow the alternate columns in the pinned process contract or use the script's `x1*.json` regex as a filename check. | Four native decoder rejections retain their own categories and positions (including EOF at column 0). `x5.jsonl` is unsupported at input admission, not a malformed-JSONL decoder pass. |
| `encoding_jsonl` (two adapted rejections) | Guard the new `invalid JSON:` directive and require trailing `{` at `2:1`; keep `export input-many.json` and `export json: input-none.none` distinct. Retain the separate ordinary JSON success and independent golden. | Both rejections are the native trailing-character contract. The unadapted `import` and JSONL blocks remain harness-only. |
| `cmd_filetypes` (two explicit JSON rejections) | The script's new `invalid JSON` check is weaker than the pinned candidate contract. Keep token `a` at `1:1` and original relative filenames; stage the extensionless copy only for the post-copy row. | Preserve exact decoder refusal; not a filetype, suffix, or missing-file error. |
| `vet_trailing` (two adapted vet rows) | The txtar bytes and script regex are unchanged. Candidate Go omits the wrapper, but the exact `h`/`{` tokens and `4:1` positions remain. Keep the original schema and both data inputs. | Preserve the JSON trailing-character classification, not schema conflict. The JSONL and other-verb remainder stays harness-only. |
| `cmd_filetypes` (absolute extensionless) | Candidate changes from the Linux absolute-package-path rejection to `./somefile is a file and not a package directory`. Same copied file and absolute operand, a different refusal. Do not merge this row with the relative file-as-package row. | Unsupported at operand admission; not equivalent to Go's package classification. No Windows behavior was tested. |

## Conditions for an adapter change

Keep exact role-specific patterns instead of an old-or-new alternation in one
contract. Verify fixture identity independently of process output. For
rejections require exit 1 and empty stdout; retain complete distinguishing
stderr, normalizing only the exact staged absolute path when needed. The
live oracle must pass its own contract before classifying native output.
Wrong tool, setup failure, timeout, unexpected diagnostic, semantic mismatch,
and native unsupported are distinct. Keep expected semantics independent of
the native output, and protect the former reviewed role with the existing
pinned check until a separately reviewed cutover.

Do not use this audit to decide platform-specific absolute package behavior,
change the inline `resolve/023` assertion, broaden JSONL admission, or
translate unadapted script blocks. A paired candidate sandbox run and an
explicit baseline decision still have to account for those boundaries.

## Evidence

Regenerated the exact host pilot report (`d4fd78df7587d0d3ec6ebba5a154f1b2cafebe8e82fa460c00a037da04db1c6d`)
and its reconciliation (`48df1c47c53a28346bf7e3a1364cfe54dfddb04d91570e9bfd7694de23b1967f`).
Compared both pinned archives directly against the live guards, and ran the
focused pilot, runner and ledger tests. This is review evidence, not a new
fixture admission or sandbox result. No upstream scripts ran and no pin,
runner, pilot, or baseline was edited.
