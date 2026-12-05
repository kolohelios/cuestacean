#!/usr/bin/env python3
"""Replay the raw instruction proofs or stage the opt-in bundle bridge; no builds."""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

STORE = Path('/nix/store')
SRC = STORE / '88cwgh5vsv8flyfwlps6bl3ks8b68l08-source'
BUNDLE = STORE / 'h42ijq275fl447i8h7aml2fpz3rhcnw6-cuestacean-bootstrap-json'
OLD = STORE / 'nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue'
NEW = STORE / '23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue'
JQ = STORE / '5gzyrb8fdgqcj9qyg0dhz5c20m0k4b78-jq-1.8.2-bin/bin/jq'
UNARY = STORE / ('7wcz40hx9dg9d5ipkwm695jl3l0k83vv-cuestacean-native-instruction-unary-tables/'
                 'instruction-unary-tables.json')
BINARY = STORE / ('2d69bviy82nnb6ncv1h3hg6f4fl8lih9-cuestacean-native-instruction-binary-tables/'
                  'instruction-binary-tables.json')
TEXT = STORE / ('vyriz1zdvxznpp2r064lr8r7lvlw5mdm-cuestacean-native-instruction-module-text/'
                'instruction-module-text.json')
CANONICAL = STORE / ('mxn3m7pwigc03967cwpk7a3ba85j9mjk-cuestacean-native-instruction-lowering-policy/'
                     'lowering.json')
MODULE_SCHEMA = STORE / '0156yxzya0kjsrvzn7qprp5rw9xs50ly-instruction-module-schema.cue'
CORE_GATE = (
    STORE / 'i3vrl5fmsc62cgw9g8crh7f0cc19sq57-instruction-core-cases-schema.cue',
    STORE / '4n5vp1rvj1krdlvcvzcchjbj24xz2g64-instruction-core-cases.cue',
)
SELECTOR = 'tests/valid/lowering-left-twice.cue'
REVERSE_SELECTOR = 'tests/valid/lowering-reverse.cue'
OVERRIDE_SELECTORS = (SELECTOR, REVERSE_SELECTOR)
SELECTOR_HASHES = {
    SELECTOR: '82c4cb970148a503721d50ed8033b06b1d9828f32a78aa07133b6e1a74c463f4',
    REVERSE_SELECTOR: 'a4979518477c2ae34c6946ec00543aa3c79441d69c24e4db883fd64baa4af742',
    # Natural selection on the raw tuple is a replay control, not a bundle route.
    'lowering.cue': '77bd4dad9b41edc7b5c85849f072fb9660e1485beb282e1886722192c90ecf42',
}
ALIAS_ERROR = '#InstructionLowering.aliases.length: field not allowed:'
CASE_ERROR = '#InstructionLowering.cases.binaryRuntime: field not allowed:'
UNARY_ERROR = 'cases.unaryRuntime.parts.0.cases: field not allowed:'
UNARY_EXPR = 'cases.unaryRuntime.parts[0]'
OVERRIDE = '{cases: sum: args: [_, {value: value: field: "left"}]}'
DIAGNOSTICS = re.compile(rb'^[\w.#-]+: (?:field not allowed:|\d+ errors in empty disjunction:|conflicting values )')


def check(ok, detail):
    if not ok:
        raise SystemExit(detail)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def replace_once(data, before, after):
    check(data.count(before) == 1, f'drifted anchor: {before!r}')
    return data.replace(before, after, 1)


