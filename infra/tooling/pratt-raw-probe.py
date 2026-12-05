"""Opt-in raw Pratt meet: source staging for #401 and standalone #505 proof."""

import hashlib
import json
import os
from pathlib import Path
import re
import resource
import subprocess
import sys
import tempfile
import time

STORE = Path('/nix/store')
REVIEWED = STORE / '88cwgh5vsv8flyfwlps6bl3ks8b68l08-source'
PINS = {
    'reviewed': STORE / 'nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue',
    'candidate': STORE / '23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue',
}
JQ = STORE / '5gzyrb8fdgqcj9qyg0dhz5c20m0k4b78-jq-1.8.2-bin/bin/jq'
CODEGEN = STORE / 'pmpl5hn9mplar0rks8vklksg20rcwdl6-cuestacean-native-pratt-codegen-0.1.0/bin/bootstrap-pratt-codegen'
RUSTFMT = STORE / 'sc3a1dfya07rzi4pikr488y8y1aifygl-rustfmt-1.95.0/bin/rustfmt'

HEADER = 'package bootstrap\n\n'
SCHEMA = 'schema.cue'
BRIDGE = 'pratt-lowering-fragments.cue'
SELECTORS = {
    'canonical': 'pratt-lowering.cue',
    'no-increment': 'tests/valid/pratt-lowering-no-increment.cue',
}
BODY, ADD, TABLES = OWNERS = (
    'pratt-lowering-body.cue', 'pratt-add-policy.cue', 'pratt-lowering-tables.cue',
)
PROGRAM = (
    SCHEMA, 'pratt-fragments.cue', 'pratt.cue',
    'pratt-index-minimum-input.cue', 'pratt-slice-minimum-input.cue',
)
TABLE_CASES = {'parseMinimum', 'selectorAction'}
LIMIT = 64 * 1024
# Whole-document eval prints recursive incomplete schemas. This is a scratch
# output cap, not a change to the CUE evaluator or to any provider/JSON bound.
EVAL_LIMIT = 8 * 1024 * 1024

