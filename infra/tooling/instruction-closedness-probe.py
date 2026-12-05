#!/usr/bin/env python3
"""Replay the #517 instruction row and diagnose its first blocker; no builds."""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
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

    def gates(self, label, files):
        schema, fragment, _, module, text, first, step, binary, _, group, runtime, operand, right, _ = files
        for helper in ('InstructionModuleText', 'InstructionModuleFirst', 'InstructionModuleStep',
                       'InstructionModule'):
            self.call(f'{label}-gate-{helper}', 'export', MODULE_SCHEMA, module, text, first, step,
                      '-e', '#' + helper)
        self.call(f'{label}-gate-Core', 'export', *CORE_GATE)
        for helper, providers in (
            ('RightField', (right,)), ('RightOperand', (right, operand)),
            ('OperandCases', (right, operand, group)), ('BinaryTables', (binary,)),
            ('BinaryRuntime', (right, operand, group, binary, runtime)),
        ):
            self.call(f'{label}-gate-{helper}', 'export', schema, fragment, *providers,
                      '-e', '#Instruction' + helper)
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


def main():
    root = Path(tempfile.mkdtemp(prefix='instruction-closedness.'))
    print(f'Receipts: {root}', flush=True)
    old, new = Replay(root, 'old', OLD), Replay(root, 'new', NEW)
    workspace = Path(__file__).resolve().parents[2] / 'bootstrap'
    files, full = {}, {}
    for run, version in ((old, b'v0.16.1'), (new, b'v0.18.0')):
        check(b'CUE language version ' + version in run.call('version', 'version'), 'wrong CLI language version')
        row = files[run] = run.tuple(SRC)
        for operand in row:
            if operand.is_relative_to(SRC):
                check(operand.read_bytes() == (workspace / operand.relative_to(SRC)).read_bytes(),
                      f'workspace source drift: {operand.name}')
        (run.cwd / 'tuple.sha256').write_text(''.join(f'{sha(f.read_bytes())}  {f}\n' for f in row))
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

    unclosed = replace_once(files[old][1].read_bytes(), b'\t\t#InstructionBinaryTables.aliases\n',
                            b'\t\tfor key, value in #InstructionBinaryTables.aliases {"\\(key)": value}\n')
    closed = replace_once(unclosed, b'#LoweringPolicy & {\n\taliases: {', b'#LoweringPolicy & {\n\taliases: close({')
    closed = replace_once(closed, b'\n\t}\n\tmodule: #InstructionModule.module',
                          b'\n\t})\n\tmodule: #InstructionModule.module')
    check(sha(closed) == 'bc55811198e6bd2be221c5b2e4d9a1b63d4f90a8c7dd18bfe8b6a9f0497c3f93', 'scratch fragment drift')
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


if __name__ == '__main__':
    main()