class Replay:
    def __init__(self, root, name, pin):
        self.cwd = root / name
        self.cwd.mkdir()
        home = self.cwd / 'home'
        home.mkdir()
        self.env = dict(HOME=str(home), PATH='/nonexistent', CUE_REGISTRY='none', LC_ALL='C', TZ='UTC')
        self.pin = pin

    def call(self, label, *args, status=0, first=None, contains=(), cwd=None):
        run = subprocess.run([self.pin, *args], cwd=cwd or self.cwd, env=self.env,
                             capture_output=True, timeout=20, check=False)
        (self.cwd / f'{label}.argv').write_text(json.dumps([str(self.pin), *map(str, args)]) + '\n')
        (self.cwd / f'{label}.out').write_bytes(run.stdout)
        (self.cwd / f'{label}.err').write_bytes(run.stderr)
        (self.cwd / f'{label}.rc').write_text(f'{run.returncode}\n')
        err = run.stderr.decode()
        check(run.returncode == status, f'{self.cwd}/{label}: unexpected exit {run.returncode}')
        if status == 0:
            check(not err, f'{self.cwd}/{label}: unexpected stderr')
        else:
            check(not run.stdout and err and not re.search(r'reference .*not found|undefined', err),
                  f'{self.cwd}/{label}: not an evaluation rejection')
            check(first is None or err.splitlines()[0] == first, f'{label}: unexpected first error')
            check(all(x in err for x in contains), f'{self.cwd}/{label}: missing expected error')
        return run.stdout

    def export(self, label, *args, **kw):
        return self.call(label, 'export', *args, '--out', 'json', **kw)

    def gates(self, label, files, *, reject=None):
        schema, fragment, _, module, text, first, step, binary, _, group, runtime, operand, right, _ = files
        gates = [(helper, (MODULE_SCHEMA, module, text, first, step), '#' + helper)
                 for helper in ('InstructionModuleText', 'InstructionModuleFirst', 'InstructionModuleStep',
                                'InstructionModule')]
        gates.append(('Core', CORE_GATE, None))
        gates.extend((helper, (schema, fragment, *providers), '#Instruction' + helper)
                     for helper, providers in (
                         ('RightField', (right,)), ('RightOperand', (right, operand)),
                         ('OperandCases', (right, operand, group)), ('BinaryTables', (binary,)),
                         ('BinaryRuntime', (right, operand, group, binary, runtime)),
                     ))
        for helper, providers, expr in gates:
            args = tuple(p for p in providers if p is not None) + (('-e', expr) if expr else ())
            if reject and helper == reject[0]:
                self.call(f'{label}-gate-{helper}', 'export', *args, status=1, contains=(reject[1],))
                return
            self.call(f'{label}-gate-{helper}', 'export', *args)
        check(reject is None, f'{label}: expected gate not found')
        (self.cwd / f'{label}.full-export-started').touch()

    def tuple(self, source):
        for kind, data, name in (('BinaryTables', BINARY, 'instruction-binary-tables.cue'),
                                 ('ModuleText', TEXT, 'instruction-module-text.cue')):
            self.call('import-' + kind, 'import', '-p', 'bootstrap', '-l', f'#Instruction{kind}:',
                      '-o', self.cwd / name, data)
        return (
            source / 'schema.cue', source / 'lowering-fragments.cue', UNARY,
            source / 'instruction-module.cue', self.cwd / 'instruction-module-text.cue',
            source / 'instruction-module-first.cue', source / 'instruction-module-step.cue',
            self.cwd / 'instruction-binary-tables.cue', source / 'instruction-core-cases.cue',
            source / 'instruction-operand-cases.cue', source / 'instruction-binary-runtime.cue',
            source / 'instruction-right-operand.cue', source / 'instruction-right-field.cue', source / SELECTOR,
        )

    def norm(self, label, data):
        normalized = subprocess.run([JQ, '-S', '.'], input=data, env=self.env, cwd=self.cwd,
                                    capture_output=True, check=True, timeout=10)
        check(not normalized.stderr, 'jq emitted stderr')
        (self.cwd / f'{label}.sorted.json').write_bytes(normalized.stdout)
        return normalized.stdout


