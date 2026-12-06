# #401: Instruction verifier survey on Go CUE v0.18.0

Base: `3190332b7350e0a16d7d57add6e4efbdd0eca7dc`, `x86_64-linux`.
All three required verifiers complete on reviewed v0.16.1; the fixed v0.18.0
candidate passes the isolated provider gates but fails the first full-policy
export in each. This is a host replay of `checks.x86_64-linux`, not the
similarly named `packages` that produce native DATA. It is separate
from the [opt-in instruction-meet bundle](upstream-v0.18-instruction-cases.md)
and does not qualify that bundle or change the required Go pin. See the
[opt-in unary follow-up](#opt-in-unary-verifier) for the closed-bridge route.

## Go roles and fixed inputs

The flake routes the required checks through
[Unary](../infra/tooling/nix/instruction-unary-tables-check.nix),
[Core](../infra/tooling/nix/instruction-core-cases-check.nix), and
[Right](../infra/tooling/nix/instruction-right-field-check.nix).
All three use `pkgs.cue` in two distinct roles:

- The single `oracle=…/bin/cue` assignment supplies all live Go exports,
  imports, and evals, including provider gates and negative controls. It is
  the **only** replacement in the candidate lane.
- The construction denylist inspects the native artifact's existing closure
  receipt. The reviewed CUE output, derivation, and source, plus the source
  derivation in Core and Right, remain on that list. The other denylist entries
  and native source-count checks also remain. This swap does not certify a
  new closure or test an expanded candidate denylist.

`jsonExports` remains the **reviewed** bundle. It supplies independent policy
comparisons and the existing codegen inputs, not a replacement for the live
raw operand tuple. Native DATA, the native spec exporter, executor codegen,
standalone lowering driver, jq, rustfmt, all sources, and the Rust goldens
are identical across lanes. The recipes themselves stage data and test
mutations only where they already did so; the harness makes no source edits.

Store names in this document are relative to `/nix/store`:

| Role | Realized path |
| --- | --- |
| Reviewed oracle (`cue version (devel)`, language v0.16.1) | `nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue` |
| [Fixed candidate](upstream-v0.18-candidate-cli.md) (executable and language v0.18.0) | `23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue` |
| Reviewed `jsonExports` | `h42ijq275fl447i8h7aml2fpz3rhcnw6-cuestacean-bootstrap-json` |
| Unary DATA | `7wcz40hx9dg9d5ipkwm695jl3l0k83vv-cuestacean-native-instruction-unary-tables/instruction-unary-tables.json` |
| Core DATA | `p7ppw7by3ib28vab2zhy4immahcljc24-cuestacean-native-instruction-core-cases/instruction-core-cases.json` |
| Right DATA | `2zzl7sipd5wnf3nq8h556mzbkpgi9qqg-cuestacean-native-instruction-right-field/right-field.json` |
| Raw schema / bridge | `nwqmbcp4kv5yv5r3akx72dc0c67x9zcq-schema.cue` / `sp02pzfizh45vkhripjdy143g9x0mz2l-lowering-fragments.cue` |
| Standalone Core shape | `i3vrl5fmsc62cgw9g8crh7f0cc19sq57-instruction-core-cases-schema.cue` |

Both executables report Go `go1.26.10`. Reviewed binary SHA-256:
`e67cd476bb3e54cab81b60a3a041fdc969377d659001984368bfe28a77ec294a`.
Candidate SHA-256:
`9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb`.
Its derivation `7kcdn1rza8zrapmbq6n07yijcg37fja1-cue-v018-candidate-0.18.0.drv`
fixes the inputs at upstream revision `81b90d2963ed1d60b99306e45507fe6d73f37bb5`.

## Results

The [shared provider gates](../infra/tooling/nix/instruction-consumer-gates.nix)
validate standalone Core against its own closed shape, then Right, R, Group,
Binary Tables, Binary Runtime, and Module Text/First/Step/Module. These are
completeness checks on specific selections, not a proof that the full policy
composes. Each recipe touches `probe/full-export-started` only after the
last gate has passed.

| Required check | Last candidate controls that passed | First unhandled candidate failure |
| --- | --- | --- |
| `native-instruction-unary-tables` | Standalone raw Unary Go export, sorted with the recipe's jq, matched both the fresh native export and the 2,107-byte native package DATA. All provider gates passed. | `raw "$selector" \| json > raw.json`: first full policy export, with the raw Unary owner and natural `lowering.cue`. `raw.json` is empty. The later selected-vs-raw comparisons and negatives did not run. |
| `native-instruction-core-cases` | Standalone raw Core Go export matched native DATA and the independently specified 5,298-byte tree. Shape and wrapper negatives passed for 16 absent cases, 118 missing or mistyped scalar slots, 13 arrays shortened or extended, and five extras. The native exporter rejected the standalone Go shape as expected. | First `consume_core > core-present.json`: full forward export with **published native Core DATA**, raw Right, and natural `lowering.cue`. The file is empty; later probes, bypass, override, mutation, and Rust comparisons did not run. |
| `native-instruction-right-field` | Native raw Right selection repeated in both operand orders and matched the hand-written expectation, the standalone Go export, and the 23-byte native DATA file. Go's import of selected Right DATA and all provider gates succeeded. | First `consume_core > core-present.json`: full forward export with **raw Right** and published native Core DATA, using natural `lowering.cue`. The file is empty; the later selected-vs-raw, per-use overrides, rejections, and Rust comparisons did not run. |

All three failed exports begin with `#InstructionLowering.aliases.length:
field not allowed:` at `schema.cue:111:12` and
`lowering-fragments.cue:60:27`. The traces reach `full-export-started`, and
candidate `out/` is empty in all three lanes. This is the alias embedding
boundary from the [raw instruction closedness diagnosis](upstream-v0.18-instruction-closedness.md),
not a version assertion or a missing provider. The bridge was not changed
or retested with a workaround.

The fresh Binary Tables export (`binary.json`, 1,805 bytes) and its import
(`binary-placed.cue`, 1,225 bytes) match byte-for-byte across both pins and
all three recipes. Right's separate `selected.cue` import does differ in
formatting: the candidate emits `#InstructionRightField: field: "right"`
instead of a braced struct. The failing full export uses the original Right
owner, **not** `selected.cue`.

The reviewed lane exercises the complete recipes, including:

- **Unary:** raw vs selected and both-order equality, missing provider and
  11 missing-slot controls, key/method/affix mutations with independent
  expected Rust, and distinct schema vs typed rejections.
- **Core:** provider fail-stop and recovery, bypass/backfill control,
  raw vs native for the natural and override selectors in both orders,
  cursor combinations, and independent constant/helper Rust predictions.
- **Right:** selected vs raw, priority/literal mutations, all nine per-use
  field overrides and combined masks in both orders, missing/invalid
  provider controls and the selected-data late-refinement rejection.

All three also complete their committed Rust golden comparisons on the
reviewed pin. The output files match the realized reviewed check outputs
below, except for 2/15/18 Go `.err` files respectively, whose differences
are confined to relative source location prefixes and location ordering.

## Opt-in unary verifier

`cue-v018-candidate-instruction-unary-tables` keeps the ten provider gates on
unchanged operands. For full export and eval only, it replaces the original
bridge in place with the [reviewed closed projection](upstream-v0.18-instruction-cases.md).
That preserves raw and selected Unary as distinct inputs, the original
operand order (including the explicit reversal), and the live Right → R →
Group chain. No provider is synthesized from captured output. Staging checks
the original bridge digest; the projected bytes have SHA-256
`74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27`.
Setup errors stop the verifier and cannot satisfy a Go rejection check.

The paired replay completed canonical, left-twice and reverse-selector
comparisons, bypass and provider controls, all twelve incomplete export/eval
pairs, and the three independently predicted Rust mutations. Malformed
opcode and shape still reject in CUE; the unbound case still reaches typed
validation. The candidate also excludes both Go pins from native Unary
construction. The required v0.16.1 verifier and bundle are unchanged.

The strict offline Linux build plan contained only the opt-in verifier. Of
its 18 output files, 16 matched the reviewed bytes, including the native
closure receipts, generated Rust, JSON, and typed errors. Only the two Go
schema stderr receipts differed: both still reject at `cases.unaryRuntime`,
with one additional nested closedness diagnostic on v0.18.0.

## Closed-bridge feasibility: Core and Right

On `b7eb8425554cb43209671db985998f015f2355e7`, both original rendered
recipes completed against v0.16.1. A separate host replay used the same
realized inputs, held all provider gates on the original bridge, and routed
only the two whole-policy export branches and the explicit bypass through
[`full_instruction`](../infra/tooling/nix/instruction-verifier-oracle.nix)
with the fixed v0.18.0 CLI. The replay ran in separate scratch roots with
pinned Bash/stdenv, a private environment, and no network. It did not change
the required recipes or add an opt-in check for either consumer.

- **Core:** exit 0. The complete recipe reached the bypass, rejection/recovery,
  both-order override, mutation, and Rust controls. Four retained Go JSON
  exports differ in raw field order but agree after the check's `jq -S`;
  `opcode.err` and the additional staged bridge are the other output
  differences.
- **Right:** the closed bridge clears the first raw composition failure. The
  recipe reaches the last selected Right DATA plus left-twice assertion.
  Both Go pins reject with empty export output, but the reviewed pin reports
  `cases.sum.args.1.value.value.field: conflicting values "right" and "left":`,
  while the candidate reports `cases.sum.args: field not allowed:`. The
  existing `conflicting values` assertion therefore fails. The candidate
  refusal is not evidence of the same leaf conflict; keep this verifier held.

## Opt-in Core verifier

`cue-v018-candidate-instruction-core-cases` now uses the checked bridge for
its full forward and reverse exports and the explicit bypass. The shape
checks, all ten provider gates, recovery and typed controls still use their
original routes. Both Go pins are excluded from native Core construction;
the required v0.16.1 derivation is unchanged.

The strict Linux sandbox plan required only this opt-in check. Its evidence
inventory matches the reviewed check: 113 of 118 files match byte-for-byte,
including all Rust and closure receipts. Four raw JSON exports agree apart
from member order. The malformed opcode still reports `cases.text.op`
conflicting with `unknownCoreOp`; the disjunction diagnostics differ. The
staged bridge is not copied into the retained evidence tree.

## Replay receipts

| Check suffix (`native-instruction-…`) | Required `.drv` prefix | Realized reviewed output prefix |
| --- | --- | --- |
| `unary-tables` | `h53ywhjh665p` | `snw15pgs28xw` |
| `core-cases` | `4ddqf4b8kvm8` | `pck5jrv8cnrj` |
| `right-field` | `njwj8jmm7yfq` | `nj2jgfj5qahm` |

The replay below prints each full derivation path; query its realized output
with `nix-store --query --outputs "$drv"`.

| Check suffix | Reviewed recipe SHA-256 | Candidate recipe SHA-256 |
| --- | --- | --- |
| `unary-tables` | `d58ca3c7bebdaf98fb5bd60d3f12d3ba13d0bdad972e176470296f48bc15d960` | `2dff44475ba67619859a8879efc1dc2f1299a3f07e7ef32803a44925e57ed57c` |
| `core-cases` | `b042977ffa13a79939ec71f825368d2a53b4c9a3668dfd6d5e7a3fa1f8842a9f` | `49fb72631b6c2b7cdeca864a4c2404e1f838bc67aac8cfb715bd935a0ed922c1` |
| `right-field` | `c0c6c2b2f0fd91fb7cdfaddafbf7246323fd151e4ca35c3a55753c4909373f19` | `ccbbf65f154bab265c1f063ff55f7eae8df9124f28a6fb423394837e249b0867` |

Reviewed exit is 0 with no stderr in all three. Candidate exit is 1 in all
three; recipe stdout is empty for Unary and Right. Core writes 31,916 bytes
of expected negative-control diagnostics to recipe stdout **before** the
fatal export; the failing export's own `core-present.json` is empty.
For the unhandled candidate stderr, SHA-256 is
`bb3948923aec571e57a3c1c36b7288ef952dd2d497792e3f24694da26544f261`
(Unary) and `b59bfc2b46faa5e81cf4a5b5aa6121cd8acc9b9ed7a6b3e724f57238d5c622d4`
(byte-identical in Core and Right). Relative diagnostic paths can vary with
scratch depth. Offline re-evaluation after the docs addition confirmed the
three required derivations and rendered reviewed recipes were unchanged.

## Reproduction with realized inputs

From the base workspace root in Bash, with Nix 2.34.9, jq, and Linux user and
network namespaces. Offline evaluation renders the required recipes; no
realization, builds, preflight, or upstream scripts are needed. The host
replay invokes the derivation's pinned Bash with its original builder
arguments and stdenv (including `substitute` for the existing mutations).
The candidate keeps the same builder and receives the byte-exact recipe
apart from one assignment. Each lane starts under a separate mode-0700
scratch directory, without inherited environment or credentials, with its own
home and output, `NIX_REMOTE=dummy://`, and `unshare -Urn` for network
isolation. This is not a Nix sandbox run.

```bash
set -euo pipefail
umask 077
root=$(mktemp -d /tmp/instruction-verifier-survey.XXXXXXXX)
flake="path:$(pwd -P)?dir=infra/tooling"
mkdir -p "$root"/{nix-home,nix-tmp}
opts=(--offline --no-write-lock-file --option allow-import-from-derivation false
      --option access-tokens '' --option substituters '')
clean_nix() {
  env -i PATH=/run/current-system/sw/bin HOME="$root/nix-home" \
    TMPDIR="$root/nix-tmp" NIX_REMOTE=daemon nix "$@"
}
old=/nix/store/nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue
new=$(clean_nix eval "${opts[@]}" --raw \
  "$flake#packages.x86_64-linux.cue-v018-candidate.outPath")/bin/cue
nix-store --check-validity "${old%/bin/cue}" "${new%/bin/cue}"
sha256sum "$old" "$new"
python=/nix/store/1dhnkvvsw398m8haq18mjx6i95yid3dr-python3-minimal-3.13.17/bin/python3
for name in native-instruction-{unary-tables,core-cases,right-field}; do
  drv=$(clean_nix eval "${opts[@]}" --raw "$flake#checks.x86_64-linux.$name.drvPath")
  clean_nix derivation show --offline "$drv" > "$root/$name.drv.json"
  j="$root/$name.drv.json"
  a="$root/$name.reviewed.sh" b="$root/$name.candidate.sh"
  jq -j '.derivations[].env.buildCommand' "$j" > "$a"
  "$python" -I -B - "$a" "$b" "$old" "$new" > "$root/$name.inputs" <<'PY'
from pathlib import Path
import re, sys
src, dst, old, new = sys.argv[1:]
body = Path(src).read_bytes()
a, b = (f'oracle={cue}\n'.encode() for cue in (old, new))
assert body.splitlines().count(a.rstrip(b'\n')) == 1
assert body.count(old.encode()) == 1 and new.encode() not in body
changed = body.replace(a, b)
assert changed.replace(b, a) == body
Path(dst).write_bytes(changed)
for path in sorted(set(re.findall(rb'/nix/store/[a-z0-9]{32}-[a-zA-Z0-9+._?=-]+', body))):
    print(path.decode())
PY
  mapfile -t inputs < "$root/$name.inputs"
  nix-store --check-validity "$drv" "${inputs[@]}"
  shell=$(jq -r '.derivations[].env.builder' "$j")
  stdenv=$(jq -r '.derivations[].env.stdenv' "$j")
  mapfile -t builder_args < <(jq -r '.derivations[].args[]' "$j")
  read -ra initial < <(awk -F '"' '/^initialPath=/{print $2; exit}' "$stdenv/setup")
  nix-store --check-validity "$stdenv" "${builder_args[@]:1}" "${initial[@]}"
  printf '%s\n' "$drv"
  sha256sum "$a" "$b"
  for lane in reviewed candidate; do
    run="$root/$name.$lane"
    mkdir -p "$run"/{home,tmp,cache}
    pin=$old; if [[ $lane == candidate ]]; then pin=$new; fi
    rc=0
    (
      cd "$run"
      env -i /run/current-system/sw/bin/unshare -Urn \
        /run/current-system/sw/bin/env -i PATH=/nonexistent HOME="$PWD/home" \
        "$pin" version >version 2>version.stderr || exit
      env -i /run/current-system/sw/bin/unshare -Urn \
        /run/current-system/sw/bin/env -i PATH=/nonexistent HOME="$PWD/home" \
        TMPDIR="$PWD/tmp" XDG_CACHE_HOME="$PWD/cache" LC_ALL=C NIX_REMOTE=dummy:// \
        stdenv="$stdenv" NIX_BUILD_TOP="$PWD" outputs=out out="$PWD/out" \
        BASH_XTRACEFD=9 SHELLOPTS=xtrace buildCommandPath="$root/$name.$lane.sh" \
        "$shell" "${builder_args[@]}" 9>trace >stdout 2>stderr
    ) || rc=$?
    printf '%s\n' "$rc" > "$run/status"
  done
done
printf 'Private receipts: %s\n' "$root"
```