# Raw stdout from untouched reviewed CUE, and jq -S bytes from the reviewed
# published native canonical DATA / raw override respectively. Hashes only.
POLICY_RECEIPTS = {
    'canonical': (
        '560b39a02306496e5713efeb15a19e1df7d55f9d75776408a1daf75d165fad92',
        '39f72b603872cd912340738540edddaea7af240077fef8f0433a45907d22adf4',
    ),
    'no-increment': (
        '9a5340ea9a8a6fc2604a71d10f82aa60b54bbf344ae48450d8da8f45886ad3ae',
        '38ce0aa58e2293a956e00d5a5c666900aea820cfff41dc3635ef132941aa3c55',
    ),
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def bounded_read(stream, limit=LIMIT):
    data = stream.read(limit + 1)
    check(len(data) <= limit, f'{limit}-byte input/output cap exceeded')
    return data


def read(path):
    with path.open('rb') as stream:
        return bounded_read(stream)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def replace_once(text, old, new):
    check(text.count(old) == 1, f'projection anchor changed: {old!r}')
    return text.replace(old, new, 1)


def package_body(text):
    check(text.startswith(HEADER), 'unexpected package header')
    return text[len(HEADER):]


def slot_list(text):
    names = re.findall(r'(\w+|"\w+"):\s+_', text)
    residue = re.sub(r'(\w+|"\w+"):\s+_', '', text)
    check(not residue.replace(',', '').strip(), 'expected only underscore slot declarations')
    names = tuple(name.strip('"') for name in names)
    check(len(names) == len(set(names)), 'duplicate slot')
    return names


def block(text, label, indent):
    pattern = rf'^{indent}{label}: {{\n(.*?)^{indent}}}$'
    matches = re.findall(pattern, text, re.M | re.S)
    check(len(matches) == 1, f'expected exactly one {label} block')
    return matches[0]


class Projection:
    def __init__(self, source, slots):
        self.source = source
        self.slots = package_body(slots)
        self.cases = slot_list(block(slots, '#ProbeCaseSlots', ''))
        self.aliases = slot_list(block(slots, '#ProbeAliasSlots', ''))
        for name, labels, count in (('cases', self.cases, 40), ('aliases', self.aliases, 7)):
            check(len(labels) == count and labels == slot_list(block(source[BRIDGE], name, '\t')),
                  f'{name}: slot declarations differ from reviewed bridge')
        self.body_cases = tuple(key for key in self.cases if key not in TABLE_CASES | {'add'})
        original_body_keys = re.findall(r'^\t\t(\w+|"\w+"): ', source[BODY], re.M)
        check(tuple(key.strip('"') for key in original_body_keys) == self.body_cases,
              'body projection does not exactly cover the private body in order')

    def render(self, selector, *, missing=None, omit=None, mutated=None, context=None):
        # Keep the original lexical scopes. The only discarded root embedding
        # is replaced by explicit projections from each owned body slot.
        owners = self.source | (mutated or {})
        fragments = [self.slots]
        operands = ['#ProbeBridge']
        if omit != BODY:
            body = replace_once(package_body(owners[BODY]), '\n#PrattLoweringBody\n', '')
            fields = ''.join(
                f'\t\t"{key}": #PrattLoweringBody.cases["{key}"]\n'
                for key in self.body_cases if missing != ('cases', key)
            )
            fragments.extend((body, 'let RawBody = {\n'
                              '\tformatVersion: #PrattLoweringBody.formatVersion\n'
                              f'\tcases: {{\n{fields}\t}}\n}}\n'))
            operands.append('RawBody')
        if omit != ADD and missing != ('cases', 'add'):
            fragments.append('let RawAdd = ' + package_body(owners[ADD]))
            operands.append('RawAdd')
        if omit != TABLES:
            tables = replace_once(package_body(owners[TABLES]), '\n{\n', '\nlet RawTables = {\n')
            if missing and missing[0] == 'aliases':
                key = missing[1]
                tables = replace_once(tables, 'for name, _ in MinimumCalls {',
                                      f'for name, _ in MinimumCalls if name != "{key}" {{')
            if missing and missing[0] == 'cases' and missing[1] in TABLE_CASES:
                key = missing[1]
                pattern = rf'^\t\t{key}: {{.*?^\t\t\]}}\n'
                spans = re.findall(pattern, tables, re.M | re.S)
                check(len(spans) == 1, f'expected exactly one table case {key}')
                tables = replace_once(tables, spans[0], '')
                if key == 'selectorAction':
                    # Its private dispatch table has no other consumer. Drop
                    # both so this tests missing DATA rather than an unused let.
                    calls = re.findall(r'^let SelectorCalls = .*\n', tables, re.M)
                    check(len(calls) == 1, 'expected exactly one SelectorCalls declaration')
                    tables = replace_once(tables, calls[0], '')
            fragments.append(tables)
            operands.append('RawTables')
        if context:
            operands.append(context)
        # Splice the explicit meet in place of the original root reference.
        # In particular the no-increment context is NOT re-authored here.
        root = replace_once(package_body(self.source[SELECTORS[selector]]),
                            '#PrattLowering', ' & '.join(operands))
        return HEADER + '\n'.join([*fragments, root])

    def stage(self, path, selector, **variant):
        data = self.render(selector, **variant).encode()
        check(len(data) <= LIMIT, 'staged source exceeds cap')
        path.write_bytes(data)
        return path


def stage_bundle(output, slots, *inputs):
    # Accept exactly the existing raw no-increment route, not selected DATA
    # or an arbitrary context. The unchanged schema remains a CUE operand.
    names = (SCHEMA, BRIDGE, SELECTORS['no-increment'], *OWNERS)
    paths = tuple(map(Path, inputs))
    check(len(paths) == len(names) and paths == tuple(paths[0].parent / name for name in names),
          'expected the ordered raw Pratt no-increment bundle inputs')
    source = {name: read(path).decode() for name, path in zip(names, paths, strict=True)}
    Projection(source, read(Path(slots)).decode()).stage(Path(output), 'no-increment')


class Run:
    def __init__(self, work):
        self.work = work
        self.deadline = time.monotonic() + 120
        for name in (*PINS, 'verifiers'):
            (work / name).mkdir()

    def tool(self, label, binary, *args, pin='verifiers', data=b'', status=0, diagnose=(), limit=LIMIT):
        remaining = min(8, self.deadline - time.monotonic())
        check(remaining > 0, '120-second replay budget exhausted')
        env = dict(HOME=str(self.work / pin), PATH='/nonexistent', CUE_REGISTRY='none',
                   LC_ALL='C', TZ='UTC')

        def child_limit():
            resource.setrlimit(resource.RLIMIT_FSIZE, (limit, limit))

        with tempfile.TemporaryFile(dir=self.work) as out, tempfile.TemporaryFile(dir=self.work) as err:
            result = subprocess.run((binary, *args), cwd=self.work, env=env, input=data,
                                    stdout=out, stderr=err, timeout=remaining,
                                    preexec_fn=child_limit, check=False)
            out.seek(0)
            err.seek(0)
            stdout, stderr = bounded_read(out, limit), bounded_read(err, limit)
        diagnostic = stderr.decode('utf-8', errors='replace')
        valid = (not stderr and bool(stdout)) if status == 0 else (
            not stdout and all(re.search(pattern, diagnostic, re.M) for pattern in diagnose)
        )
        check(result.returncode == status and valid,
              f'{label}: expected exit {status} / {diagnose}, got exit {result.returncode}, '
              f'{len(stdout)} stdout bytes; stderr:\n{diagnostic[:3500]}')
        return stdout

    def cue(self, pin, label, *files, action='export', **expect):
        opts = ('--out', 'json') if action == 'export' else ()
        return self.tool(f'{pin}/{label}', PINS[pin], action, *files, *opts, pin=pin,
                         limit=EVAL_LIMIT if action == 'eval' else LIMIT, **expect)

    def stage(self, projection, selector='canonical', **variant):
        return projection.stage(self.work / 'meet.cue', selector, **variant)

    def compiler(self, label, control, policy, **expect):
        self.work.joinpath('control.json').write_bytes(control)
        self.work.joinpath('policy.json').write_bytes(policy)
        return self.tool(label, CODEGEN, 'control.json', 'policy.json', **expect)


# Each valid-looking extra name is a conjunction, not an old-style root embed.
CLOSURE = {
    'unknown root': ('{typo: true}', r'^typo: field not allowed:$'),
    'unknown alias': ('{aliases: typo: "parseMinimum"}', r'^aliases\.typo: field not allowed:$'),
    'unknown case': ('{cases: typo: {op: "text", value: "valid shape"}}',
                     r'^cases\.typo(?:\.op)?: field not allowed:$'),
    'body expression field': ('{cases: "return": typo: true}', r'^cases\.return\.typo: field not allowed:$'),
    'add expression field': ('{cases: add: typo: true}', r'^cases\.add\.typo: field not allowed:$'),
    'table expression field': ('{cases: parseMinimum: typo: true}',
                               r'^cases\.parseMinimum\.typo: field not allowed:$'),
}
MINIMUM = '{op: "text", value: "_frame.minimum()"}'
MALFORMED = {
    'opcode': ({'op': 'unknownNativePrattOp'}, r'^cases\.minimum\.op: conflicting values .*unknownNativePrattOp',
               r'^invalid lowering policy JSON: unknown variant `unknownNativePrattOp`'),
    'shape': ({'op': 'text', 'value': True}, r'^cases\.minimum\.value: .*mismatched types bool and string',
              r'^invalid lowering policy JSON: invalid type: boolean `true`, expected a string'),
    'extra field': ({'op': 'text', 'value': '_frame.minimum()', 'typo': True},
                    r'^cases\.minimum\.typo: field not allowed:$',
                    r'^invalid lowering policy JSON: unknown field `typo`'),
    'unbound': ({'op': 'get', 'name': 'missingNativeBinding'}, None, r'^lowering: unknown binding$'),
}


def replay(run, root, projection, *, cue_only):
    schema = run.work / SCHEMA
    schema.write_bytes(read(REVIEWED / SCHEMA))

    def untouched(selector, owners=OWNERS):
        return (REVIEWED / SCHEMA, REVIEWED / BRIDGE, REVIEWED / SELECTORS[selector],
                *(REVIEWED / name for name in owners))

    raw = {selector: run.cue('reviewed', f'untouched {selector}', *untouched(selector))
           for selector in SELECTORS}
    for selector, expected in POLICY_RECEIPTS.items():
        run.cue('candidate', f'untouched {selector}', *untouched(selector), status=1,
                diagnose=(r'^aliases: field not allowed:$', r'^cases\.add\.field: field not allowed:$'))
        data = raw[selector]
        sorted_data = run.tool(f'normalize reviewed {selector}', JQ, '-S', '.', data=data)
        check((sha(data), sha(sorted_data)) == expected, f'{selector}: fixed reviewed receipt mismatch')

    program = {pin: run.cue(pin, 'unchanged Pratt PROGRAM', *(REVIEWED / f for f in PROGRAM))
               for pin in PINS}
    check(program['reviewed'] == program['candidate']
          and sha(program['reviewed']) == '54bce8cdbc940a0f0e71a001420525898e8307b1d91654d7fda08739e1b8311b',
          'unchanged Pratt PROGRAM bytes differ')
    body_text = projection.source[BODY]
    add_text = projection.source[ADD]
    swapped = replace_once(replace_once(add_text, 'add: *{op: "concat"', 'add: {op: "concat"'),
                           ' | {op: "lower"', ' | *{op: "lower"')
    known_arms = {'canonical': 'concat', 'no-increment': 'lower'}
    for pin in PINS:
        for selector, arm in known_arms.items():
            label = f'staged {selector}'
            staged = run.stage(projection, selector)
            data = run.cue(pin, label, schema, staged)
            check(data == raw[selector], f'{pin}/{label}: raw bytes differ from untouched reviewed export')
            check(data == run.cue(pin, f'{label} replay', schema, staged), f'{pin}/{label}: replay drift')
            policy = json.loads(data)
            check((policy['formatVersion'], len(policy['cases']), len(policy['aliases'])) == (1, 40, 7)
                  and policy['cases']['add']['op'] == arm
                  and policy['aliases']['parseIndex'] == 'parseMinimum', f'{pin}/{label}: wrong selection')
            if selector == 'no-increment':
                check(policy['cases']['add'] == {'op': 'lower', 'field': 'left'}, f'{pin}: wrong override arm')
            receipt = f'{pin}/{selector}: staged {sha(read(staged))}; {len(data)} JSON bytes {sha(data)}'
            if not cue_only:
                rust = run.compiler(f'{pin}/{label} compiler', program[pin], data)
                formatted = run.tool(f'{pin}/{label} rustfmt', RUSTFMT, '--edition', '2024', data=rust)
                golden = 'pratt.rs' if selector == 'canonical' else 'pratt-no-increment.rs'
                check(formatted == read(root / 'generated' / golden), f'{pin}/{label}: {golden} drift')
                receipt += f'; {golden} {sha(formatted)}'
            print(receipt)

        for label, arm, selector, mutation in (
            ('force nondefault lower', 'lower', 'no-increment', None),
            ('prefer lower (marks swapped)', None, 'no-increment', {ADD: swapped}),
            ('force nondefault concat (marks swapped)', 'concat', 'canonical', {ADD: swapped}),
        ):
            context = f'{{cases: add: op: "{arm}"}}' if arm else None
            staged = run.stage(projection, mutated=mutation, context=context)
            check(run.cue(pin, label, schema, staged) == raw[selector], f'{pin}/{label}: wrong bytes')

        # Compare new projection against independently edited, original raw
        # invocation, not just against another export of the staged composition.
        for owner, text, replacement in (
            (BODY, '_frame.set_binding_power(', '_frame.set_binding_power_probe('),
            (ADD, '_frame.binding_add(', '_frame.binding_add_probe('),
            (TABLES, '"parse_group"', '"parse_group_probe"'),
        ):
            changed = replace_once(projection.source[owner], text, replacement)
            owner_file = run.work / 'changed-owner.cue'
            owner_file.write_text(changed, encoding='utf-8')
            original = [owner_file if path == REVIEWED / owner else path for path in untouched('canonical')]
            expected = run.cue('reviewed', f'untouched layout with changed {owner}', *original)
            staged = run.stage(projection, mutated={owner: changed})
            check(expected != raw['canonical'] and run.cue(pin, owner, schema, staged) == expected,
                  f'{pin}/{owner}: owner effect differs from original route')

        for section, keys in (('cases', projection.cases), ('aliases', projection.aliases)):
            for key in keys:
                label = f'{section}.{key}'
                staged = run.stage(projection, missing=(section, key))
                run.cue(pin, f'missing {label}', schema, staged, status=1,
                        diagnose=(rf'^{re.escape(label)}: incomplete value ',))
                run.cue(pin, f'missing {label} is evaluable', schema, staged, action='eval')
        for owner, slot in ((BODY, 'cases.action'), (ADD, 'cases.add'), (TABLES, 'aliases.parseIndex')):
            staged = run.stage(projection, omit=owner)
            run.cue(pin, f'no {owner}', schema, staged, status=1,
                    diagnose=(rf'^{re.escape(slot)}: incomplete value ',))
            run.cue(pin, f'no {owner} is evaluable', schema, staged, action='eval')

        for label, (context, diagnostic) in CLOSURE.items():
            # Exercise malformed shape with the default and with the actual
            # no-increment context; strict closure cannot depend on the arm.
            for selector in SELECTORS:
                staged = run.stage(projection, selector, context=context)
                run.cue(pin, f'{selector}/{label}', schema, staged, status=1, diagnose=(diagnostic,))

        # These recursive branches can be reported as an enclosing empty
        # disjunction on the old pin. Pair each with a successful refinement at
        # the same path so a bad list length or wrong branch cannot pass.
        for label, positive, negative, reviewed_error, candidate_error in (
            ('closed body select map', '{cases: "return": cases: early: op: "text"}',
             '{cases: "return": cases: typo: {op: "text", value: "valid shape"}}',
             r'^cases\.return: 9 errors in empty disjunction:$', r'^cases\.return\.cases: field not allowed:$'),
            ('nested table expression field',
             '{cases: parseMinimum: parts: [_, {cases: parseGroup: op: "text"}, _, _, _]}',
             '{cases: parseMinimum: parts: [_, {cases: parseGroup: typo: true}, _, _, _]}',
             r'^cases\.parseMinimum: 9 errors in empty disjunction:$',
             r'^cases\.parseMinimum\.parts\.1\.cases: field not allowed:$'),
        ):
            staged = run.stage(projection, context=positive)
            # An explicit table-key constraint can change field order in the
            # positive control. No such normalization is used for either policy.
            allowed = run.cue(pin, f'{label} allowed path', schema, staged)
            check(json.loads(allowed) == json.loads(raw['canonical']),
                  f'{pin}/{label}: valid refinement changes canonical value')
            staged = run.stage(projection, context=negative)
            diagnostic = reviewed_error if pin == 'reviewed' else candidate_error
            run.cue(pin, label, schema, staged, status=1, diagnose=(diagnostic,))

        # Deliberately test the compiler independently of the CUE gate. The
        # malformed JSON is a terminal consumer fixture, never a CUE operand.
        for label, (value, schema_error, typed_error) in MALFORMED.items():
            changed = replace_once(body_text, MINIMUM, json.dumps(value))
            staged = run.stage(projection, mutated={BODY: changed})
            typed_wire = json.loads(raw['canonical'])
            typed_wire['cases']['minimum'] = value
            if schema_error:
                run.cue(pin, f'schema/{label}', schema, staged, status=1, diagnose=(schema_error,))
                typed = json.dumps(typed_wire).encode()
            else:
                typed = run.cue(pin, f'schema/{label}', schema, staged)
                check(json.loads(typed) == typed_wire, f'{pin}/{label}: unexpected schema output')
            if not cue_only:
                run.compiler(f'{pin}/typed/{label}', program[pin], typed, status=2, diagnose=(typed_error,))
        controls = 'schema' if cue_only else 'schema/typed'
        print(f'{pin}: live precedence/owners, 47 missing slots + 3 owners, and {controls} controls passed')


def main():
    args = sys.argv[1:]
    if args[:1] == ['--stage-no-increment']:
        check(len(args) == 9, 'expected output, slot schema, and six ordered raw CUE inputs')
        stage_bundle(*args[1:])
        return
    check(not args or args == ['--cue-only'], 'run from the workspace root, optionally with --cue-only')
    cue_only = bool(args)
    root = Path.cwd() / 'bootstrap'
    for tool in (*PINS.values(), JQ, *(() if cue_only else (CODEGEN, RUSTFMT))):
        check(tool.is_file() and os.access(tool, os.R_OK | os.X_OK), f'missing pinned tool: {tool}')
    source = {}
    for name in dict.fromkeys((BRIDGE, *SELECTORS.values(), *OWNERS, *PROGRAM)):
        data = read(REVIEWED / name)
        check(data == read(root / name), f'checkout differs from reviewed source: {name}')
        source[name] = data.decode()
    slots = read(Path(__file__).with_suffix('') / 'slots.cue').decode()
    with tempfile.TemporaryDirectory(prefix='pratt-raw-probe.', dir='/tmp') as work:
        replay(Run(Path(work)), root, Projection(source, slots), cue_only=cue_only)
    if cue_only:
        print('Raw Pratt CUE controls passed; compiler and typed controls not run.')
    else:
        print('Raw Pratt proof passed; production was not changed or rebuilt.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        sys.exit(f'raw Pratt probe failed: {exc}')