def language_controls(root, old, new, unary_select):
    strict = 'package bootstrap\n#Body: {a: 1}\n#Body\nb: 2\n'
    alias = '''package bootstrap
#Binary: close({aliases: close({index: string})})
#Binary: aliases: index: "binaryRuntime"
#Policy: {aliases?: [string & !=""]: string & !=""}
#Bridge: #Policy & {aliases: {length: _, #Binary.aliases}}
#Bridge & {aliases: length: "unaryRuntime"}
'''
    case = '''package bootstrap
#Group: {cases: {sum: {op: "text", value: "datum"}}}
#Bridge: #LoweringPolicy & {cases: {#Group.cases, unaryRuntime: _}}
#Bridge
'''
    variants = {
        'strict': (strict, 'b: field not allowed:'),
        'alias': (alias, '#Bridge.aliases.length: field not allowed:'),
        'alias-no-schema': (alias.replace('#Policy & ', ''), '#Bridge.aliases.length: field not allowed:'),
        'alias-projected': (alias.replace('#Binary.aliases}}', r'for k, v in #Binary.aliases {"\(k)": v}}}'), None),
        'case': (case, UNARY_ERROR),
        'case-no-embed': (case.replace('#Group.cases,', 'sum: #Group.cases.sum,'), None),
    }
    for run, version in [(old, None), (new, None), *((new, v) for v in ('v0.16.1', 'v0.17.0', 'v0.18.0'))]:
        name = f'controls-{run.cwd.name}-{version or "moduleless"}'
        cwd = root / name
        cwd.mkdir()
        if version:
            (cwd / 'cue.mod').mkdir()
            (cwd / 'cue.mod/module.cue').write_text(f'module: "probe.example/local"\nlanguage: version: "{version}"\n')
        for label, (source, diagnostic) in variants.items():
            target = cwd / f'{label}.cue'
            target.write_text(source)
            if label.startswith('case'):
                # Exact read-only schema and native JSON operands, not made-up DATA.
                args = (SRC / 'schema.cue', UNARY, target, '-e', UNARY_EXPR)
            else:
                args = (target,)
            bad = run is new and version in (None, 'v0.18.0') and diagnostic
            out = run.export(f'{name}-{label}', *args, cwd=cwd,
                             **(dict(status=1, contains=(diagnostic,)) if bad else {}))
            if not bad and label.startswith('case'):
                check(out == unary_select, f'{name}-{label}: select bytes changed')
            elif not bad:
                want = dict(a=1, b=2) if label == 'strict' else dict(aliases=dict(
                    length='unaryRuntime', index='binaryRuntime'))
                check(json.loads(out) == want, f'{name}-{label}: unexpected output')


def record_tuple(run, row, name='tuple'):
    workspace = Path(__file__).resolve().parents[2] / 'bootstrap'
    for operand in row:
        if operand.is_relative_to(SRC):
            check(operand.read_bytes() == (workspace / operand.relative_to(SRC)).read_bytes(),
                  f'workspace source drift: {operand.name}')
    (run.cwd / f'{name}.sha256').write_text(''.join(f'{sha(f.read_bytes())}  {f}\n' for f in row))


def alias_fragments(fragment):
    unclosed = replace_once(fragment, b'\t\t#InstructionBinaryTables.aliases\n',
                            b'\t\tfor key, value in #InstructionBinaryTables.aliases {"\\(key)": value}\n')
    closed = replace_once(unclosed, b'#LoweringPolicy & {\n\taliases: {', b'#LoweringPolicy & {\n\taliases: close({')
    closed = replace_once(closed, b'\n\t}\n\tmodule: #InstructionModule.module',
                          b'\n\t})\n\tmodule: #InstructionModule.module')
    check(sha(closed) == 'bc55811198e6bd2be221c5b2e4d9a1b63d4f90a8c7dd18bfe8b6a9f0497c3f93', 'scratch fragment drift')
    return unclosed, closed


