"""#401 decimal replay and opt-in bundle stager; no build or fallback."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

STORE = Path('/nix/store')
SOURCE = STORE / '88cwgh5vsv8flyfwlps6bl3ks8b68l08-source'
BUNDLE = STORE / 'h42ijq275fl447i8h7aml2fpz3rhcnw6-cuestacean-bootstrap-json'
OLD = STORE / 'nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue'
NEW = STORE / '23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue'
JQ = STORE / '5gzyrb8fdgqcj9qyg0dhz5c20m0k4b78-jq-1.8.2-bin/bin/jq'
SCHEMA, FRAGMENTS, DECIMAL, INTEGER = (
    SOURCE / f'{name}.cue'
    for name in ('scanner-schema', 'decimal-fragments', 'decimal', 'integer-literal')
)
RAW = {
    DECIMAL: '26d340945eb07a739f7abc0d94546ee14e7960cbe72f141424a864b93298a4a4',
    INTEGER: '3258c5666bb6d87cbdf4eb0a420d40202ab249371fa381f036a80a7a72a1418e',
}
REVIEWED_SOURCES = {
    SCHEMA.name: '0c6778a4d2433bb755af0bf9ce14157cb6090ecfe7ba0c1b776bbd0f8a005f62',
    FRAGMENTS.name: '0c686c202c1496ac590bf2fe1761cbe05d13eccf075c32a85d5b4836fffbf0d8',
    DECIMAL.name: 'b142e1939c5267c85ab6d4406a30cedb6f174af191e63e8bce57a81396cd2b12',
    INTEGER.name: '560a2842e44b529ad917fd34bcd75e050d280ca460cd452fe2c6c0ebab351707',
}
PINS = (OLD, NEW)
VERSIONS = ('v0.16.1', 'v0.17.0', 'v0.18.0', None)
PHASES = ('export', 'eval', 'vet')
FIRST = '#DecimalSpellingScanner.body.0: 8 errors in empty disjunction:'
SIGN_ELSE = '#DecimalSpellingScanner.body.0.else: field not allowed:'
SIGN = '#DecimalSign: [{op: "if"'
INNER = 'then: [{op: "advance"}, {\n\t\top: "if"'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def replace_once(text, old, new):
    require(text.count(old) == 1, f'scratch edit anchor changed: {old!r}')
    return text.replace(old, new, 1)


def type_sign(text):
    return replace_once(text, SIGN, SIGN.replace('[{', '[#ScanIf & {'))


def type_inner(text):
    return replace_once(text, INNER, INNER.replace('}, {', '}, #ScanIf & {'))


def stage_meet(output, source, fixture, inputs):
    require(fixture in (DECIMAL.stem, INTEGER.stem), f'unsupported scanner fixture: {fixture}')
    names = (SCHEMA.name, FRAGMENTS.name, f'{fixture}.cue')
    require(tuple(inputs) == tuple(source / name for name in names), 'unexpected ordered scanner tuple')
    originals = [path.read_bytes() for path in inputs]
    for name, data in zip(names, originals, strict=True):
        require(sha256(data).hexdigest() == REVIEWED_SOURCES[name], f'reviewed source drift: {name}')
    # Add the schema at the statement owners, before their definitions close.
    repaired = type_inner(type_sign(originals[1].decode('utf-8')))
    with output.open('xb') as staged:
        staged.write(repaired.encode('utf-8'))


def check_stage_guards(work):
    output = work / 'unexpected.cue'

    def rejects(source, fixture, inputs, reason):
        try:
            stage_meet(output, source, fixture, inputs)
        except ValueError as exc:
            require(str(exc) == reason and not output.exists(), exc)
        else:
            raise ValueError('scanner stager accepted a changed tuple')

    rejects(SOURCE, 'decimal', (FRAGMENTS, SCHEMA, DECIMAL), 'unexpected ordered scanner tuple')
    rejects(SOURCE, 'decimal', (SCHEMA, FRAGMENTS, DECIMAL, INTEGER), 'unexpected ordered scanner tuple')
    rejects(SOURCE, 'integer-literal', (SCHEMA, FRAGMENTS, DECIMAL), 'unexpected ordered scanner tuple')
    rejects(SOURCE, 'identifier', (SCHEMA, FRAGMENTS, DECIMAL), 'unsupported scanner fixture: identifier')
    source = work / 'drift'
    source.mkdir()
    for selector in (DECIMAL, INTEGER):
        originals = (SCHEMA, FRAGMENTS, selector)
        inputs = tuple(source / path.name for path in originals)
        for changed in originals:
            for path, staged in zip(originals, inputs, strict=True):
                staged.write_bytes(path.read_bytes() + (b'\n' if path == changed else b''))
            rejects(source, selector.stem, inputs, f'reviewed source drift: {changed.name}')
    print('Bundle stager rejects changed input order, membership, selector and source bytes')


def replay(work):
    for name in ('old', 'new'):
        (work / name).mkdir()

    def run(pin, files=(), verb='export', version=None):
        env = {
            'HOME': str(work / ('old' if pin == OLD else 'new')), 'PATH': '/nonexistent',
            'CUE_REGISTRY': 'none', 'LC_ALL': 'C', 'TZ': 'UTC',
        }
        flags = [] if version is None else ['--language-version', version]
        mode = {'export': ['--out', 'json'], 'eval': [], 'vet': ['-c=false'], 'version': []}
        return subprocess.run([pin, verb, *flags, *files, *mode[verb]], cwd=work, env=env,
                              capture_output=True, timeout=15, check=False)

    def good(proc, expected=None):
        require(proc.returncode == 0 and not proc.stderr, (proc.args, proc.stderr[:512]))
        if expected is not None:
            require(proc.stdout == expected, (proc.args, 'stdout bytes differ'))
        return proc.stdout

    def bad(proc, first, *lines):
        stderr = proc.stderr.decode().splitlines()
        require(proc.returncode == 1 and not proc.stdout and stderr and stderr[0] == first
                and all(line in stderr for line in lines),
                (proc.args, proc.returncode, len(proc.stdout), stderr[:3], first, lines))
        return proc.stderr

    def rejects(pin, files, first, *lines, version=None):
        errors = [bad(run(pin, files, verb, version), first, *lines) for verb in PHASES]
        require(errors[0] == errors[1] == errors[2], (files, 'diagnostics differ by phase'))

    def stage(name, source):
        path = work / f'{name}.cue'
        path.write_text(source, encoding='utf-8')
        return path.name

    for pin, executable, language in ((OLD, '(devel)', 'v0.16.1'), (NEW, 'v0.18.0', 'v0.18.0')):
        version = good(run(pin, verb='version')).splitlines()
        require(version[0] == f'cue version {executable}'.encode(), version)
        require(f'CUE language version {language}'.encode() in version, version)
        require(b'Go version go1.26.10' in version, version)

    # Unchanged, whole-input replay. The bundle is only a comparison oracle.
    baseline = {}
    for selector in RAW:
        files = (SCHEMA, FRAGMENTS, selector)
        raw = baseline[selector] = good(run(OLD, files))
        good(run(OLD, files, 'eval'))
        good(run(OLD, files, 'vet'), b'')
        require(sha256(raw).hexdigest() == RAW[selector], (selector, 'raw hash mismatch'))
        sorted_json = good(subprocess.run([JQ, '-S', '.'], input=raw, capture_output=True,
                                          env={'LC_ALL': 'C'}, timeout=15, check=False))
        require(sorted_json == (BUNDLE / f'{selector.stem}.json').read_bytes(), selector)
        for ver in VERSIONS:
            rejects(NEW, files, FIRST, SIGN_ELSE,
                    '#IntegerSpellingScanner.body.0.else: field not allowed:', version=ver)
        print(f'{selector.stem}: {len(raw)} raw bytes, {sha256(raw).hexdigest()}; '
              f'bundle SHA-256 {sha256(sorted_json).hexdigest()}; candidate evaluation rejects')

    original = FRAGMENTS.read_text(encoding='utf-8')
    decimal_def, = [line for line in original.splitlines(keepends=True)
                    if line.startswith('#DecimalSpellingScanner:')]
    integer_only = stage('integer-only', replace_once(original, decimal_def, ''))
    good(run(OLD, (SCHEMA, integer_only, INTEGER)), baseline[INTEGER])
    for selector in (INTEGER, stage('neutral', 'package bootstrap\ncontrol: 1\n')):
        rejects(NEW, (SCHEMA, integer_only, selector),
                '#IntegerSpellingScanner.body.0: 8 errors in empty disjunction:',
                '#IntegerSpellingScanner.body.0.else: field not allowed:')

    def json_bytes(obj):
        return (json.dumps(obj, indent=4) + '\n').encode()

    # Same binary/fallback flag but contrasting language gate at the Pratt root.
    pratt = stage('pratt', '#Body: {a: 1}\n#Body\n{b: 2}\n')
    pratt_json = json_bytes({'a': 1, 'b': 2})
    good(run(OLD, (pratt,)), pratt_json)
    for ver in VERSIONS:
        if ver in ('v0.16.1', 'v0.17.0'):
            good(run(NEW, (pratt,), version=ver), pratt_json)
        else:
            bad(run(NEW, (pratt,), version=ver), 'b: field not allowed:')

    field_error = 'out.0.else: field not allowed:'
    prefix = '#Fragment: [{op: "if"}]\n'
    header = prefix + 'out: [{else: *[] | [...int]}] & '
    loop = '[for step in #Fragment {step}]\n'
    default_json = json_bytes({'out': [{'else': [], 'op': 'if'}]})
    minimal = stage('minimal', header + loop)
    good(run(OLD, (minimal,)), default_json)
    for ver in VERSIONS:
        rejects(NEW, (minimal,), field_error, version=ver)
    strict = stage('minimal-strict', '@experiment(explicitopen)\n' + header + loop)
    good(run(OLD, (strict,)), default_json)
    rejects(NEW, (strict,), field_error, version='v0.17.0')
    indexed = stage('indexed', header + '[#Fragment[0]]\n')
    for pin in PINS:
        rejects(pin, (indexed,), field_error)
    for name, text, expected in (
        ('literal', header + '[{op: "if"}]\n', default_json),
        ('let', 'let Fragment = [{op: "if"}]\n' + header[len(prefix):] + loop.replace('#Fragment', 'Fragment'),
         default_json),
        ('fields', header + '[for step in #Fragment {{op: step.op}}]\n', default_json),
        ('optional', (header + loop).replace('else: *[] |', 'else?:'), json_bytes({'out': [{'op': 'if'}]})),
        ('explicit', (header + loop).replace('op: "if"', 'op: "if", else: [1]'),
         json_bytes({'out': [{'else': [1], 'op': 'if'}]})),
    ):
        path = stage(name, text)
        for pin in PINS:
            good(run(pin, (path,)), expected)
    plain = stage('plain', (header + loop).replace('*[] | [...int]', '[1]'))
    good(run(OLD, (plain,)), json_bytes({'out': [{'else': [1], 'op': 'if'}]}))
    rejects(NEW, (plain,), field_error)

    recursive = stage('recursive', '#If: {op: "if", then: [...#If], else: *[] | [...#If]}\n'
                      '#Fragment: [{op: "if", then: []}]\n'
                      'out: [...#If] & [for step in #Fragment {step}]\n')
    good(run(OLD, (recursive,)), json_bytes({'out': [{'else': [], 'op': 'if', 'then': []}]}))
    rejects(NEW, (recursive,), field_error)
    print('Shape controls: closed reference blocks an added label; recursion/defaults not required')

    # Admit the schema's existing field before referencing/closing either fragment.
    for name, text, first in (
        ('sign-only', type_sign(original), '#DecimalSpellingScanner.body.1: 7 errors in empty disjunction:'),
        ('inner-only', type_inner(original), FIRST),
    ):
        path = stage(name, text)
        good(run(OLD, (SCHEMA, path, DECIMAL)), baseline[DECIMAL])
        rejects(NEW, (SCHEMA, path, DECIMAL), first)
    check_stage_guards(work)
    for selector, raw in baseline.items():
        staged = work / f'{selector.stem}-meet.cue'
        stage_meet(staged, SOURCE, selector.stem, (SCHEMA, FRAGMENTS, selector))
        files = (SCHEMA, staged, selector)
        good(run(OLD, files), raw)
        for ver in VERSIONS:
            good(run(NEW, files, version=ver), raw)
        for pin in PINS:
            good(run(pin, files, 'vet'), b'')

    repair = work / 'decimal-meet.cue'
    repaired = repair.read_text(encoding='utf-8')
    # A literal empty list can pass a DATA comparison while killing refinement.
    sign_then = 'then: [{op: "setFlag", value: true}, {op: "advance"}]'
    empty = replace_once(original, sign_then, sign_then + ', else: []')
    frozen = stage('frozen', replace_once(empty, INNER, INNER + ', else: []'))
    base = json.loads(baseline[DECIMAL])
    for pin in PINS:
        require(json.loads(good(run(pin, (SCHEMA, frozen, DECIMAL)))) == base, 'frozen DATA')

    for name, path, context, digest in (
        ('sign-live', ('body', 0), '{body: [{else: [{op: "advance"}]}, ...]}',
         'ec96074c746d0d18fb86fe995acc3f124699ed2455329a7be302346460788ae2'),
        ('inner-live', ('body', 1, 'then', 1), '{body: [_, {then: [_, {else: [{op: "advance"}]}]}]}',
         '3857dfd3505f33591955b4815b361956319d5652485720617bc635567b09cf5b'),
    ):
        context_file = stage(name, 'package bootstrap\n#DecimalSpellingScanner & ' + context + '\n')
        expected = good(run(OLD, (SCHEMA, FRAGMENTS, context_file)))
        require(sha256(expected).hexdigest() == digest, name)
        for pin in PINS:
            good(run(pin, (SCHEMA, repair, context_file)), expected)
        updated = obj = json.loads(expected)
        for key in path:
            obj = obj[key]
        require(obj['else'] == [{'op': 'advance'}], name)
        obj['else'] = []
        require(updated == base, (name, 'unrelated changes'))
        if name == 'sign-live':
            for pin, count in zip(PINS, (10, 13), strict=True):
                rejects(pin, (SCHEMA, frozen, context_file), f'body.0: {count} errors in empty disjunction:',
                        'body.0.else: incompatible list lengths (0 and 1):')

    for name, context, old, new, extra in (
        ('root-typo', '{extra: true}', 'extra: field not allowed:', 'extra: field not allowed:', ()),
        ('step-typo', '{body: [{typo: true}, ...]}', 'body.0: 8 errors in empty disjunction:',
         'body.0: 8 errors in empty disjunction:', ('body.0.typo: field not allowed:',)),
        ('unknown-else', '{body: [{else: [{op: "unknown"}]}, ...]}', 'body.0: 8 errors in empty disjunction:',
         'body.0: 2 errors in empty disjunction:', ('body.0.else.0: field not allowed:',)),
        ('nested-extra', '{body: [_, {then: [_, {else: [{op: "advance", reason: "bad"}]}]}]}',
         'body.1: 12 errors in empty disjunction:', 'body.1.then: field not allowed:', ()),
        ('squash-else', '{body: [_, {else: []}]}', 'body.1: 10 errors in empty disjunction:',
         'body.1: 4 errors in empty disjunction:', ('body.1.else: incompatible list lengths (0 and 1):',)),
    ):
        context_file = stage(name, 'package bootstrap\n#DecimalSpellingScanner & ' + context + '\n')
        for pin, first in zip(PINS, (old, new), strict=True):
            rejects(pin, (SCHEMA, repair, context_file), first, *extra)

    invalid = stage('bad-fallback', replace_once(
        repaired, 'else: [{op: "reject", reason: "expected signed decimal integer"}]',
        'else: [{op: "unknown"}]',
    ))
    missing = stage('missing-condition', replace_once(
        repaired, 'condition: {op: "byteIn", bytes: [45]}, then:', 'then:',
    ))
    for pin in PINS:
        rejects(pin, (SCHEMA, invalid, DECIMAL), '#DecimalSpellingScanner.body.1: 7 errors in empty disjunction:')
        files = (SCHEMA, missing, DECIMAL)
        proc = run(pin, files)
        require(proc.stderr.startswith(b'body.0.condition: incomplete value '), proc.stderr[:512])
        bad(proc, proc.stderr.decode().splitlines()[0])
        good(run(pin, files, 'eval'))
        good(run(pin, files, 'vet'), b'')

    print('Scratch two-site meet: exact PROGRAM and live-override bytes; closedness/incompleteness negatives held')


def main():
    args = sys.argv[1:]
    if args:
        require(len(args) == 7 and args[0] == '--stage-decimal-meet',
                'usage: decimal-closedness-probe.py [--stage-decimal-meet OUT SOURCE FIXTURE SCHEMA FRAGMENTS SELECTOR]')
        _, output, source, fixture, *inputs = args
        stage_meet(Path(output), Path(source), fixture, tuple(map(Path, inputs)))
        return
    root = Path(__file__).resolve().parent.parent.parent
    for file in (SCHEMA, FRAGMENTS, DECIMAL, INTEGER):
        require((root / 'bootstrap' / file.name).read_bytes() == file.read_bytes(), f'source differs: {file.name}')
    with TemporaryDirectory(prefix='decimal-closedness-', dir='/tmp') as work:
        replay(Path(work))


if __name__ == '__main__':
    main()
