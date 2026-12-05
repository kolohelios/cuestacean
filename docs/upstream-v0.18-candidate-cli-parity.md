# #401: Installed CLI parity against Go CUE v0.18.0

## Opt-in sandbox gate

`cue-v018-candidate-cli-parity` is one explicit flake **package**, not a
required check or an input to CLI construction. It runs the same installed
[#526 candidate Cuestacean](upstream-v0.18-candidate-executor.md) twice: first
with locked Go CUE v0.16.1, then with [fixed v0.18.0](upstream-v0.18-candidate-cli.md).
Both runs use the [required CLI recipe](../infra/tooling/nix/cli-checks.nix):
the shell suite, Python parity (including package/linking, unmodified vacation
and default-order controls), and the unchanged AST atom frontend probe with the
original schema and atom. The AST atom remains a native rejection control.

The reviewed run uses the original scripts directly. The candidate run uses
[private copies](../infra/tooling/nix/stage-cli-parity-v018.py) with only the
exact Go version assertions and the Go module-language expectations changed.
Every replacement must find its reviewed anchor exactly once. Package export
and vet still test the same version rows with exact status, output and diagnostic
assertions, with the candidate-only admission split described below. The
native ceiling and noncanonical-version rejection are unchanged. No fixture or
observed output is rewritten. The gate then requires a runtime closure rooted
at the candidate Cuestacean output and excludes the exact store outputs of
**both** Go pins. This says nothing about its Go-backed build dependencies.

From the repository root in Bash, with locked inputs already available:

```bash
flake="path:$(pwd -P)?dir=infra/tooling"
opts=(--offline --option allow-import-from-derivation false
      --no-update-lock-file --no-write-lock-file)
nix eval "${opts[@]}" --raw "$flake#cue-v018-candidate-cli-parity.drvPath"
printf '\n'
nix build "${opts[@]}" --dry-run --no-link --no-substitute \
  --option builders '' --option sandbox true --option sandbox-fallback false \
  "$flake#cue-v018-candidate-cli-parity"
```

At base `150277a4341e9eb15620d76d1668d78fdfe3233c` plus this gate on
`x86_64-linux`, the offline plan listed only
`8653j040b3pfkkbygxh11ww9cyrl941c-closure-info.drv` and
`2y4ak1bv4dd60ml9smcr42w30py8m7zk-cue-v018-candidate-cli-parity.drv`.
The required CLI derivation (`r86yr5fn6f99ncgbkv5zzwjm729h318d-cuestacean-cli-verification.drv`)
rendered byte-identically. Existing package, app, devshell and check identities
were unchanged except for the repository-snapshot hygiene checks
`markdown-links` and `shell-quality`. The lock and production pin are unchanged.

Focused host runs of the rendered recipes exited 0 with completion markers and
empty stderr. For the candidate recipe the unrealized `closureInfo/store-paths`
was replaced **only on the host** by the offline recursive store query for the
candidate CLI. The two candidate-gate lanes emitted identical suite stdout
apart from the expected language version line. The standalone matrix passed;
scratch controls rejected missing or duplicated staging anchors, swapped Go
pins, either Go pin in the closure list, and a missing list or root.

A strict offline sandbox build and separate forced rebuild passed with one
local job and two cores. Only the gate and its closure manifest needed
realization. The sandbox ran both Go roles, including the AST atom control,
and confirmed neither Go CUE pin is retained by the installed CLI. This
does not promote the pin or qualify the other #401 routes.

## Historical host replay (#529)

Replayed the three runtime routes of [`cuestacean-cli`](../infra/tooling/nix/cli-checks.nix)
at `593bf1df11107e3bc2ef50463ce4fcfeb93352a8` on `x86_64-linux`. Both
pairs used the same [#526](https://github.com/kolohelios/cuestacean/pull/526)
[installed candidate Cuestacean](upstream-v0.18-candidate-executor.md),
confirmed byte-identical to the reviewed installed CLI. Only the Go oracle
varied: the locked v0.16.1 executable versus the
[fixed v0.18.0 executable](upstream-v0.18-candidate-cli.md) from CUE commit
`81b90d2963ed1d60b99306e45507fe6d73f37bb5`. Both report Go 1.26.10;
the reviewed executable reports `cue version (devel)` and language v0.16.1,
and the candidate reports `cue version v0.18.0` and language v0.18.0.

### Results and first mismatches

| Route | Reviewed Go with #526 CLI | Candidate Go with #526 CLI |
| --- | --- | --- |
| Unchanged [`test-cli.sh`](../infra/tooling/test-cli.sh) | Exit 0 | Exit 1 at line 13: `grep -Ex 'CUE language version v0\.16\.1' version`. Both streams empty; `version` contains the candidate version, and no fixture ran. Checking v0.18.0 instead **in scratch** let every body assertion pass. The script stdout differed only in that language line. |
| Unchanged [`cli-parity/check.py`](../infra/tooling/cli-parity/check.py) | Exit 0 | Exit 1 at line 1349: `AssertionError: unexpected CUE pin`, empty stdout, before `portable.cue`. Changing just that assertion in scratch reached the next pin guard: `package_check.py` expected `(devel)` / v0.16.1, but `cue version` itself returned 0 with v0.18.0 / v0.18.0 and empty stderr. The top-level round trips, JSON/profile, selectors, vet/tails and shadowing assertions had already completed. |
| Scratch `check.py` with candidate Go version and module-language expectations | Not a required gate | Exit 0 through package, scalar link, record link, unmodified vacation, imported scalar and both default orders. Only Go version assertions and the Go module ceiling rows changed. Stdout matched the reviewed run byte for byte; both had empty stderr. |
| Unchanged [`ast-atom-frontend-probe.py`](../infra/tooling/ast-atom-frontend-probe.py) | Exit 0 | Exit 0. Both Go executables exported the handwritten expected builder JSON via `./original` and via both explicit files. The ordinary-field and literal-root-embedding controls exported successfully; the sibling conflict returned 1 with empty stdout and `sibling: conflicting values 2 and 3:` in both Go runs. |

The separate, unchanged [module-language matrix](../infra/tooling/cli-parity/module_language_check.py)
passed with all three binaries. Under both `export ./trip` and `vet -c ./trip`,
v0.14.0 and v0.16.1 are admitted by all three. The first changed row is
**v0.16.2**: candidate export returns 0 with
`{"name":"museum","nights":2,"cost":30000}` (shown compacted), and vet returns
0 with empty stdout; both have empty stderr. Cuestacean and reviewed Go return
1 with empty stdout: Cuestacean reports `unsupported module language version
v0.16.2; maximum supported is v0.16.1` after the path and byte offset, and
reviewed Go reports `language version "v0.16.2" declared in module.cue is too
new for current language version "v0.16.1"`. v0.17.0 and v0.18.0 have the same
split. All three reject v0.18.1 at their respective ceilings; the native
noncanonical `v0.016.1` rejection also stays checked. This is module-profile
admission, not a mismatch on a shared supported language version.

The original AST atom is still **unsupported natively**. The installed CLI's
`export ./original` returns 1 with empty stdout and
`original/ast-atom.cue (body at byte 19): source byte 0: ordinary file fields required`
after the temporary path prefix. There is no native builder output to compare
or compile. That is an expected profile control, not a candidate regression.

No shared-profile result or asserted diagnostic mismatch surfaced after the
version/profile controls were separated; this does not compare every stderr
byte where the existing probes only check categories. The unmodified version
guards intentionally fail with the candidate; neither failure is a launch,
timeout, or registry failure. This is a host replay, not a run of the Nix
check derivation or its separate closure assertion. It does not qualify the
pin, source/value oracle routes, trace, or corpus. Production tests, pins,
manifest and baseline were not changed.

### Replay from realized paths only

From the checkout root at the revision above, use Bash on the recorded NixOS
host (or supply the corresponding host utility `PATH`). The reviewed paths
and Bash/Python/jq paths below are from the rendered required check
`/nix/store/r86yr5fn6f99ncgbkv5zzwjm729h318d-cuestacean-cli-verification.drv`.
Its test and fixture sources matched the checkout. Missing executables, a
hash mismatch, a timeout, or a failed reviewed control invalidate the paired
run; do not substitute a same-version binary. The command retains stdout,
stderr, and working files under the printed scratch path. No builds, fetches,
upstream scripts, or version shims are needed.

```bash
(
  set -euo pipefail
  src=$(pwd -P)
  store=/nix/store
  cli=$store/hrcz6s5xga7hdd8x0xqzzi1ms0qlfyzc-cuestacean/bin/cuestacean
  reviewed_cli=$store/3cvjw1h4kzcn0vgf8vm4y6lg8bqi9lrd-cuestacean/bin/cuestacean
  old=$store/nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue
  new=$store/23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue
  bash_bin=$store/13czpvp88x852739v5xi04s871pn35b5-bash-interactive-5.3p9/bin/bash
  py=$store/kp6p38x6zb21n7gdlnp9nsm2aagq7sg2-python3-3.13.17/bin/python3
  jq=$store/5gzyrb8fdgqcj9qyg0dhz5c20m0k4b78-jq-1.8.2-bin/bin/jq
  for binary in "$cli" "$reviewed_cli" "$old" "$new" "$bash_bin" "$py" "$jq"; do
    test -f "$binary" && test -x "$binary" || { echo "Missing executable: $binary" >&2; exit 1; }
  done
  cmp "$cli" "$reviewed_cli"
  sha256sum --check <<EOF
d0823f362db59197c539861c1ac3da0e72d99b264a69666b2d0f7de6612a6743  $cli
e67cd476bb3e54cab81b60a3a041fdc969377d659001984368bfe28a77ec294a  $old
9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb  $new
EOF

  work=$(mktemp -d /tmp/candidatecli401.XXXXXXXX)
  printf 'Receipts: %s\n' "$work"
  run() {
    local label=$1 expected=$2 status=0
    shift 2
    mkdir "$work/$label"
    (cd "$work/$label" && env -i LC_ALL=C PATH=/run/current-system/sw/bin \
      HOME="$work/$label" CUE_REGISTRY=none timeout -k 5s 240s "$@" </dev/null) \
      >"$work/$label.out" 2>"$work/$label.err" || status=$?
    printf '%s: exit %s (expected %s)\n' "$label" "$status" "$expected"
    test "$status" -eq "$expected"
  }
  tooling=$src/infra/tooling
  parity=$tooling/cli-parity
  for pair in reviewed candidate; do
    cue=$old expected=0
    if [ "$pair" = candidate ]; then cue=$new expected=1; fi
    run "$pair-version" 0 "$cue" version
    run "$pair-shell" "$expected" "$bash_bin" "$tooling/test-cli.sh" "$cli" "$cue" "$jq"
    run "$pair-python" "$expected" "$py" -I -B "$parity/check.py" "$cli" "$cue"
    run "$pair-atom" 0 "$py" -I -B "$tooling/ast-atom-frontend-probe.py" \
      "$cli" "$cue" "$src/bootstrap/ast-schema.cue" "$src/bootstrap/ast-atom.cue"
  done
  grep -Fx 'CUE language version v0.18.0' "$work/candidate-shell/version"
  test ! -s "$work/candidate-shell.out"
  test ! -s "$work/candidate-shell.err"
  test ! -e "$work/candidate-shell/home"
  test ! -s "$work/candidate-python.out"
  grep -Fx 'AssertionError: unexpected CUE pin' "$work/candidate-python.err"
  run language 0 "$py" -I -B "$parity/module_language_check.py" "$cli" "$old" "$new"

  # In the copy only, replace exact oracle version assertions and use the
  # already-checked candidate language rows. No semantic assertion is skipped.
  cp "$tooling/test-cli.sh" "$work/"
  cp -R "$parity" "$work/"
  "$py" -I -B - "$work" <<'PY'
from pathlib import Path
import sys

root = Path(sys.argv[1])


def replace(name, old, new):
    path = root / name
    data = path.read_bytes()
    if data.count(old) != 1:
        raise SystemExit(f"unexpected version assertion: {path}")
    path.write_bytes(data.replace(old, new))


replace("test-cli.sh", rb"CUE language version v0\.16\.1", rb"CUE language version v0\.18\.0")
for script in ("check", "scalar_link_check", "record_link_check", "vacation_check", "imported_scalar_check"):
    replace(f"cli-parity/{script}.py", b"CUE language version v0.16.1", b"CUE language version v0.18.0")
replace("cli-parity/package_check.py", b"        check_reviewed_go_language(run, root, cue)\n", b'''\
        check_go_version(run, root, cue, executable="v0.18.0", language="v0.18.0")
        check_language_rows(run, root, cue, GO_EXPORT, (
            ("v0.14.0", None), ("v0.16.1", None), ("v0.16.2", None),
            ("v0.17.0", None), ("v0.18.0", None),
            ("v0.18.1", go_too_new("v0.18.1", "v0.18.0")),
        ))
''')
PY
  run diagnostic-shell 0 "$bash_bin" "$work/test-cli.sh" "$cli" "$new" "$jq"
  run diagnostic-python 0 "$py" -I -B "$work/cli-parity/check.py" "$cli" "$new"
  for route in reviewed-python diagnostic-python reviewed-atom candidate-atom diagnostic-shell language; do
    test ! -s "$work/$route.err"
  done
  cmp "$work/reviewed-python.out" "$work/diagnostic-python.out"
  cmp "$work/reviewed-atom.out" "$work/candidate-atom.out"
  cmp <(tail -n +2 "$work/reviewed-shell.out") <(tail -n +2 "$work/diagnostic-shell.out")
)
```