def main():
    root = Path(tempfile.mkdtemp(prefix='instruction-closedness.'))
    print(f'Receipts: {root}', flush=True)
    old, new = Replay(root, 'old', OLD), Replay(root, 'new', NEW)
    files, full = {}, {}
    for run, version in ((old, b'v0.16.1'), (new, b'v0.18.0')):
        check(b'CUE language version ' + version in run.call('version', 'version'), 'wrong CLI language version')
        row = files[run] = run.tuple(SRC)
        record_tuple(run, row)
        # #517 stops after one attempt; only the good pin proceeds to the repeat.
        for n in range(1, 3 if run is old else 2):
            label = f'full-{n}'
            run.gates(label, row)
            full[run, n] = run.export(label, *row, **(dict(status=1, first=ALIAS_ERROR,
                contains=(CASE_ERROR, 'cases.unaryRuntime: 10 errors in empty disjunction:', UNARY_ERROR))
                if run is new else {}))
    for i in (4, 7):
        check(files[old][i].read_bytes() == files[new][i].read_bytes(), 'CLI import bytes differ')
    err = (new.cwd / 'full-1.err').read_bytes()
    summary = b'\n'.join(line for line in err.splitlines() if DIAGNOSTICS.match(line)) + b'\n'
    (new.cwd / 'full-1.diagnostic-headings').write_bytes(summary)
    check(sha(summary) == '3beaa56104bc5f672151a71a9d2f99d7f050954ef5c5ad93c99cc214506eddc2',
          'diagnostic headings drifted from #517')
    baseline = full[old, 1]
    check(baseline == full[old, 2], 'pinned raw exports differ')
    normalized = old.norm('full-1', baseline)
    check(normalized == old.norm('full-2', full[old, 2]), 'pinned normalized exports differ')
    check(normalized == (BUNDLE / SELECTOR).with_suffix('.json').read_bytes(), 'reviewed fixture bytes differ')

    # These are projections/owner controls, not whole-policy success on the candidate.
    alias = old.export('original-aliases', *files[old], '-e', 'aliases')
    new.export('original-aliases', *files[new], '-e', 'aliases', status=1, first='aliases.length: field not allowed:')
    unary_select = old.export('original-select', *files[old], '-e', UNARY_EXPR)
    for run in (old, new):
        data = run.export('unary-data-meet', SRC / 'schema.cue', UNARY, '-e', UNARY_EXPR + ' & #LoweringExpression')
        check(data == unary_select, 'native select does not match original schema bytes')
    language_controls(root, old, new, unary_select)

    unclosed, closed = alias_fragments(files[old][1].read_bytes())
    staged = root / 'lowering-fragments.cue'
    staged.write_bytes(closed)
    open_control = root / 'bare-projection.cue'
    open_control.write_bytes(unclosed)
    extra = root / 'extra-alias.cue'
    extra.write_text('package bootstrap\n#InstructionLowering & {aliases: unknown: "unaryRuntime"}\n')
    want_alias = old.norm('original-aliases', alias)
    for run in (old, new):
        row = files[run]
        changed = row[:1] + (staged,) + row[2:]
        run.gates('scratch-full', changed)
        if run is old:
            patched = run.export('scratch-full', *changed)
            check(patched != baseline and run.norm('scratch-full', patched) == normalized,
                  'scratch pinned bytes: expected only raw order difference')
        else:
            run.export('scratch-full', *changed, status=1, first=CASE_ERROR, contains=(UNARY_ERROR,))
            check(b'aliases.' not in (run.cwd / 'scratch-full.err').read_bytes(), 'alias diagnostics remain')
            run.export('scratch-select', *changed, '-e', UNARY_EXPR, status=1, contains=(UNARY_ERROR,))
        got = run.export('scratch-aliases', *changed, '-e', 'aliases')
        check(got != alias and run.norm('scratch-aliases', got) == want_alias,
              'scratch aliases: expected only raw order difference')
        run.export('scratch-extra-alias', *changed[:-1], extra, '-e', 'aliases', status=1,
                   first='aliases.unknown: field not allowed:')
        raw = (row[0], row[1], row[12], row[11], row[9])
        for label, suffix, want in (('preferred', '', 'right'), ('override', ' & ' + OVERRIDE, 'left')):
            group = run.export('raw-group-' + label, *raw, '-e', '#InstructionOperandCases' + suffix)
            check(json.loads(group)['cases']['sum']['args'][1]['value']['value']['field'] == want, 'raw override lost')
        run.export('selected-data-conflict', CANONICAL, '-e', 'cases.sum.args[1].value.value.field & "left"',
                   status=1, contains=('conflicting values "right" and "left"',))
        for name, diagnostic in (
            ('lowering-operation', 'conflicting values "bind" and "raw"'),
            ('lowering-path', 'out of bound =~'),
            ('lowering-identifier-styles', 'upperFirst: conflicting values false and true:'),
            ('lowering-identifier-style-type', 'mismatched types string and bool'),
        ):
            run.export('negative-' + name, SRC / 'schema.cue', SRC / 'scanner-schema.cue', SRC / 'ast-schema.cue',
                       SRC / f'tests/invalid/{name}.cue', status=1, contains=(diagnostic,))

    loose = new.export('bare-projection-extra-alias', files[new][0], open_control, *files[new][2:-1], extra,
                       '-e', 'aliases')
    check(json.loads(loose)['unknown'] == 'unaryRuntime', 'uncapped projection counterexample drifted')
    for label in ('preferred', 'override'):
        name = f'raw-group-{label}.out'
        check((old.cwd / name).read_bytes() == (new.cwd / name).read_bytes(), f'{name}: raw bytes differ')
    default = old.export('full-default-reference', *files[old][:-1], SRC / 'lowering.cue')
    for label, before, after in (
        ('full', default, baseline),
        ('group', (old.cwd / 'raw-group-preferred.out').read_bytes(), (old.cwd / 'raw-group-override.out').read_bytes()),
    ):
        expected = json.loads(before)
        expected['cases']['sum']['args'][1]['value']['value']['field'] = 'left'
        check(expected == json.loads(after), f'{label}: left-twice changed more than sum RHS')
    print(f'Pinned raw {len(baseline)} bytes {sha(baseline)}; sorted {len(normalized)} bytes {sha(normalized)}')
    print(f'Closed alias projection: sorted {len(want_alias)} bytes {sha(want_alias)}; no full candidate output')


