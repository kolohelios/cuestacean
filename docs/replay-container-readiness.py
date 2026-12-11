"""Fixed readiness recipes for the historical host and standalone sandbox replays."""

import functools
import hashlib
import itertools
import json
import subprocess
import tempfile
from pathlib import Path


# Store outputs from the base flake (see matrix for derivations and provenance).
PINS = (
    ("reviewed", "nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue",
     "e67cd476bb3e54cab81b60a3a041fdc969377d659001984368bfe28a77ec294a"),
    ("candidate", "23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue",
     "9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb"),
    ("native", "438z72jnsak73fqvyfmh2h6alqnbhhjx-cuestacean-spec-export-0.1.0/bin/cuestacean-spec-export",
     "125cc07ab3e9a83f4f35662829c6a972ebe1a2ee14214f94757b075479c8f83c"),
)
LAYOUTS = (("schema.cue", "program.cue"), ("unrelated-z.cue", "unrelated-a.cue"))
RECORD = '#D:{a:1}\n#E:{a:1}\n#Empty:{}'
D = '#D:{a:1}'
NESTED = D + '\n#F:{x:{a:1}}\n#H:{x:#D}'
RECURSIVE = '#R:{children:[...#R]}\n#S:{children:[...#S]}'


def obj(pairs):
    result = dict(pairs)
    assert len(result) == len(pairs), "duplicate decoded JSON keys"
    return result


def canonical(tree):
    return json.dumps(tree, sort_keys=True, separators=(",", ":"))


def noninteger(number):
    raise ValueError(f"not an exact integer: {number}")


def source_pairs(definitions, expression, second):
    # Tuple expressions are the test's alternatives() calls (including identical twins).
    expressions = [expression] if isinstance(expression, str) else [
        f"({a})|({b})" for a, b in (expression, expression[::-1])
    ]
    first = "package p\n" if definitions is None else f"package p\n{definitions}\n"
    return [(first.encode(), (second or f"package p\n{{value:{expr}}}\n").encode()) for expr in expressions]


def check_case(pins, case, definitions, expression, want, value=None, *, second=None, candidate=None):
    sources = source_pairs(definitions, expression, second)
    wanted_json = canonical({"value": value})
    findings = {lane: [] for lane, _ in pins}
    with tempfile.TemporaryDirectory(prefix="cuestacean-readiness-") as tmp:
        work = Path(tmp)
        home = work / "home"
        home.mkdir()
        (work / "tmp").mkdir()
        for layout, names in enumerate(LAYOUTS):
            pair = work / str(layout)
            pair.mkdir()
            for operand, (first, last) in enumerate(sources):
                (pair / names[0]).write_bytes(first)
                (pair / names[1]).write_bytes(last)
                for reverse, (lane, executable) in itertools.product(range(2), pins):
                    native_env = {"PATH": "/nonexistent"}
                    go_env = native_env | {"HOME": str(home), "TMPDIR": str(work / "tmp"), "CUE_REGISTRY": "none"}
                    result = subprocess.run(
                        [executable, *([] if lane == "native" else ["export"]),
                         *(names[::-1] if reverse else names)],
                        cwd=pair, env=native_env if lane == "native" else go_env,
                        input=b"", capture_output=True, timeout=10, check=False,
                    )
                    context = (case, lane, operand, layout, reverse, result.returncode, result.stderr)
                    if result.returncode == 0:
                        assert not result.stderr, context
                        tree = json.loads(result.stdout, object_pairs_hook=obj,
                                          parse_float=noninteger, parse_constant=noninteger)
                        assert canonical(tree) == wanted_json, (context, canonical(tree)[:120])
                        observed = "S"
                    else:
                        assert not result.stdout and result.stderr, context
                        if lane == "native":
                            assert result.returncode == 2, context
                            observed = {
                                b"incomplete export demand\n": "I",
                                b"conflicting constraints\n": "C",
                                b"resource limit: output depth\n": "D",
                                b"resource limit: copied strings\n": "B",
                                b"unsupported: syntax outside export profile\n": "U",
                            }.get(result.stderr)
                        else:
                            assert result.returncode == 1, context
                            incomplete = b"incomplete value" in result.stderr
                            conflict = any(text in result.stderr for text in (b"conflicting values", b"field not allowed"))
                            assert incomplete != conflict, context
                            observed = "I" if incomplete else "C"
                    expected = (want if lane == "native" or want in "SIC" else "S")
                    if lane == "candidate" and candidate is not None:
                        expected = candidate
                    assert observed == expected, (context, expected, observed)
                    findings[lane].append((observed, result.stdout, result.stderr))
    # Semantic invariance follows from checking every combination, not from byte equality.
    # Report byte variation too, separately for operand order, spelling, and argv order.
    variants = list(itertools.product(range(2), range(len(sources)), range(2)))
    fields = [case, str(len(sources) * 4)]
    for lane, _ in pins:
        results = findings[lane]
        code = results[0][0]
        change = ''.join(label for axis, label in enumerate("nov") if any(
            left != right and sum(a != b for a, b in zip(v1, v2)) == 1 and v1[axis] != v2[axis]
            for (v1, left), (v2, right) in itertools.combinations(zip(variants, results), 2)
        ))
        if lane == "native" and code == "S":
            assert not change, (case, change)
        fields.append(code + (":" + change if change else ""))
    print("\t".join(fields))


