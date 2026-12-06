# #401: Right selected-DATA conflict on the closed bridge

Base `2c6b2a8d064b40942e71531033edf88a3f2d85fe`, `x86_64-linux`.
The exact late-refinement conflict is recoverable on v0.18.0: in the
**verifier's closed bridge**, project the live Group sum into a closed call
with a local two-element list. Keep the original selector, the selected
Right DATA import, and all ten original provider gates. This is a host
diagnostic proof, not a replacement recipe, compatibility qualification,
or change to the required verifier or pin.

The opt-in `cue-v018-candidate-instruction-right-field` verifier now uses
this projection for that assertion only. It requires status 1, empty stdout,
a completed provider-gate marker, and the exact leaf-conflict heading. The
ordinary closed bridge remains in use for the other full exports. Both pins'
construction dependency exclusions and the original required verifier are
preserved. In sandbox, 450 of 460 artifacts matched byte-for-byte, including
all Rust. Five CUE imports had equal re-exported values, three JSON files
changed member order, and two Go diagnostic receipts differed.

## What was masked

The [verifier survey](upstream-v0.18-instruction-verifier-survey.md#closed-bridge-feasibility-core-and-right)
reached Right's selected-DATA rejection after the other closed-bridge
controls. The [required recipe](../infra/tooling/nix/instruction-right-field-check.nix)
first verifies native `{"field":"right"}` against its independent
expectation and the live Go selection. It imports that DATA under
`#InstructionRightField` in `selected.cue`. That import is not the
[raw owner](../bootstrap/instruction-right-field.cue), whose
`*"right" | "left"` can still meet a later `"left"` constraint. In both
routes the live chain is Right → [R](../bootstrap/instruction-right-operand.cue)
→ [Group](../bootstrap/instruction-operand-cases.cue). The unmodified
[left-twice selector](../bootstrap/tests/valid/lowering-left-twice.cue)
embeds the full `#InstructionLowering` and constrains only
`cases.sum.args[1].value.value.field`. The raw route must use its original
owner again after the gates, not any of the gate exports.

The prior host receipts are under
`/tmp/cuestacean-v018-binary.zNykQu4C/coreright/{required,staged}/*right-field-verification/`.
In `probe/selected-conflict.err` the reviewed original bridge reports
`cases.sum.args.1.value.value.field: conflicting values "right" and "left":`;
the fixed candidate on the closed bridge reports
`cases.sum.args: field not allowed:`. The latter points at the selector's
`args`, the provider sum call, and the bridge's live sum reference. Both
exports have empty stdout. A failure at `args` does not establish a
conflict at the leaf. The new replay also tests the **same closed bridge**
on v0.16.1 and observes the leaf conflict there, isolating the diagnostic
difference from the prior bridge swap.

## Bounded stage

Apply just the following replacement to the single `sum` declaration in the
[existing closed projection](../infra/tooling/instruction-closedness-probe.py),
not the original bridge or Group source:

```cue
sum: close({
    op:   #InstructionOperandCases.cases.sum.op
    path: #InstructionOperandCases.cases.sum.path
    args: [#InstructionOperandCases.cases.sum.args[0], #InstructionOperandCases.cases.sum.args[1]]
})
```

This changes where the call/list is formed; every value still comes from
the same live Group sum and both operand records are referenced intact.
It does not insert `"right"` or `"left"`, pre-export Group, replace the
selector with a leaf-only test, open any schema, or relax the grammar.
`#LoweringPolicy`, the closed cases and aliases, and all other case slots
remain unchanged. Merely referencing `sum.args` and meeting that reference
with `[_, _]` in the same closed call still produces `args: field not
allowed` on v0.18.0. Keeping the same fields but building the list locally
is enough in this reproducer; that is an observed representation boundary,
not an attribution to a specific upstream evaluator implementation.

The safe scope for any later verifier use is the exact selected-DATA plus
original left-twice assertion, after the existing gates. The closed
`Call` at the original Group gate admits exactly `op`, `path` and `args`
with two closed wrapped operands. That gate must precede projection so a
future extra field/argument cannot just disappear; also guard the reviewed
bridge/producers/selector and the unique `sum` anchor and replace exactly
one bridge operand in place. Use status 1, empty stdout and the exact leaf
conflict heading with both literals, not a grep for an arbitrary
`conflicting values` line. Setup errors, missing providers, or generic
closedness must not count. Select the stage before the full export for
this one assertion, not as a retry on rejection. The other uses below
are explicit controls, not proposed widening of the path. The existing
raw path and all other checks stay as they are.

## Host results

Both pins used the same ordered inputs from the rendered Right recipe and
regenerated Right DATA placement and Binary Tables placement live. Forward
and the recipe's explicit reverse order gave the same results. The gates
used the original bridge (or standalone provider shapes); the stage only
replaced the bridge at the full export. For the target assertion the replay
compared gate and full argv against the original recipe route.

| Selected Right DATA + original left-twice | Reviewed v0.16.1 | Fixed v0.18.0 |
| --- | --- | --- |
| Original bridge | Exact leaf conflict | `#InstructionLowering.aliases.length: field not allowed:` |
| Existing closed bridge | Exact leaf conflict | `cases.sum.args: field not allowed:` |
| Closed call with `sum.args & [_, _]` | Exact leaf conflict | `cases.sum.args: field not allowed:` |
| Closed call with local list | Exact leaf conflict | **Exact leaf conflict** |

All four rows exit 1 with empty stdout on both pins. In the recovered
conflict, stderr names the original left-twice selector, R, Group and
`selected.cue` as well as the local bridge. Both closed bridges export
selected/natural, raw/natural, and the live positive counterpart
(selected DATA + same fixture structure, constraining `"right"` instead
of `"left"`) to the same reviewed `lowering.json` bytes after the recipe's
`jq -S`. With the **raw** Right owner and the **original** `"left"` selector,
both bridges export the reviewed `lowering-left-twice.json`: only the sum
R field changes; no other Right use is frozen or changed by that context.

On the local-list bridge, every negative below exits 1 with empty stdout.
Semantic witnesses are exact diagnostic lines, not necessarily the first
line when CUE reports disjunction branches.

| Control | Witness on both pins unless noted |
| --- | --- |
| Selected + integer at target | Same leaf, `42 and string (mismatched types int and string)` |
| Selected + `"middle"` at target | Same leaf, `"right" and "middle"` conflict |
| Wrong sum opcode / different valid sum path | `cases.sum.op` conflicts on `"call"` / `"notAnOpcode"`; `cases.sum.path` conflicts on `"runtime::sum"` / `"runtime::subtract"` |
| One / three sum args | `cases.sum.args: incompatible list lengths (1 and 2):` / `(2 and 3):` |
| Extra in sum / extra case | `cases.sum.extra` / `cases.extra`: `field not allowed` |
| Wrong policy version | `formatVersion: conflicting values 1 and 2:` |
| Extra inside R leaf record | Rejected, but **not** diagnostic parity: reviewed empty disjunction at `cases.sum`, candidate generic closedness at `cases.sum.args` |
| Raw + `"middle"` at target | Rejected: reviewed leaf disjunction rejects both strings, candidate reports a struct/string mismatch at `cases.sum.args.1.value`, not a leaf conflict |
| Missing Right / Group sum with three args | Gate failure, no full export: incomplete `#InstructionRightField.field` / list length conflict at `#InstructionOperandCases.cases.sum.args` |

The last two full-export negatives show why the stage is not a general
repair for candidate diagnostic masking. The malformed Group control
changes just `sum.args` in a scratch copy and never gets past the original
Group gate; it is not part of the normal input tuple.

## Receipts

Offline evaluation at the base resolved the required Right check to
`/nix/store/njwj8jmm7yfqlfa33n5hn24i1y7bf0fp-cuestacean-native-instruction-right-field-verification.drv`.
Its rendered recipe SHA-256 is
`c0c6c2b2f0fd91fb7cdfaddafbf7246323fd151e4ca35c3a55753c4909373f19`,
identical to `coreright/right.sh`. The candidate outPath and executable
hashes are those in the [survey](upstream-v0.18-instruction-verifier-survey.md#go-roles-and-fixed-inputs).
There are no sandbox or end-to-end Right results for the new stage.

| Artifact | SHA-256 |
| --- | --- |
| Original left-twice selector | `82c4cb970148a503721d50ed8033b06b1d9828f32a78aa07133b6e1a74c463f4` |
| Closed bridge | `74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27` |
| Closed local-list bridge | `75fb37e7c615f9d19fc5d766b7919dbed833a4e436b2afc1dcf767170413ae20` |
| Closed list-meet control | `323e6e8d4ee5fe2d7ee7e0d2a4e1875add0224e2baadb33ae224fbe7c3f371be` |
| Selected Right DATA (23 bytes) | `573ba7c2225935a463e2857cb68cd80ec6da8d820aff9d78e7b8bfdae6b72c81` |
| `selected.cue` reviewed / candidate | `490fdf5bb51391227fbdf739e7bc88b68e7101ff33e43e82c2fee7eda2d09456` / `9b6717c7988a8c095ca3de2dee2dd7f9a843f1ce6060a46ab351e9d230698f77` |
| `binary-placed.cue` (both pins) | `35922c2b5180947e90abab639599c6dd802746a8b1e24e2f1dc4d5063f30d5ea` |
| Local-list natural / raw-left sorted JSON (both pins) | `d6f9f6cc2dc8d8108082c0c0c82f1351ae54059021e50c11f5000584c1d79f21` / `81b29cbbff20c10458dc560281e70709185204a63c5e226b9dd9386acfa241b1` |
| Recovered conflict stderr reviewed / candidate (same in both orders; paths can vary with scratch depth) | `e3b5e13617aefb810921a62be6bb73be1b70cc35767507da7b7e6057ddec8394` / `95d2f7d793bc025e531519672a785f6c57221ee29352de90f0757bd8a94a917f` |

## Reproduce with realized inputs

Run the following block from the base workspace root on Linux with Nix,
`jq`, Bash, and user/network namespaces. It reads a fixed realized recipe,
uses its setup through the Right DATA import, and exercises the original
provider gates and exact full tuple with marked scratch bridge variants.
The pinned Bash and CUE processes run in a private environment without
network access. The reviewed bundle is used only to compare completed
exports. Nothing is realized or built; this does not run the rest of the
Right recipe, preflight, or upstream scripts. Each probe retains its
ordered `.argv`, `.rc`, `.json` and `.err` under `old-run/probe` or
`new-run/probe` in the printed scratch root.

```bash
set -euo pipefail
umask 077
repo=$(pwd -P)
root=$(mktemp -d /tmp/instruction-right-conflict.XXXXXXXX)
printf 'Private receipts: %s\n' "$root"
mkdir "$root/nix-home"
drv=/nix/store/njwj8jmm7yfqlfa33n5hn24i1y7bf0fp-cuestacean-native-instruction-right-field-verification.drv
python=/nix/store/1dhnkvvsw398m8haq18mjx6i95yid3dr-python3-minimal-3.13.17/bin/python3
env -i PATH=/run/current-system/sw/bin HOME="$root/nix-home" NIX_REMOTE=daemon \
  nix derivation show --offline "$drv" > "$root/recipe.json"
jq -j '.derivations[].env.buildCommand' "$root/recipe.json" > "$root/right.sh"
shell=$(jq -r '.derivations[].env.builder' "$root/recipe.json")
"$python" -I -B - "$root" "$repo" <<'PY'
import hashlib, re, runpy, sys
from pathlib import Path

root, repo = map(Path, sys.argv[1:])
def sha(data):
    return hashlib.sha256(data).hexdigest()

def once(data, before, after):
    assert data.count(before) == 1, before
    return data.replace(before, after, 1)

recipe = (root / 'right.sh').read_bytes()
assert sha(recipe) == 'c0c6c2b2f0fd91fb7cdfaddafbf7246323fd151e4ca35c3a55753c4909373f19'
prefix = recipe.split(b'consume_core() {', 1)[0]
# Change only the full exports inside policy(), not its gates or the imports.
a, b = prefix.index(b'policy() {'), prefix.index(b'\nnative "$owner"')
body = prefix[a:b]
assert body.count(b'cue export ') == 2
prefix = prefix[:a] + body.replace(b'cue export ', b'probe_export ') + prefix[b:]
old = b'/nix/store/nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue'
new = b'/nix/store/23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue'
assert sha(Path(old.decode()).read_bytes()) == 'e67cd476bb3e54cab81b60a3a041fdc969377d659001984368bfe28a77ec294a'
assert sha(Path(new.decode()).read_bytes()) == '9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb'
(root / 'old-setup.sh').write_bytes(prefix)
(root / 'new-setup.sh').write_bytes(once(prefix, b'oracle='+old+b'\n', b'oracle='+new+b'\n'))
for name, rel in [('bridge', 'lowering-fragments.cue'), ('schema', 'schema.cue'),
                  ('selector', 'lowering.cue'), ('core', 'instruction-core-cases.cue'),
                  ('operand', 'instruction-right-operand.cue'), ('group', 'instruction-operand-cases.cue')]:
    path, = re.findall(rb'^'+name.encode()+rb'=(/nix/store/[^\n ]+)$', prefix, re.M)
    assert Path(path.decode()).read_bytes() == (repo/'bootstrap'/rel).read_bytes(), rel
left, = set(re.findall(rb'/nix/store/[a-z0-9]{32}-lowering-left-twice\.cue', recipe))
assert Path(left.decode()).read_bytes() == (repo/'bootstrap/tests/valid/lowering-left-twice.cue').read_bytes()
(root/'left-path').write_bytes(left+b'\n')
source = (repo/'bootstrap/lowering-fragments.cue').read_bytes()
selector = Path(left.decode()).read_bytes()
assert len(source) <= 65536
assert sha(source) == '73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228'
assert sha(selector) == '82c4cb970148a503721d50ed8033b06b1d9828f32a78aa07133b6e1a74c463f4'
closed = runpy.run_path(str(repo/'infra/tooling/instruction-closedness-probe.py'))['closed_cases'](source)
assert sha(closed) == '74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27'
sumref = b'#InstructionOperandCases.cases.sum'
anchor = b'\t\tsum: ' + sumref + b'\n'
for variant, args in [
        ('local', sumref+b'.args[0], '+sumref+b'.args[1]'),
        ('list-meet', None)]:
    arglist = b'['+args+b']' if args else sumref+b'.args & [_, _]'
    declaration = (b'\t\tsum: close({\n\t\t\top: '+sumref+b'.op\n\t\t\tpath: '+sumref+
                   b'.path\n\t\t\targs: '+arglist+b'\n\t\t})\n')
    (root/(variant+'.cue')).write_bytes(once(closed, anchor, declaration))
(root/'closed.cue').write_bytes(closed)
(root/'match.cue').write_bytes(once(selector,b'field: "left"',b'field: "right"'))
(root/'wanted-type.cue').write_bytes(once(selector,b'"left"',b'42'))
(root/'wanted-value.cue').write_bytes(once(selector,b'"left"',b'"middle"'))
(root/'long-args.cue').write_bytes(once(selector,b'"left"}]',b'"right"}, _]'))
(root/'short-args.cue').write_bytes(once(selector,b'[_, {value: value: field: "left"}]',b'[_]'))
(root/'extra-sum.cue').write_bytes(b'package bootstrap\n#InstructionLowering & {cases: sum: extra: true}\n')
(root/'extra-leaf.cue').write_bytes(b'package bootstrap\n#InstructionLowering & {cases: sum: args: [_, {value: value: extra: true}]}\n')
(root/'wrong-op.cue').write_bytes(b'package bootstrap\n#InstructionLowering & {cases: sum: op: "notAnOpcode"}\n')
(root/'wrong-path.cue').write_bytes(b'package bootstrap\n#InstructionLowering & {cases: sum: path: "runtime::subtract"}\n')
(root/'wrong-version.cue').write_bytes(b'package bootstrap\n#InstructionLowering & {formatVersion: 2}\n')
(root/'extra-case.cue').write_bytes(b'package bootstrap\n#InstructionLowering & {cases: extra: {op: "text", value: "unused"}}\n')
group = (repo/'bootstrap/instruction-operand-cases.cue').read_bytes()
(root/'bad-group.cue').write_bytes(once(group,b'"runtime::sum", args: [L, R]',
                                           b'"runtime::sum", args: [L, R, R]'))
PY

cat > "$root/matrix.sh" <<'BASH'
set -euo pipefail
root=$1 lane=$2 repo=$3
mkdir -p "$root/$lane-run"
cd "$root/$lane-run"
out="$PWD/out"
source "$root/$lane-setup.sh"
cmp "$owner" "$repo/bootstrap/instruction-right-field.cue"
cue version > version
IFS= read -r left < "$root/left-path"
# Observe each CUE call; do not change the recipe's gate operands.
cue() {
  (printf '%s\t' "$@"; printf '\n') >> "$label.argv"
  env -i HOME="$PWD/home" PATH=/nonexistent "$oracle" "$@"
}
probe_export() {
  local p seen=0
  local -a args=()
  for p; do
    if [[ $p == "$bridge" ]]; then
      p=$staged; seen=$((seen + 1))
    fi
    args+=("$p")
  done
  [[ $seen == 1 && -s $staged ]] || exit 125
  cue export "${args[@]}"
}
run() {
  local label=$1 variant=$2 route=$3 ctx=$4 order=$5 rc=0 staged
  case $variant in original) staged=$bridge;; *) staged=$root/$variant.cue;; esac
  rm -f full-export-started
  policy "$route" "$ctx" "$order" > "$label.json" 2> "$label.err" || rc=$?
  echo "$rc" > "$label.rc"
  case $label in
    missing-right|bad-group)
      local calls=2
      if [[ $label == bad-group ]]; then calls=4; fi
      test ! -e full-export-started && test "$(wc -l < "$label.argv")" -eq "$calls" || exit 125
      ;;
    *)
      test -f full-export-started && test "$(wc -l < "$label.argv")" -eq 11 || exit 125
      if [[ $rc == 0 ]]; then json < "$label.json" > "$label.sorted"; fi
      ;;
  esac
  printf '%s %s %s %s\n' "$lane" "$label" "$rc" "$(head -n 1 "$label.err")"
}
for order in forward reverse; do
  for variant in original closed local list-meet; do
    run "$variant-conflict-$order" "$variant" selected.cue "$left" "$order"
  done
  for variant in closed local; do
    run "$variant-natural-$order" "$variant" selected.cue "$selector" "$order"
    run "$variant-raw-natural-$order" "$variant" "$owner" "$selector" "$order"
    run "$variant-raw-left-$order" "$variant" "$owner" "$left" "$order"
    run "$variant-match-$order" "$variant" selected.cue "$root/match.cue" "$order"
  done
  for control in wanted-type wanted-value wrong-op wrong-path long-args short-args extra-sum extra-leaf wrong-version extra-case; do
    run "$control-$order" local selected.cue "$root/$control.cue" "$order"
  done
  run "raw-middle-$order" local "$owner" "$root/wanted-value.cue" "$order"
done
run missing-right local '' "$left" forward
# Gate-only malformed provider control; never use it in full projection.
group="$root/bad-group.cue"
run bad-group local selected.cue "$left" forward
BASH
for lane in old new; do
  env -i PATH=/run/current-system/sw/bin LC_ALL=C NIX_REMOTE=dummy:// \
    unshare -Urn "$shell" "$root/matrix.sh" "$root" "$lane" "$repo"
done | tee "$root/matrix.log"

"$python" -I -B - "$root" <<'PY'
import hashlib, json, sys
from pathlib import Path

root = Path(sys.argv[1]); left = (root/'left-path').read_text().strip()
reviewed = Path('/nix/store/h42ijq275fl447i8h7aml2fpz3rhcnw6-cuestacean-bootstrap-json')
natural = (reviewed/'lowering.json').read_bytes()
twice = (reviewed/'tests/valid/lowering-left-twice.json').read_bytes()
leaf = 'cases.sum.args.1.value.value.field'
conflict = f'{leaf}: conflicting values "right" and "left":'
cannot_args = 'cases.sum.args: field not allowed:'
negatives = {
    'wanted-type': f'{leaf}: conflicting values 42 and string (mismatched types int and string):',
    'wanted-value': f'{leaf}: conflicting values "right" and "middle":',
    'wrong-op': 'cases.sum.op: conflicting values "call" and "notAnOpcode":',
    'wrong-path': 'cases.sum.path: conflicting values "runtime::sum" and "runtime::subtract":',
    'long-args': 'cases.sum.args: incompatible list lengths (2 and 3):',
    'short-args': 'cases.sum.args: incompatible list lengths (1 and 2):',
    'extra-sum': 'cases.sum.extra: field not allowed:',
    'wrong-version': 'formatVersion: conflicting values 1 and 2:',
    'extra-case': 'cases.extra: field not allowed:',
}

def verify(label, rc, diagnostic=None, first=False):
    stem = d/label
    stdout = stem.with_suffix('.json').read_bytes()
    err = stem.with_suffix('.err').read_text()
    assert stem.with_suffix('.rc').read_text() == f'{rc}\n', label
    if rc:
        assert not stdout and err and 'not found' not in err and 'undefined' not in err, label
        if diagnostic:
            assert diagnostic in (err.splitlines()[:1] if first else err.splitlines()), label
        if label.startswith('local-conflict'):
            for loc in ('instruction-right-operand.cue:', 'instruction-operand-cases.cue:',
                        '-lowering-left-twice.cue:', './selected.cue:', '/local.cue:'):
                assert loc in err, loc
    else:
        assert not err and stdout, label
        assert stem.with_suffix('.sorted').read_bytes() == (twice if '-raw-left-' in label else natural), label

for lane in ('old', 'new'):
    d = root/f'{lane}-run/probe'
    assert f'CUE language version v0.{16 if lane == "old" else 18}.' in (d/'version').read_text()
    for order in ('forward', 'reverse'):
        baseline = (d/f'original-conflict-{order}.argv').read_text().splitlines()
        for variant in ('original', 'closed', 'list-meet', 'local'):
            label = f'{variant}-conflict-{order}'
            diag = conflict if lane == 'old' or variant == 'local' else (
                '#InstructionLowering.aliases.length: field not allowed:' if variant == 'original' else cannot_args)
            verify(label, 1, diag, first=True)
            argv = (d/f'{label}.argv').read_text().splitlines()
            assert argv[:10] == baseline[:10]
            assert 'selected.cue' in argv[-1].split('\t') and left in argv[-1].split('\t')
            if variant != 'original':
                got = argv[-1].split('\t')
                want = baseline[-1].split('\t')
                indices = [i for i, p in enumerate(want) if p.endswith('-lowering-fragments.cue')]
                assert len(indices) == 1
                want[indices[0]] = str(root/f'{variant}.cue')
                assert got == want, label
        for variant in ('closed', 'local'):
            for positive in ('natural', 'raw-natural', 'raw-left', 'match'):
                verify(f'{variant}-{positive}-{order}', 0)
        for negative, diag in negatives.items():
            verify(f'{negative}-{order}', 1, diag)
        verify(f'extra-leaf-{order}', 1, 'cases.sum: 9 errors in empty disjunction:' if lane == 'old' else cannot_args, first=True)
        verify(f'raw-middle-{order}', 1, f'{leaf}: conflicting values "left" and "middle":' if lane == 'old' else
               'cases.sum.args.1.value: conflicting values {value:{field:"middle"}} and string (mismatched types struct and string):')
    verify('missing-right', 1, '#InstructionRightField.field: incomplete value string:', first=True)
    verify('bad-group', 1, '#InstructionOperandCases.cases.sum.args: incompatible list lengths (2 and 3):', first=True)
    for label in ('local-conflict-forward.err', 'local-natural-forward.sorted', 'local-raw-left-forward.sorted'):
        print(lane, label, hashlib.sha256((d/label).read_bytes()).hexdigest())

# The two live pins received identical operand argv, including each gate.
for p in sorted((root/'old-run/probe').glob('*.argv')):
    assert p.read_bytes() == (root/'new-run/probe'/p.name).read_bytes(), p.name
expected = json.loads(natural)
field = expected['cases']['sum']['args'][1]['value']['value']
assert field['field'] == 'right'
field['field'] = 'left'
assert expected == json.loads(twice)
print('Verified: both pins, exact leaf, gate routes, whole-policy controls and negatives')
PY
```