def with_operand(row, index, value):
    return row[:index] + (value,) + row[index + 1:]


def orders(row):
    return (('bundle', row), ('reverse', row[::-1]))


def closed_cases(fragment):
    _, bridge = alias_fragments(fragment)
    bridge = replace_once(bridge, b'\tcases: {\n\t\t#InstructionOperandCases.cases\n', b'\tcases: close({\n')
    for name in (b'sum', b'less', b'lessEqual', b'greater', b'greaterEqual', b'notEqual', b'remainder', b'unify'):
        slots = re.findall(rb'\t\t' + name + rb': +_\n', bridge)
        check(len(slots) == 1, f'expected one Group slot: {name!r}')
        bridge = replace_once(bridge, slots[0], b'\t\t' + name + b': #InstructionOperandCases.cases.' + name + b'\n')
    bridge = replace_once(bridge, b'\t\tlistSlice:        _\n\t}\n}', b'\t\tlistSlice:        _\n\t})\n}')
    check(sha(bridge) == '74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27',
          'closed cases fragment drift')
    return bridge


def stage_instruction_meet(output, source, imports, unary, selector, inputs):
    check(selector in SELECTOR_HASHES, f'unsupported instruction selector: {selector}')
    # Same order as the raw export; imports are checked as CUE bytes, not JSON.
    reviewed = (
        (source / 'schema.cue', '3dd6b4f094e11f59a5a9e50ab9f44b78218722e4877eb555357d4a9821728ade'),
        (source / 'lowering-fragments.cue', '73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228'),
        (unary, 'c4dc4c29bb9d4fa8a97e42124a00b72e21c53f22d1733828bdbba32c73e2bec9'),
        (source / 'instruction-module.cue', '4efe9c003157240c59baf55f4eb9ff5fdff619ddae7ddea26b7e6ffc0f80bb48'),
        (imports / 'instruction-module-text.cue', '830ae4e41277291889d516266bb86bd05f1692e442b7772ed0978ef7d83014cc'),
        (source / 'instruction-module-first.cue', '0b9256fb069d867d65d6d7a7c1825110c22e0d80be15465ad97dc1790a64038f'),
        (source / 'instruction-module-step.cue', 'd837cfdad35cddf130233f51844c3014f7a2ceff1d240a35ab1334be658a5f2d'),
        (imports / 'instruction-binary-tables.cue', 'b9f386f49a1c1ad1070adc9d6f0f2f9de6d6713106ebecdd826236e1177f1993'),
        (source / 'instruction-core-cases.cue', '49a4cbc4d9af15654969fa2288c9d847b35fa8856742b8156b4a98b4f3886a7b'),
        (source / 'instruction-operand-cases.cue', '913a26c4ab930e0465af6dfde34415f3da811778a3d2ed26009d8a3b5c0d21b7'),
        (source / 'instruction-binary-runtime.cue', '2a48e9963ecbeeaf9475f2357533c9414fc6fc0f5543ff43a9e96b464e866f82'),
        (source / 'instruction-right-operand.cue', '9e974e43fb310e89de1f17db11f2cc7ae0078e0390e8a3aa7d7b2478d26d2154'),
        (source / 'instruction-right-field.cue', 'a47ea153b1921368e900235365210df4fdee0564f2ee1bee2beb8a7a01bd4a6b'),
        (source / selector, SELECTOR_HASHES[selector]),
    )
    check(tuple(inputs) == tuple(path for path, _ in reviewed), 'unexpected ordered raw instruction tuple')
    originals = [path.read_bytes() for path, _ in reviewed]
    for (path, digest), data in zip(reviewed, originals, strict=True):
        check(sha(data) == digest, f'reviewed instruction operand drift: {path}')
    patched = closed_cases(originals[1])
    with output.open('xb') as staged:
        staged.write(patched)