def recipes(check):
    for i, (left, right, want, value) in enumerate([
        ('[1,...int]', '[1]', 'I', [1]), ('[...int]', '[]', 'I', []),
        ('[1,...int]', '[1,...int]', 'S', [1]), ('[1,...int]', '[1,...string]', 'S', [1]),
        ('[...int]', '[...string]', 'S', []), ('[1]', '[1]', 'S', [1]), ('[]', '[]', 'S', []),
        ('([1,...int]&[1,...string])', '[1,...int]', 'S', [1]),
        ('([...int]&[...string])', '[]', 'I', []), ('([1,...int]&[1,...string])', '[1]', 'I', [1]),
        ('[1,...(int&string)]', '[1]', 'I', [1]), ('[1]', '[2]', 'I', None),
        ('true', 'true', 'S', True), ('1', '1', 'S', 1),
    ], 1):
        check(f"L{i:02}", '', (left, right), want, value, candidate={4: 'I', 5: 'I', 8: 'I'}.get(i))
    check('L15', '', '[1,...int]&[1,"x"]', 'C')

    check('S01', RECORD, ('#D', '{a:1}'), 'I', {"a": 1}, candidate='S')
    check('S02', RECORD, ('#Empty', '{}'), 'I', {}, candidate='S')
    check('S03', RECORD, ('#D', '#E'), 'S', {"a": 1})
    check('S04', RECORD, ('#D', '(#D&{a:1})'), 'S', {"a": 1})
    check('S05', '', ('{a:1,b:2}', '{b:2,a:1}'), 'S', {"a": 1, "b": 2})
    check('S06', RECORD, '#D&{b:2}', 'C')
    check('S07', NESTED, ('#F', '#H'), 'S', {"x": {"a": 1}})

    for i, (left, right, value) in enumerate([
        ('{xs:[1,...int]}', '{xs:[1]}', None),
        ('{a:[1,...int],b:[1]}', '{b:[1,...int],a:[1]}', None),
        ('[[1,...int],[1]]', '[[1],[1,...int]]', None),
        ('{a:#D,b:{a:1}}', '{b:#D,a:{a:1}}', {"a": {"a": 1}, "b": {"a": 1}}),
        ('[{a:[1,...int]},[1]]', '[{a:[1]},[1,...int]]', None),
        ('{a:[#D],b:[{a:1}]}', '{b:[#D],a:[{a:1}]}', {"a": [{"a": 1}], "b": [{"a": 1}]}),
    ], 1):
        check(f"W{i:02}", D, (left, right), 'I', value, candidate='S' if i in (4, 6) else None)
    check('W07', '', ('{z:[1,...int],a:{x:[2]}}', '{a:{x:[2]},z:[1,...string]}'),
          'S', {"a": {"x": [2]}, "z": [1]}, candidate='I')

    check('T01', 'let X={a:1}\n#Open:X\n' + D, ('#Open', '#D'), 'S', {"a": 1})
    check('T02', None, 'X|[1]', 'I', second='package p\nlet X=[1,...int]\n{value:X|[1]}\n')
    check('T03', 'let X={a:1}\n#D:X', '{captured:#D,local:X}', 'S', {"captured": {"a": 1}, "local": {"a": 2}},
          second='package p\nlet X={a:2}\n{value:{captured:#D,local:X}}\n')
    check('T04', 'let X=[1,...int]\n#L:X', '{fixed:#L&[1,2],open:#L,again:#L&[1]}',
          'S', {"fixed": [1, 2], "open": [1], "again": [1]})

    empty, filled = {"children": []}, {"children": [{"children": []}]}
    check('R01', RECURSIVE, ('#R', '#S'), 'S', empty, candidate='I')
    check('R02', RECURSIVE, ('#R&{children:[{}]}', '#S&{children:[{}]}'), 'S', filled, candidate='I')
    check('R03', RECURSIVE, ('#R&{children:[{}]}', '{children:[{children:[]}]}'), 'I', filled)
    check('R04', RECURSIVE, '#R&{children:[{extra:1}]}', 'C')
    check('R05', RECURSIVE, '{one:#R&{children:[{}]},two:#R}', 'S', {"one": filled, "two": empty})

    for i, (expr, value) in enumerate([
        ('([1,...int]|[1])&[1]', [1]), ('[1]&([1]|[1,...int])', [1]),
        ('([1,...int]|[1])&[1,2]', [1, 2]), ('[1,2]&([1]|[1,...int])', [1, 2]),
    ], 1):
        check(f"C{i:02}", '', expr, 'S', value)
    check('C05', '', ('([1,...int]&[1])', '[1]'), 'S', [1])
    check('C06', D, '(#D|{a:1})&#D', 'S', {"a": 1})
    check('C07', '', '({xs:[1,...int]}|{xs:[1]})&{xs:[1]}', 'S', {"xs": [1]})
    check('C08', '', '([1,...int]|[1])&[2]', 'C')
    check('C09', '#L:[1,...int]', '{first:(#L&[1])|[1],second:#L,third:(#L&[1,2])|[1,2]}',
          'S', {"first": [1], "second": [1], "third": [1, 2]})

    for i, depth, want in [(1, 30, 'S'), (2, 31, 'D')]:
        definitions = '\n'.join([f'#N{j}:[#N{j+1}]' for j in range(depth)] + [f'#N{depth}:1'])
        value = 1
        for _ in range(depth):
            value = [value]
        check(f"D{i:02}", definitions, '#N0', want, value)
    big = 'x' * 34000
    check('D03', '#D:{a:' + json.dumps(big) + '}', '#D|#D', 'B', {"a": big})
    check('D04', '', '{a:[1]}', 'S', {"a": [1]})
    check('O01', '', '{a?:1}', 'U', {})
    check('O02', '#Unused:{a?:1}', '{a:1}', 'U', {"a": 1})


def replay(pins, test):
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    assert hashlib.sha256(test.read_bytes()).hexdigest() == "58ada850f5a96c40949f0f8b0817a5119beaa1344b7a284142336ab37b2d6fcb"
    assert tuple(role for role, _ in pins) == ("reviewed", "candidate", "native")
    assert len({tool.resolve() for _, tool in pins}) == 3
    assert all(tool.is_absolute() and tool.is_file() for _, tool in pins)
    print("case\tcalls/lane\treviewed\tcandidate\tnative (suffix: n=names,o=operands,v=argv byte drift)")
    recipes(functools.partial(check_case, pins))


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    interfaces = Path("/proc/net/dev").read_text().splitlines()[2:]
    assert [line.split(":")[0].strip() for line in interfaces] == ["lo"], "use unshare -Urn"
    test = Path(__file__).resolve().parent.parent / "bootstrap/spec-export/tests/container_readiness.rs"
    pins = []
    for role, path, digest in PINS:
        tool = Path("/nix/store", path)
        assert hashlib.sha256(tool.read_bytes()).hexdigest() == digest, path
        pins.append((role, tool))
    replay(pins, test)


if __name__ == "__main__":
    main()
