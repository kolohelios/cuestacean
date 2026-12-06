"""Stage one closed Pratt verifier operand; run CUE separately with schema.cue.

Usage: python pratt-verifier-stage.py PROBE_PY OUTPUT SLOTS BRIDGE SELECTOR MODE [inputs...]
  raw    BODY ADD TABLES    (CUE, including the verifier's edited owners)
  tables BODY ADD [TABLE.json]
  policy [POLICY.json]

PROBE_PY is trusted Python source, not a plugin. SELECTOR must be the original
canonical or no-increment source. Use the actual locked paths; no inputs are
looked up relative to this script. Exit 2 is a staging failure, not a CUE result.
"""

import hashlib
import json
from pathlib import Path
import re
import runpy
import sys

LIMIT = 64 * 1024  # UTF-8 bytes per input and for the entire staged source
ARITY = {'raw': (3,), 'tables': (2, 3), 'policy': (0, 1)}

# Immutable schema/selector anchors, not selected DATA. A same-named selector
# cannot add or change a context; the actual selector bytes are spliced below.
LOCKED_SOURCE = {
    'slots.cue': '9e73ef521f69ff19dc901a11cc01fd07c3f2cdf2926733ce2dda55fd6973498d',
    'pratt-lowering-fragments.cue': 'c54992c5c17448814d96ccdc8da9ab7ac006f3f3526642ea814fb91954484c28',
    'pratt-lowering.cue': '90824e2bf28fe0e184fbe472d1f70c3868c8e9b5328abd97be8d462c36b5fb9b',
    'pratt-lowering-no-increment.cue': 'ccd4eb934d9e4d7e4288b4c4278aa1d6aa225df404a95c760d0a89e9c81bb348',
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def logical_name(path):
    # Nix can coerce a single source file as /nix/store/<hash>-<basename>.
    if path.parent == Path('/nix/store'):
        return re.sub(r'^[0-9a-z]{32}-', '', path.name, count=1)
    return path.name


def read_source(path, role, *, locked_name=None):
    require(path.is_file(), f'{role}: expected a regular file: {path}')
    with path.open('rb') as stream:
        data = stream.read(LIMIT + 1)
    require(len(data) <= LIMIT, f'{role}: {LIMIT}-byte input cap exceeded')
    text = data.decode('utf-8')
    if locked_name:
        require(logical_name(path) == locked_name
                and hashlib.sha256(data).hexdigest() == LOCKED_SOURCE[locked_name],
                f'{role}: expected the unchanged {locked_name}')
    return text


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'JSON object has a duplicate key')
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError('non-JSON numeric constant')


def object_operand(path):
    require(path.suffix == '.json', 'materialized operand must be a .json file')
    text = read_source(path, 'JSON')
    obj = json.loads(text, object_pairs_hook=unique_keys, parse_constant=reject_constant,
                     parse_int=str, parse_float=str)
    require(isinstance(obj, dict), 'materialized operand must be a JSON object')
    # A CUE literal, not an extra file/root embedding. Normalize JSON string
    # escapes and whitespace (CUE treats some newlines as commas), but keep
    # number tokens exactly. Leave completeness and type checking to CUE.
    return re.sub(r'("(?:[^"\\]|\\.)*")|[ \t\r\n]+',
                  lambda m: json.dumps(json.loads(m[1]), ensure_ascii=False) if m[1] else '', text)


def read_owners(paths, probe):
    owners = {}
    anchors = (
        (r'(?://[^\n]*\n)*#PrattLoweringBody: \{\n', '\n}\n\n#PrattLoweringBody\n'),
        (r'\{cases: \{add: ', '}}\n'),
        (r'let MinimumCalls = \{[^\n]*\}\nlet SelectorCalls = \{[^\n]*\}\n\{\n\taliases: ', '\n}\n'),
    )
    for name, path, (start, end) in zip(probe['OWNERS'], paths, anchors):
        require(path.suffix == '.cue', f'{name}: expected a .cue owner')
        text = read_source(path, name)
        body = probe['package_body'](text)
        require(re.match(start, body) and body.endswith(end), f'{name}: owner anchors changed')
        owners[name] = text
    return owners


def stage(args):
    require(len(args) >= 6 and all(arg and not arg.startswith('-') for arg in args),
            'expected PROBE_PY OUTPUT SLOTS BRIDGE SELECTOR MODE [inputs...]')
    probe_path, output, slots_path, bridge_path, selector_path = map(Path, args[:5])
    mode, *inputs = args[5:]
    require(len(inputs) in ARITY.get(mode, ()), 'expected raw BODY ADD TABLES, '
            'tables BODY ADD [TABLE.json], or policy [POLICY.json]')
    paths = tuple(map(Path, inputs))
    sources = (probe_path, slots_path, bridge_path, selector_path, *paths)
    require(output.resolve() not in {path.resolve() for path in sources}, 'output aliases an input')
    require(not output.exists() or output.is_file(), 'output is not a regular file')

    require(logical_name(probe_path) == 'pratt-raw-probe.py', 'expected pratt-raw-probe.py')
    read_source(probe_path, 'PROBE_PY')
    probe = runpy.run_path(str(probe_path))
    slots = read_source(slots_path, 'SLOTS', locked_name='slots.cue')
    bridge_name = probe['BRIDGE']
    bridge = read_source(bridge_path, 'BRIDGE', locked_name=bridge_name)
    selector = next((key for key, name in probe['SELECTORS'].items()
                     if Path(name).name == logical_name(selector_path)), None)
    require(selector is not None, 'expected the canonical or no-increment selector')
    selector_name = probe['SELECTORS'][selector]
    selection = read_source(selector_path, 'SELECTOR', locked_name=Path(selector_name).name)

    if mode == 'policy':
        operands = ['#ProbeBridge']
        if paths:
            operands.append(object_operand(paths[0]))
        root = probe['replace_once'](probe['package_body'](selection), '#PrattLowering', ' & '.join(operands))
        cue = slots + '\n' + root
    else:
        owner_paths = paths if mode == 'raw' else paths[:2]
        source = {bridge_name: bridge, selector_name: selection, **read_owners(owner_paths, probe)}
        projection = probe['Projection'](source, slots)
        if mode == 'raw':
            cue = projection.render(selector)
        else:
            table = object_operand(paths[2]) if len(paths) == 3 else None
            cue = projection.render(selector, omit=probe['TABLES'], context=table)
    data = cue.encode('utf-8')
    require(len(data) <= LIMIT, f'{LIMIT}-byte staged source cap exceeded')
    output.write_bytes(data)


if __name__ == '__main__':
    try:
        stage(sys.argv[1:])
    except (ValueError, OSError, SyntaxError, ImportError, KeyError, RecursionError) as exc:
        print(f'Pratt verifier staging failed: {exc}', file=sys.stderr)
        sys.exit(2)