def cases_negatives(run, row):
    def full_rejection(label, changed, diagnostic):
        # All positive gates still run in their original order. Only the full
        # operand list is reversed, with deliberately absent operands removed.
        for order, inputs in orders(tuple(p for p in changed if p is not None)):
            attempt = f'{label}-{order}'
            run.gates(attempt, changed)
            run.export(attempt, *inputs, status=1, contains=(diagnostic,))

    for label, constraint, diagnostic in (
        ('extra-case', 'cases: unknown: {op: "text", value: "unused"}', 'cases.unknown: field not allowed:'),
        ('extra-alias', 'aliases: unknown: "unaryRuntime"', 'aliases.unknown: field not allowed:'),
        ('extra-sum-field', 'cases: sum: unknown: true', 'cases.sum.unknown: field not allowed:'),
        ('wrong-sum-type', 'cases: sum: args: [_, {value: value: field: 42}]',
         'cases.sum.args.1.value.value.field: conflicting values 42 and string (mismatched types int and string):'),
        ('wrong-int-type', 'cases: int: value: value: 42',
         'cases.int.value.value: conflicting values "runtime::Value::Int" and 42 (mismatched types string and int):'),
    ):
        context = run.cwd / f'{label}.cue'
        context.write_text('package bootstrap\n#InstructionLowering & {' + constraint + '}\n')
        full_rejection(label, row[:-1] + (context,), diagnostic)

    # The Core gate uses its dedicated oracle, not the live raw Core file.
    # There is no separate gate for the native Unary JSON in this route.
    full_rejection('missing-core', with_operand(row, 8, None), 'cases.null: incomplete value')
    full_rejection('missing-unary', with_operand(row, 2, None), 'cases.unaryRuntime: incomplete value')
    for label, index, diagnostic in (
        ('int', 8, 'cases.int: incomplete value'),
        ('sum', 9, '#InstructionOperandCases.cases.sum.path: incomplete value string:'),
    ):
        path = run.cwd / f'missing-slot-{label}.cue'
        data, n = re.subn(rb'^\t\t' + label.encode() + rb': .*\n', b'', row[index].read_bytes(), flags=re.M)
        check(n == 1, f'expected one owner line: {label}')
        path.write_bytes(data)
        variant = with_operand(row, index, path)
        if label == 'int':
            full_rejection('missing-slot-int', variant, diagnostic)
        else:
            run.gates('missing-slot-sum', variant, reject=('OperandCases', diagnostic))

    # Actual absent operands, not substitution with selected data. Stop at
    # the first failing provider gate, with no full-export-started marker.
    for index, gate, field in (
        (3, 'InstructionModule', 'module.0.op'), (4, 'InstructionModuleText', 'footer'),
        (5, 'InstructionModuleFirst', 'op'), (6, 'InstructionModuleStep', 'op'),
        (7, 'BinaryTables', 'aliases.difference'),
        (9, 'OperandCases', 'cases.sum.path'), (10, 'BinaryRuntime', 'op'),
        (11, 'RightOperand', 'op'), (12, 'RightField', 'field'),
    ):
        definition = gate if gate.startswith('Instruction') else 'Instruction' + gate
        run.gates('missing-' + row[index].stem, with_operand(row, index, None),
                  reject=(gate, f'#{definition}.{field}: incomplete value string:'))


def cases_main():
    root = Path(tempfile.mkdtemp(prefix='instruction-cases.'))
    print(f'Receipts: {root}', flush=True)
    reviewed, candidate = Replay(root, 'reviewed', OLD), Replay(root, 'candidate', NEW)
    rows = {}
    for run, version in ((reviewed, b'v0.16.1'), (candidate, b'v0.18.0')):
        check(b'CUE language version ' + version in run.call('version', 'version'), 'wrong CLI language version')
        rows[run] = run.tuple(SRC)
        record_tuple(run, rows[run])
    for i in (4, 7):
        check(rows[reviewed][i].read_bytes() == rows[candidate][i].read_bytes(), 'CLI import bytes differ')
    selections, staged_rows = {}, {}
    for context, selector in (('twice', SELECTOR), ('natural', 'lowering.cue'), ('reverse-selector', REVERSE_SELECTOR)):
        references = {}
        for run in (reviewed, candidate):
            row = (*rows[run][:-1], SRC / selector)
            record_tuple(run, row, context)
            full = row
            if run is candidate:
                staged = root / f'{context}-meet.cue'
                stage_instruction_meet(staged, SRC, run.cwd, UNARY, selector, row)
                full = staged_rows[context] = with_operand(row, 1, staged)
                record_tuple(run, full, context + '-staged')
            for order, args in orders(full):
                label = f'{context}-{order}'
                # The bundle's gates still use the unchanged bridge.
                run.gates(label, row)
                got = run.norm(label, run.export(label, *args))
                if run is reviewed:
                    references[order] = got
                else:
                    check(got == references[order], f'{label}: normalized full bytes differ from fresh reviewed export')
        agreed = references['bundle']
        check(agreed == references['reverse'], f'{context}: normalized bytes differ by order')
        if selector in OVERRIDE_SELECTORS:
            check(agreed == (BUNDLE / selector).with_suffix('.json').read_bytes(), 'reviewed fixture bytes differ')
        print(f'{context}: {len(agreed)} normalized bytes {sha(agreed)} (both orders)')
        selections[context] = json.loads((candidate.cwd / f'{context}-bundle.sorted.json').read_bytes())

    for context, wanted in (('natural', 'right'), ('twice', 'left')):
        policy = selections[context]
        check(len(policy['cases']) == 26 and len(policy['aliases']) == 21, f'{context}: slot inventory changed')
        check(policy['cases']['sum']['args'][1]['value']['value'].pop('field') == wanted, 'live sum RHS lost')
    check(selections['natural'] == selections['twice'], 'selector changed more than the sum RHS field')
    cases_negatives(candidate, staged_rows['natural'])
    print('Closed cases: candidate parity and negative controls verified')


if __name__ == '__main__':
    if sys.argv[1:] == ['--cases']:
        cases_main()
    elif sys.argv[1:2] == ['--stage-instruction-meet']:
        check(len(sys.argv) == 21, 'expected output, source, imports, Unary, selector and 14 instruction operands')
        output, source, imports, unary = map(Path, sys.argv[2:6])
        selector = sys.argv[6]
        check(selector in OVERRIDE_SELECTORS, f'unsupported bundle instruction selector: {selector}')
        stage_instruction_meet(output, source, imports, unary, selector, map(Path, sys.argv[7:]))
    else:
        check(len(sys.argv) == 1, 'usage: instruction-closedness-probe.py [--cases]')
        main()
