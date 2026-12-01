"""Independent public-CLI proof of bounded imported recursive record meets.

Packaged entry point: check(absolute_native, absolute_pinned_cue).
Expected answers are handwritten, never obtained by exporting the provider.
Provider closure is transitive; closed candidates require exact labels at each
closed level, while open candidates may inherit provider fields.
"""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


MODULE = "example.org/record-link"
MIN = -9223372036854775808
MAX = 9223372036854775807


def _exact(value):
    if isinstance(value, dict):
        return (dict, tuple(sorted((key, _exact(item)) for key, item in value.items())))
    if isinstance(value, list):
        return (list, tuple(map(_exact, value)))
    if type(value) not in (str, int, bool, type(None)):
        raise ValueError(("non-profile JSON", value))
    return (type(value), value)


def check(rust, cue):
    _check(rust, cue, native_controls=True)


def _check(rust, cue, *, native_controls):
    for tool in (rust, cue):
        if (not Path(tool).is_absolute() or not Path(tool).is_file() or
                not os.access(tool, os.R_OK | os.X_OK)):
            raise ValueError("expected absolute readable executable: " + str(tool))
    with tempfile.TemporaryDirectory(prefix="record-link-") as scratch:
        root = Path(scratch)
        (root / "home").mkdir()
        (root / "cue.mod").mkdir()
        (root / "cue.mod/module.cue").write_text(
            f'module: "{MODULE}@v0"\nlanguage: version: "v0.14.0"\n',
            encoding="utf-8",
        )
        env = {"HOME": str(root / "home"), "PATH": "/nonexistent", "CUE_REGISTRY": "none"}

        def run(tool, cwd, *args, data=None):
            return subprocess.run(
                [tool, *args], cwd=cwd, env=env, input=data,
                stdin=subprocess.DEVNULL if data is None else None,
                capture_output=True, timeout=20, check=False,
            )

        def require(ok, label, result):
            if not ok:
                raise ValueError((label, result))

        version = run(cue, root, "version")
        require(version.returncode == 0 and not version.stderr and
                b"CUE language version v0.16.1" in version.stdout.splitlines(),
                "pinned upstream", version)
        installed = []

        def install(files):
            for path in installed:
                path.unlink()
            installed.clear()
            for name, source in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(source, encoding="utf-8")
                installed.append(path)

        def client(body, alias="p", provider="policy"):
            return f'package client\nimport {alias} "{MODULE}/{provider}"\n{body}\n'

        def fixture(body, definitions, extra=None):
            files = {"client/a.cue": client(body),
                     "policy/a.cue": "package policy\n" + definitions + "\n"}
            files.update(extra or {})
            return files

        def probe(label, expected=None, *, tools=None, marker=None, portable=False):
            for tool in tools or (rust, cue):
                for cwd, target in ((root, ("./client",)), (root / "client", ())):
                    for command in (("export", *target, "--out", "json"),
                                    (("vet", "-c", *target) if target else ("vet",))):
                        result = run(tool, cwd, *command)
                        if expected is None:
                            if (tool == cue and command == ("vet",) and
                                    b"some instances are incomplete" in result.stderr):
                                require(result.returncode == 1 and not result.stdout,
                                        (label, "bare vet"), result)
                                result = run(tool, cwd, "vet", "-c", ".")
                            selected = (marker[1 if tool == cue else 0]
                                        if isinstance(marker, tuple) else marker)
                            require(result.returncode == 1 and not result.stdout and
                                    bool(result.stderr) and selected is not None and
                                    selected in result.stderr,
                                    (label, tool, cwd, command), result)
                        else:
                            require(result.returncode == 0 and not result.stderr,
                                    (label, tool, cwd, command), result)
                            if command[0] == "vet":
                                require(not result.stdout, label, result)
                                continue
                            require(_exact(json.loads(result.stdout)) == _exact(expected),
                                    label, result)
                            if portable:
                                for consumer in (rust, cue):
                                    copied = run(consumer, root, "export", "json:", "-",
                                                 "--out", "json", data=result.stdout)
                                    require(copied.returncode == 0 and not copied.stderr and
                                            _exact(json.loads(copied.stdout)) == _exact(expected),
                                            (label, "portable", tool, consumer), copied)

        def meet(candidate, reverse=False, name="Room"):
            ref = "p.#" + name
            return f"{candidate} & {ref}" if reverse else f"{ref} & {candidate}"

        # Preserve the importing file's scope while supplying one disjoint
        # field from a sibling. Exercise both physical orders and meet orders.
        for reverse in (False, True):
            for overlay_first in (False, True):
                primary = client('x: ' + meet('{name: "lab"}', reverse))
                overlay = 'package client\nx: items: [{cost: 3}]\n'
                files = (overlay, primary) if overlay_first else (primary, overlay)
                install(fixture('', '#Room: {name: string, items: [...{cost: int}]}', {
                    'client/a.cue': files[0], 'client/b.cue': files[1],
                }))
                probe(('sibling fragment', reverse, overlay_first),
                      {'x': {'name': 'lab', 'items': [{'cost': 3}]}})
        install(fixture('x: ' + meet('{name: "lab", items: []}'),
                        '#Room: {name: string, items: [...{cost: int}]}', {
                            'client/b.cue': 'package client\nx: items: [{cost: 3}]\n',
                        }))
        probe('overlapping sibling fragment', tools=(rust,), marker=b'overlaps an existing candidate field')
        install(fixture('x: ' + meet('{name: "lab"}'), '#Room: {name: string, items: [...{cost: int}]}', {
            'client/b.cue': 'package client\nx: items: []\n',
            'client/c.cue': 'package client\nx: items: []\n',
        }))
        probe('multiple sibling fragments', tools=(rust,), marker=b'multiple sibling fragments')
        install(fixture('x: ' + meet('{name: "lab"}'), '#Room: {name: string}', {
            'client/b.cue': 'package client\ny: extra: 1\n',
        }))
        probe('orphan sibling fragment', tools=(rust,), marker=b'sibling fragment requires an imported record meet')

        projection = ('import numbers "list"\n'
                      '#Room: {items: [...{cost: int}], '
                      'total: numbers.Sum([for row in items {row.cost}])}')
        for reverse in (False, True):
            for items, total in (([], 0), ([{"cost": 12}, {"cost": -5}], 7)):
                for extra in ({}, {"total": total}):
                    value = dict(items=items, **extra)
                    install(fixture('x: ' + meet(json.dumps(value), reverse), projection))
                    probe(("projection sum", reverse, value), {"x": {"items": items, "total": total}})
            install(fixture('x: ' + meet('{items: [{cost: 2}], total: 3}', reverse), projection))
            probe("supplied total conflicts", marker=(b"conflicting integer values", b"conflicting values"))
        for value, marker in (
            ('{}', b"requires a supplied list"),
            ('{items: [{}]}', b"requires a supplied list"),
            ('{items: [{cost: 9223372036854775807}, {cost: 1}]}', b"signed 64 bits"),
        ):
            install(fixture('x: ' + meet(value), projection))
            probe("projection admission boundary", tools=(rust,), marker=marker)
        for altered, marker in (
            (projection.replace('row.cost', 'another.cost'), b"loop binding"),
            (projection.replace('row.cost', 'row.missing'), b"unsupported record definition"),
            (projection.replace('row.cost', 'row.cost + 1'), b"invalid list projection syntax"),
        ):
            install(fixture('x: ' + meet('{items: []}'), altered))
            probe("unsupported projection", tools=(rust,), marker=marker)

        combined = ('import sums "list"\n#Room: {base: {cost: int}, multiplier: int, '
                    'extra: {cost: int}, items: [...{cost: int}], '
                    'result: base.cost * multiplier + extra.cost + sums.Sum([for row in items {row.cost}])}')
        data = {"base": {"cost": 6}, "multiplier": 3, "extra": {"cost": 4},
                "items": [{"cost": -1}, {"cost": 2}]}
        for reverse in (False, True):
            for candidate in (data, dict(data, result=23)):
                install(fixture('x: ' + meet(json.dumps(candidate), reverse), combined))
                probe(("combined arithmetic", reverse), {"x": dict(data, result=23)})
            install(fixture('x: ' + meet(json.dumps(dict(data, result=24)), reverse), combined))
            probe("combined result conflicts", marker=(b"conflicting integer values", b"conflicting values"))
        for replaced in ('extra.missing', 'extra.cost * multiplier + extra.cost'):
            install(fixture('x: ' + meet(json.dumps(data)), combined.replace(' + extra.cost +', ' + ' + replaced + ' +')))
            probe("unsupported combined arithmetic", tools=(rust,), marker=b"unsupported record definition")

        sum_expr = 'base.cost * multiplier + extra.cost + sums.Sum([for row in items {row.cost}])'
        for declarations in (
            f'result: {sum_expr}, result: <=budget',
            f'result: <=budget, result: {sum_expr}',
        ):
            bounded = combined.replace(f'result: {sum_expr}', f'budget: int, {declarations}')
            for reverse in (False, True):
                install(fixture('x: ' + meet(json.dumps(dict(data, budget=23)), reverse), bounded))
                probe(('inclusive computed bound', reverse, declarations),
                      {'x': dict(data, budget=23, result=23)})
                install(fixture('x: ' + meet(json.dumps(dict(data, budget=22)), reverse), bounded))
                probe(('over computed bound', reverse, declarations),
                      marker=(b'conflicting integer bounds', b'out of bound'))
                install(fixture('x: ' + meet(json.dumps(dict(data, budget=25, result=24)), reverse), bounded))
                probe('supplied computation conflict',
                      marker=(b'conflicting integer values', b'conflicting values'))
            install(fixture('x: ' + meet(json.dumps(data)), bounded))
            probe('missing computed bound input', tools=(rust,), marker=b'computed bound requires a supplied integer')
        for invalid in ('result: <=missing', 'result: >=budget', 'result: <=budget, result: <=budget'):
            install(fixture('x: ' + meet(json.dumps(dict(data, budget=23))),
                            combined.replace(f'result: {sum_expr}', f'budget: int, result: {sum_expr}, {invalid}')))
            probe('unsupported computed bound', tools=(rust,), marker=b'unsupported record definition')

        for product in ("rate.cents * units", "units * rate.cents"):
            provider = '#Room: {rate: {cents: int}, units: int, subtotal: ' + product + '}'
            for reverse in (False, True):
                for suffix in ('', ', subtotal: -21'):
                    value = '{rate: {cents: 7}, units: -3' + suffix + '}'
                    install(fixture('x: ' + meet(value, reverse), provider))
                    probe((product, reverse, suffix), {"x": {"rate": {"cents": 7},
                                                           "units": -3, "subtotal": -21}})
                install(fixture('x: ' + meet('{rate: {cents: 7}, units: -3, subtotal: 21}', reverse), provider))
                probe(("computed field conflict", product, reverse), marker=(b"conflicting integer values", b"conflicting values"))
            install(fixture('x: ' + meet('{rate: {cents: 7}}'), provider))
            probe("missing product input", tools=(rust,), marker=b"requires supplied integers")
            install(fixture('x: ' + meet('{rate: {cents: 9223372036854775807}, units: 2}'), provider))
            probe("overflowing product", tools=(rust,), marker=b"overflow")
        install(fixture('x: p.#Small', '#Small: 1\n#Room: {rate: {cents: int}, units: int, subtotal: rate.missing * units}'))
        probe("invalid selector in unused definition", tools=(rust,), marker=b"unsupported record definition")

        branches = ('#Room: {\nname: string\n'
                    '{style: "shared", desks: int & >=1 & <=4} |\n'
                    '{style: "private", area: int & >=2 & <=8}\n}')
        for reverse in (False, True):
            for fields, expected_branch in (
                ('style: "shared", desks: 4', {"style": "shared", "desks": 4}),
                ('style: "private", area: 2', {"style": "private", "area": 2}),
            ):
                install(fixture('x: ' + meet('{name: "lab", ' + fields + '}', reverse),
                                '#Suite: {room: #Room}\n' + branches))
                probe(("embedded branches", fields, reverse), {"x": {"name": "lab", **expected_branch}})
            for label, fields, markers in (
                ("wrong branch field", 'style: "shared", desks: 1, area: 2', b"field not allowed"),
                ("branch bound", 'style: "shared", desks: 5',
                 (b"conflicting integer bounds", b"out of bound")),
                ("unknown tag", 'style: "other", desks: 1',
                 (b"no branch", b"conflicting values")),
            ):
                install(fixture('x: ' + meet('{name: "lab", ' + fields + '}', reverse), branches))
                probe((label, reverse), marker=markers)
            install(fixture('x: ' + meet('{name: "lab", desks: 1}', reverse), branches))
            probe(("explicit tag required", reverse), tools=(rust,), marker=b"incomplete embedded record choice")
            probe(("upstream infers branch", reverse), tools=(cue,),
                  expected={"x": {"name": "lab", "style": "shared", "desks": 1}})
            install(fixture('x: ' + meet('{name: "lab", style: "shared", desks: 1}', reverse, "Suite"),
                            '#Suite: {room: #Room}\n' + branches))
            probe(("named record keeps shape", reverse), tools=(rust,), marker=b"field not allowed")
            install(fixture('x: ' + meet('{room: {name: "lab", style: "shared", desks: 1}}', reverse, "Suite"),
                            '#Suite: {room: #Room}\n' + branches))
            probe(("embedded branch through local record", reverse),
                  {"x": {"room": {"name": "lab", "style": "shared", "desks": 1}}})
        install(fixture('x: p.#Room & {style: "a"}',
                        '#Room: {\n{style: "a"} | {style: "b", value: 1 + 2}\n}'))
        probe("unused branch still admitted", tools=(rust,), marker=b"unsupported record definition")

        schema = ('#Room: close({"rate": int & >=0 & <=40000, "flag": bool, '
                  '"text": string, "nil": null, "tag": "room", '
                  f'"minimum": {MIN}, "maximum": {MAX}' + '})')
        candidate = ('close({"maximum": 9223372036854775807, "minimum": -9223372036854775808, '
                     '"tag": "room", "nil": null, "text": "é 🦀 \\u0000 \\n \\\"", '
                     '"flag": false, "rate": 12000})')
        expected = {"x": {"rate": 12000, "flag": False, "text": 'é 🦀 \x00 \n "',
                          "nil": None, "tag": "room", "minimum": MIN, "maximum": MAX}}
        for reverse in (False, True):
            install(fixture("x: " + meet(candidate, reverse), schema))
            probe(("all scalar domains, reordered labels", reverse), expected, portable=True)
            install(fixture("x: " + meet("close({})", reverse), "#Room: close({})"))
            probe(("empty exact labels", reverse), {"x": {}})
            install(fixture(
                "low: " + meet('close({"rate": 0})', reverse) +
                "\nhigh: " + meet('close({"rate": 40000})', not reverse),
                '#Room: close({"rate": int & >=0 & <=40000})'))
            probe(("independent uses and inclusive endpoints", reverse),
                  {"low": {"rate": 0}, "high": {"rate": 40000}})

            # Exact-set rejection happens even when an omitted member is a
            # concrete literal. Neither side may silently supply a field.
            for label, definition, value in (
                ("missing literal", '"tag": "room"', 'close({})'),
                ("missing abstract", '"tag": string', 'close({})'),
                ("extra candidate", '', 'close({"tag": "room"})'),
                ("different equal-sized sets", '"tag": "room"', 'close({"other": "room"})'),
            ):
                install(fixture("x: " + meet(value, reverse), f"#Room: close({{{definition}}})"))
                probe((label, reverse), marker=b"field not allowed")

            for label, constraint, literal, markers in (
                ("lower bound", "int & >=0 & <=2", "-1",
                 (b"conflicting integer bounds", b"out of bound")),
                ("upper bound", "int & >=0 & <=2", "3",
                 (b"conflicting integer bounds", b"out of bound")),
                ("exclusive lower", "int & >0 & <2", "0",
                 (b"conflicting integer bounds", b"out of bound")),
                ("exclusive upper", "int & >0 & <2", "2",
                 (b"conflicting integer bounds", b"out of bound")),
                ("wrong bool type", "bool", "1",
                 (b"conflicting value types", b"mismatched types")),
                ("wrong string type", "string", "true",
                 (b"conflicting value types", b"mismatched types")),
                ("wrong null type", "null", '"null"',
                 (b"conflicting value types", b"mismatched types")),
                ("integer identity", "1", "2",
                 (b"conflicting integer values", b"conflicting values")),
                ("boolean identity", "true", "false",
                 (b"conflicting boolean values", b"conflicting values")),
                ("string identity", '"room"', '"other"',
                 (b"conflicting string values", b"conflicting values")),
            ):
                install(fixture("x: " + meet(f'close({{"value": {literal}}})', reverse),
                                f'#Room: close({{"value": {constraint}}})'))
                probe((label, reverse), marker=markers)

        install(fixture('x: p.#Room & close({"value": 1})',
                        '#Room: close({"value": int})', {
                            "client/b.cue": client('y: q.#Room & close({"value": 2})', alias="q"),
                        }))
        probe("cross-file independent references", {"x": {"value": 1}, "y": {"value": 2}})

        for reverse in (False, True):
            for schema in ('{\n rate: int & >=1\n tag: "room"\n}',
                           'close({"rate": int & >=1, "tag": "room"})'):
                definition = "#Room: " + schema
                for label, candidate, answer, markers in (
                    ("omitted literal", '{\r\n rate: 2 // chosen rate\r\n}',
                     {"x": {"rate": 2, "tag": "room"}}, None),
                    ("omitted constraint", '{}', None,
                     (b"requires a concrete scalar", b"incomplete value")),
                    ("extra open candidate", '{rate: 2, extra: true}', None,
                     b"field not allowed"),
                    ("closed candidate excludes provider field", 'close({"rate": 2})', None,
                     b"field not allowed"),
                ):
                    install(fixture("x: " + meet(candidate, reverse), definition))
                    if markers is None:
                        probe((label, schema, reverse), answer)
                    else:
                        probe((label, schema, reverse), marker=markers)

        # A definition closes every descendant, even when all nested records
        # use bare syntax. Candidate closedness remains local to each level.
        for reverse in (False, True):
            for closed_provider in (False, True):
                def provider_record(fields):
                    return f"close({{{fields}}})" if closed_provider else f"{{{fields}}}"

                leaf = provider_record('"rate": int & >=1 & <=3, "tag": "room"')
                branch = provider_record(f'"leaf": {leaf}, "flag": true')
                definition = "#Room: " + provider_record(f'"branch": {branch}, "nil": null')
                answer = {"x": {"branch": {"leaf": {"rate": 2, "tag": "room"},
                                             "flag": True}, "nil": None}}
                for label, candidate in (
                    ("recursive literal inheritance",
                     '{branch: {leaf: {rate: 2}}}'),
                    ("closed outer with open descendants",
                     'close({"branch": {leaf: {rate: 2}}, "nil": null})'),
                    ("open outer with closed descendants",
                     '{branch: close({"leaf": close({"tag": "room", "rate": 2}), '
                     '"flag": true})}'),
                    ("recursive closed exact labels",
                     'close({"nil": null, "branch": close({"flag": true, '
                     '"leaf": close({"tag": "room", "rate": 2})})})'),
                ):
                    install(fixture("x: " + meet(candidate, reverse), definition))
                    probe((label, closed_provider, reverse), answer, portable=True)

                for label, candidate, markers in (
                    ("omitted recursive abstract", '{}',
                     (b"requires a concrete scalar", b"incomplete value")),
                    ("omitted deep abstract", '{branch: {leaf: {tag: "room"}}}',
                     (b"requires a concrete scalar", b"incomplete value")),
                    ("transitive unknown field",
                     '{branch: {leaf: {rate: 2, extra: true}}}',
                     (b"field not allowed: branch.leaf.extra", b"field not allowed")),
                    ("closed descendant excludes literal",
                     '{branch: {leaf: close({"rate": 2})}}',
                     (b"field not allowed: branch.leaf.tag", b"field not allowed")),
                    ("closed intermediate excludes literal",
                     '{branch: close({"leaf": {rate: 2}})}',
                     (b"field not allowed: branch.flag", b"field not allowed")),
                    ("recursive lower bound", '{branch: {leaf: {rate: 0}}}',
                     (b"conflicting integer bounds", b"out of bound")),
                    ("recursive literal conflict",
                     '{branch: {leaf: {rate: 2, tag: "other"}}}',
                     (b"conflicting string values", b"conflicting values")),
                    ("record into scalar leaf",
                     '{branch: {leaf: {rate: {nested: 2}}}}',
                     (b"conflicting value types", b"mismatched types")),
                    ("scalar into record leaf", '{branch: {leaf: 2}}',
                     (b"conflicting value types", b"mismatched types")),
                ):
                    install(fixture("x: " + meet(candidate, reverse), definition))
                    probe((label, closed_provider, reverse), marker=markers)

                # Omitting a whole concrete subtree inherits its recursively
                # closed shape; this is not provider export/materialization.
                concrete = "#Room: " + provider_record(
                    '"branch": ' + provider_record(
                        '"leaf": ' + provider_record('"tag": "room", "rate": 2')))
                install(fixture("x: " + meet('{}', reverse), concrete))
                probe(("omitted concrete subtree", closed_provider, reverse),
                      {"x": {"branch": {"leaf": {"tag": "room", "rate": 2}}}})

        for reverse in (False, True):
            definition = '#Room: {slots: [{rate: int & >=1, tag: "room"}, [true, null]]}'
            for label, candidate, answer, marker in (
                ("mixed fixed lists", '{slots: [{rate: 2}, [true, null]]}',
                 {"x": {"slots": [{"rate": 2, "tag": "room"}, [True, None]]}}, None),
                ("short list", '{slots: [{rate: 2}]}', None, b"incompatible list lengths"),
                ("long list", '{slots: [{rate: 2}, [true, null], 0]}', None,
                 b"incompatible list lengths"),
                ("nested short list", '{slots: [{rate: 2}, [true]]}', None,
                 b"incompatible list lengths"),
                ("record in list stays closed", '{slots: [{rate: 2, extra: 0}, [true, null]]}',
                 None, (b"field not allowed: slots[0].extra", b"field not allowed")),
                ("list element bound", '{slots: [{rate: 0}, [true, null]]}', None,
                 (b"conflicting integer bounds", b"out of bound")),
            ):
                install(fixture("x: " + meet(candidate, reverse), definition))
                if marker:
                    probe((label, reverse), marker=marker)
                else:
                    probe((label, reverse), answer)
            install(fixture("x: " + meet("{}", reverse), '#Room: {slots: [], tags: ["room"]}'))
            probe(("omitted concrete lists", reverse), {"x": {"slots": [], "tags": ["room"]}})

        for reverse in (False, True):
            for label, schema, candidate, answer, marker in (
                ("tail omitted", '[1, ...int & >=2]', '{}', [1], None),
                ("exact prefix leaves contradictory tail unused", '[1, ...int & true]',
                 '{slots: [1]}', [1], None),
                ("empty tail demand", '[...int & true]', '{slots: []}', [], None),
                ("two extra positions", '[1, ...int & >=2]', '{slots: [1, 2, 3]}',
                 [1, 2, 3], None),
                ("shorter than prefix", '[1, ...int]', '{slots: []}', None,
                 b"incompatible list lengths"),
                ("later tail position is checked", '[1, ...int & >=2]', '{slots: [1, 2, 0]}',
                 None, (b"conflicting integer bounds", b"out of bound")),
                ("tail type mismatch", '[...bool]', '{slots: [0]}', None,
                 (b"conflicting value types", b"mismatched types")),
            ):
                install(fixture("x: " + meet(candidate, reverse), "#Room: {slots: " + schema + "}"))
                if marker:
                    probe((label, reverse), marker=marker)
                else:
                    probe((label, reverse), {"x": {"slots": answer}})

        for reverse in (False, True):
            schema = '#Room: {slots: [...{n: int & >=1, tag: "room", info: {flags: [true]}}]}'
            slot = lambda n: {"n": n, "tag": "room", "info": {"flags": [True]}}
            for label, candidate, answer, marker in (
                ("unused record tail", '{}', [], None),
                ("independent record elements", '{slots: [{n: 2}, {n: 3}]}', [slot(2), slot(3)], None),
                ("late extra field", '{slots: [{n: 2}, {n: 3, extra: 0}]}', None,
                 (b"field not allowed: slots[1].extra", b"field not allowed")),
                ("closed element excludes inherited field", '{slots: [close({"n": 2})]}', None,
                 (b"field not allowed: slots[0].", b"field not allowed")),
                ("later element incomplete", '{slots: [{n: 2}, {}]}', None,
                 (b"requires a concrete scalar", b"incomplete value")),
                ("late element bound", '{slots: [{n: 2}, {n: 0}]}', None,
                 (b"conflicting integer bounds", b"out of bound")),
                ("wrong element shape", '{slots: [2]}', None,
                 (b"conflicting value types: slots[0]", b"mismatched types")),
            ):
                install(fixture("x: " + meet(candidate, reverse), schema))
                if marker:
                    probe((label, reverse), marker=marker)
                else:
                    probe((label, reverse), {"x": {"slots": answer}})

        for reverse in (False, True):
            source = '#Room: {slots: [...#Activity]}'
            activity = '#Activity: {day: int & >=1, label: "trip"}'
            for separate in (False, True):
                definitions = source if separate else source + "\n" + activity
                siblings = {"policy/z.cue": "package policy\n" + activity} if separate else None
                for candidate, expected, marker in (
                    ("{}", {"x": {"slots": []}}, None),
                    ("{slots: [{day: 2}, {day: 3}]}",
                     {"x": {"slots": [{"day": 2, "label": "trip"},
                                      {"day": 3, "label": "trip"}]}}, None),
                    ("{slots: [{day: 2, extra: 0}]}", None, b"field not allowed"),
                    ("{slots: [{day: 2}, {day: 0}]}", None,
                     (b"conflicting integer bounds", b"out of bound")),
                ):
                    install(fixture("x: " + meet(candidate, reverse), definitions, siblings))
                    probe(("local tail", reverse, separate, candidate), expected, marker=marker)
        install(fixture("x: " + meet("{}"), '#Room: {slots: [...#Missing]}'))
        probe("undefined local tail even when unused",
              marker=(b"undefined local definition #Missing", b"reference \"#Missing\" not found"))

        for reverse in (False, True):
            for overlay_first in (False, True):
                for bound, candidate, answer, marker in (
                    ("<=5", "{slots: [{day: 1}, {day: 5}]}", [1, 5], None),
                    ("<=5", "{slots: [{day: 1}, {day: 6}]}", None,
                     (b"conflicting integer bounds", b"out of bound")),
                    ("<5", "{slots: [{day: 5}]}", None,
                     (b"conflicting integer bounds", b"out of bound")),
                    ("<1", "{slots: []}", [], None),
                ):
                    overlay = "{day: " + bound + "}"
                    tail = f"{overlay} & #Activity" if overlay_first else f"#Activity & {overlay}"
                    definitions = f"#Room: {{slots: [...({tail})]}}\n#Activity: {{day: int & >=1}}"
                    install(fixture("x: " + meet(candidate, reverse), definitions))
                    label = ("local tail bound", bound, candidate, reverse, overlay_first)
                    if marker:
                        probe(label, marker=marker)
                    else:
                        probe(label, {"x": {"slots": [{"day": day} for day in answer]}})

        for reverse in (False, True):
            for overlay_first in (False, True):
                tail = '{day: <=nights} & #Activity' if overlay_first else '#Activity & {day: <=nights}'
                definitions = f'#Room: {{slots: [...({tail})], nights: int}}\n#Activity: {{day: int & >=1}}'
                for label, body, expected, marker in (
                    ("at bound", '{slots: [{day: 1}, {day: 3}], nights: 3}',
                     {"x": {"nights": 3, "slots": [{"day": 1}, {"day": 3}]}}, None),
                    ("same item, different threshold", '{slots: [{day: 3}], nights: 2}',
                     None, (b"conflicting integer bounds", b"out of bound")),
                    ("unused", '{slots: [], nights: 0}', {"x": {"nights": 0, "slots": []}}, None),
                    ("missing input", '{slots: [{day: 1}]}', None,
                     (b"requires a supplied integer: nights", b"non-concrete value nights")),
                ):
                    install(fixture("x: " + meet(body, reverse), definitions))
                    probe(("dependent tail", label, reverse, overlay_first), expected, marker=marker)

        for reverse in (False, True):
            definition = ('#Room: {\n nights: int\n'
                          ' slots: [...(#Activity & {day: <=LastDay})]\n'
                          ' let LastDay = nights + 1\n}\n#Activity: {day: int & >=1}')
            for label, body, expected, marker in (
                ("let not exported", '{slots: [{day: 4}], nights: 3}',
                 {"x": {"slots": [{"day": 4}], "nights": 3}}, None),
                ("offset bound enforced", '{slots: [{day: 4}], nights: 2}', None,
                 (b"conflicting integer bounds", b"out of bound")),
                ("unused offset", '{slots: [], nights: 9223372036854775807}',
                 {"x": {"slots": [], "nights": MAX}}, None),
            ):
                install(fixture("x: " + meet(body, reverse), definition))
                probe((label, reverse), expected, marker=marker)
            install(fixture("x: " + meet('{slots: [{day: 1}], nights: 9223372036854775807}', reverse), definition))
            if native_controls:
                probe(("demanded overflow", reverse), tools=(rust,),
                      marker=b"addition exceeds signed 64-bit range")
                probe(("upstream unbounded integer offset", reverse),
                      {"x": {"slots": [{"day": 1}], "nights": MAX}}, tools=(cue,))

        for reverse in (False, True):
            for constraint in ("int & >=1 & <=21", "(>=1 & <=21) & int", "int & >0 & <22"):
                definition = (f'#Room: {{nights: {constraint}, let LastDay = nights + 1, '
                              'slots: [...(#Activity & {day: <=LastDay})]}\n#Activity: {day: int & >=1}')
                for nights, day, category in ((1, 2, "success"), (21, 22, "success"),
                                              (0, 1, "source range"), (22, 1, "source range"),
                                              (21, 23, "tail range")):
                    body = '{slots: [{day: %d}], nights: %d}' % (day, nights)
                    install(fixture("x: " + meet(body, reverse), definition))
                    label = ("constrained offset source", constraint, category, nights, day, reverse)
                    if category == "success":
                        probe(label, {"x": {"nights": nights, "slots": [{"day": day}]}})
                    else:
                        probe(label, marker=(b"conflicting integer bounds",
                                            b"x.nights:" if category == "source range" else b"x.slots.0.day:"))

        for reverse in (False, True):
            body = 'x: ' + meet('{nights: 3, slots: [{"End": 4}]}', reverse)
            for label in ('"End"', 'End'):
                source = ('#Activity: {"End": int}\n#Room: {nights: int, let End = nights + 1, '
                          f'slots: [...(#Activity & {{{label}: <=End}})]}}')
                install(fixture(body, source))
                if label == 'End':
                    probe(("let shadowed by identifier", reverse),
                          marker=(b"dependent tail bound requires", b"cannot have both alias and field"))
                else:
                    probe(("quoted label does not shadow let", reverse),
                          {"x": {"nights": 3, "slots": [{"End": 4}]}})

        install(fixture("x: " + meet('{slots: [{day: 4}], nights: 3}'),
                        '#Room: {"nights": int, let LastDay = nights + 1, '
                        'slots: [...(#Activity & {day: <=LastDay})]}\n#Activity: {day: int}'))
        probe("quoted label is not a lexical binding",
              marker=(b"requires an unquoted outer field", b'reference "nights" not found'))

        # Discover platform before policy to exercise a shared dependency
        # whose discovery ID precedes the importing provider's ID.
        platform = (Path(__file__).resolve().parent / "vacation/platform/policy.cue").read_text(
            encoding="utf-8")
        for reverse in (False, True):
            for rate, marker in ((0, None), (40000, None), (40001, (b"conflicting integer bounds", b"out of bound"))):
                candidate = f'{{lodging: {{nightlyCents: {rate}}}}}'
                body = ('import (\n'
                        f'  base "{MODULE}/platform"\n  p "{MODULE}/policy"\n)\n'
                        'floor: base.#NightlyRate & 0\n'
                        'x: ' + meet(candidate, reverse) + '\n')
                install(fixture("", "", {
                    "client/a.cue": "package client\n" + body,
                    "policy/a.cue": "package policy\n",
                    "policy/z.cue": (f'package policy\nimport limits "{MODULE}/platform"\n'
                                     '#Room: {lodging: {nightlyCents: limits.#NightlyRate}}\n'),
                    "platform/policy.cue": platform,
                }))
                label = ("transitive platform constraint", reverse, rate)
                if marker:
                    probe(label, marker=marker)
                else:
                    probe(label, {"floor": 0, "x": {"lodging": {"nightlyCents": rate}}})

        for reverse in (False, True):
            for marked_first in (False, True):
                choice = '*"USD" | limits.#Currency' if marked_first else 'limits.#Currency | *"USD"'
                files = {
                    "policy/a.cue": (f'package policy\nimport limits "{MODULE}/platform"\n'
                                     f'#Room: {{trip: {{currency: {choice}}}}}\n'),
                    "platform/policy.cue": platform,
                }
                for candidate, expected, marker in (
                    ('{trip: {}}', 'USD', None),
                    ('{}', 'USD', None),
                    ('{trip: {currency: "EUR"}}', 'EUR', None),
                    ('{trip: {currency: "GBP"}}', None,
                     (b"conflicting string alternatives", b"conflicting values")),
                    ('{trip: {currency: 1}}', None,
                     (b"conflicting value types", b"mismatched types")),
                    ('{trip: close({})}', None, b"field not allowed"),
                ):
                    install(fixture('x: ' + meet(candidate, reverse), '', files))
                    label = ("preferred record field", reverse, marked_first, candidate)
                    if marker:
                        probe(label, marker=marker)
                    else:
                        probe(label, {"x": {"trip": {"currency": expected}}})

        for reverse in (False, True):
            for options in ('"train" | "car" | "flight"', '"flight" | ("train" | "car")'):
                definition = '#Room: {transport: {mode: ' + options + ', cents: int & >=0}}'
                for mode in ("train", "car", "flight", "boat", 1, None):
                    data = {"cents": 123}
                    if mode is not None:
                        data["mode"] = mode
                    candidate = {"transport": data}
                    install(fixture("x: " + meet(json.dumps(candidate), reverse), definition))
                    label = ("literal modes", reverse, options, mode)
                    if mode in ("train", "car", "flight"):
                        probe(label, {"x": candidate})
                    elif mode is None:
                        probe(label, marker=(b"incomplete string alternatives", b"incomplete value"))
                    elif mode == 1:
                        probe(label, marker=(b"conflicting value types", b"mismatched types"))
                    else:
                        probe(label, marker=(b"conflicting string alternatives", b"conflicting values"))

        for reverse in (False, True):
            for constraint, forbidden in ((r'string & !=""', ''), (r'!="\u0061" & string', 'a')):
                definition = '#Room: {lodging: {name: ' + constraint + '}}'
                for name, expected, marker in (
                    ('inn', {"x": {"lodging": {"name": "inn"}}}, None),
                    (forbidden, None, (b"excluded string value: lodging.name", b"out of bound")),
                    (1, None, (b"conflicting value types", b"mismatched types")),
                    (None, None, (b"incomplete string exclusion", b"incomplete value")),
                ):
                    fields = {} if name is None else {"name": name}
                    install(fixture("x: " + meet(json.dumps({"lodging": fields}), reverse), definition))
                    probe(("string exclusion", reverse, constraint, name), expected, marker=marker)

        # Resolve a same-package record declared later in a sibling file.
        # Its integer leaf flows through the actual platform provider.
        named_lodging = {
            "policy/z.cue": (f'package policy\nimport limits "{MODULE}/platform"\n'
                             '#Lodging: {nightlyCents: limits.#NightlyRate, kind: "hotel"}\n'),
            "platform/policy.cue": platform,
        }
        for reverse in (False, True):
            for candidate, expected, marker in (
                ('{lodging: {nightlyCents: 240}}',
                 {"x": {"lodging": {"nightlyCents": 240, "kind": "hotel"}}}, None),
                ('{lodging: {nightlyCents: 40001}}', None,
                 (b"conflicting integer bounds", b"out of bound")),
                ('{lodging: {nightlyCents: 240, extra: true}}', None, b"field not allowed"),
                ('{}', None, (b"requires a concrete scalar", b"incomplete value")),
            ):
                install(fixture("x: " + meet(candidate, reverse),
                                '#Room: {lodging: #Lodging}', named_lodging))
                probe(("local record field", reverse, candidate), expected, marker=marker)
        install(fixture("x: " + meet("{}"), '#Room: {lodging: #Missing}'))
        probe("unknown local record field target",
              marker=(b"undefined local definition #Missing", b'reference "#Missing" not found'))

        if native_controls:
            # Provider root, four definitions, and three references: 8 + 4*N
            # after charging the target leaves and each one-hop copy.
            # Use a separate small export to isolate provider accounting from
            # the entry-side allowance, which cannot copy this large record.
            for count in (46, 47):
                lodging = {f"v{i}": i for i in range(count)}
                install(fixture("x: p.#Small",
                                '#Small: 7\n#Other: 8\n#Room: {a: #Lodging, b: #Lodging, c: #Lodging}\n#Lodging: ' + json.dumps(lodging)))
                expected = {"x": 7}
                probe(("local field provider cap upstream", count), expected, tools=(cue,))
                if count == 46:
                    probe("local field provider cap inclusive", expected, tools=(rust,))
                else:
                    probe("local field provider cap exceeded", tools=(rust,),
                          marker=b"after local field expansion")

            for count in (38, 39):
                supplied = {f"v{i}": i for i in range(count)}
                fields = ", ".join(f"{name}: limits.#NightlyRate" for name in supplied)
                install(fixture("x: " + meet(json.dumps(supplied)), "", {
                    "policy/a.cue": (f'package policy\nimport limits "{MODULE}/platform"\n'
                                     + '#Room: {' + fields + '}\n'),
                    "platform/policy.cue": platform,
                }))
                probe(("provider leaf expansion upstream", count), {"x": supplied}, tools=(cue,))
                if count == 38:
                    # Provider admission fits, but importing and refining the
                    # full record is a separate entry-side expansion limit.
                    probe("provider leaf expansion fits", tools=(rust,),
                          marker=b"after definition expansion")
                else:
                    probe("provider leaf expansion over cap", tools=(rust,),
                          marker=b"after imported field expansion")

            # Linked work from an earlier file must not consume the raw
            # allowance of a later sibling (and reversing files changes neither).
            imported = (f'package policy\nimport limits "{MODULE}/platform"\n'
                        + '#Room: {' + ', '.join(f'v{i}: limits.#NightlyRate' for i in range(25)) + '}\n')
            small = 'package policy\n#Small: 7\n#Other: 8\n'
            for first, second in ((imported, small), (small, imported)):
                install(fixture('x: p.#Small', '', {
                    'policy/a.cue': first, 'policy/b.cue': second,
                    'platform/policy.cue': platform,
                }))
                probe('source ledger independent of earlier links', {'x': 7})

            # Three tail copies and three scalar definitions give 12 + 4*N.
            for count in (45, 46):
                record = json.dumps({f"v{i}": i for i in range(count)})
                install(fixture("x: " + meet("{}"),
                                '#A: 0\n#B: 0\n#C: 0\n#Activity: ' + record +
                                '\n#Room: {slots: [...#Activity], extra: [...#Activity], other: [...#Activity]}'))
                probe(("local tail provider cap upstream", count),
                      {"x": {"slots": [], "extra": [], "other": []}}, tools=(cue,))
                if count == 45:
                    # Even a dormant tail pays the entry's definition-copy charge.
                    probe("local tail fits provider but not entry", tools=(rust,),
                          marker=b"after definition expansion")
                else:
                    probe("local tail provider over cap", tools=(rust,),
                          marker=b"after local tail expansion")

            # The whole provider allowance is shared even across sibling files.
            for count in (127, 128):
                definitions = [f"#D{i}: {i}" for i in range(count)]
                install(fixture("x: p.#D0", "\n".join(definitions[:63]), {
                    "policy/b.cue": "package policy\n" + "\n".join(definitions[63:126]) + "\n",
                    "policy/c.cue": "package policy\n" + "\n".join(definitions[126:]) + "\n",
                }))
                if count == 127:
                    probe("provider shares exactly 128 nodes", {"x": 0})
                else:
                    probe("provider sibling budget exhausted", tools=(rust,),
                          marker=b"provider exceeds 128 expression nodes")

            # Six fixed nodes plus six per item: two candidate nodes, a
            # three-node record tail, and the meet on its supplied leaf.
            for reverse in (False, True):
                for count in (9, 10):
                    items = [{"n": i} for i in range(count)]
                    value = "{slots: " + json.dumps(items) + "}"
                    answer = {"x": {"slots": [dict(item, tag="room") for item in items]}}
                    install(fixture("x: " + meet(value, reverse),
                                    '#Room: {slots: [...{n: int, tag: "room"}]}'))
                    probe(("record tail cap upstream", count, reverse), answer, tools=(cue,))
                    if count == 9:
                        probe(("record tail below cap", reverse), answer, tools=(rust,))
                    else:
                        probe(("record tail exceeds cap", reverse), tools=(rust,),
                              marker=b"after record refinement")

            # Six fixed nodes, plus five per item (datum, three-node tail,
            # and meet). The first tail is already charged in the definition.
            for reverse in (False, True):
                for count in (11, 12):
                    items = list(range(count))
                    install(fixture("x: " + meet("{slots: " + json.dumps(items) + "}", reverse),
                                    "#Room: {slots: [...int & >=0]}"))
                    probe(("tail cap upstream", count, reverse),
                          {"x": {"slots": items}}, tools=(cue,))
                    if count == 11:
                        probe(("tail cap below limit", reverse), {"x": {"slots": items}}, tools=(rust,))
                    else:
                        probe(("tail cap exceeded", reverse), tools=(rust,),
                              marker=b"after record refinement")

            # Small candidate, large tail: raw provider serialization fits,
            # but repeated copies can exhaust the shared byte ledger first.
            tail = json.dumps("t" * 220_000)
            for count, marker in ((4, b"conflicting string values"),
                                  (5, b"package definition expansion exceeds 1 MiB")):
                record = "{slots: " + json.dumps(["x"] * count) + "}"
                install(fixture("x: " + meet(record, False), "#Room: {slots: [..." + tail + "]}"))
                probe(("tail copy byte charge", count), tools=(rust,), marker=marker)

            # One record and one list on each side, plus the package root
            # and original meet: six fixed nodes and three per matched item.
            for reverse in (False, True):
                for count in (19, 20):
                    items = list(range(count))
                    record = "{slots: " + json.dumps(items) + "}"
                    install(fixture("x: " + meet(record, reverse), "#Room: " + record))
                    probe(("list charge upstream", count, reverse),
                          {"x": {"slots": items}}, tools=(cue,))
                    if count == 19:
                        probe(("list charge below cap", reverse),
                              {"x": {"slots": items}}, tools=(rust,))
                    else:
                        probe(("list charge exceeds cap", reverse), tools=(rust,),
                              marker=b"after record refinement")

            for reverse in (False, True):
                for count in (57, 58):
                    record = {"v0": 0, "branch": {f"v{i}": i for i in range(1, count)}}
                    # Four fixed roots, one candidate scalar, one nested
                    # provider root, all provider scalars, and one leaf meet.
                    # The omitted recursive subtree must still be charged.
                    install(fixture("x: " + meet("{v0: 0}", reverse),
                                    "#Room: " + json.dumps(record)))
                    probe(("recursive node cap upstream", count, reverse),
                          {"x": record}, tools=(cue,))
                    if count == 57:
                        probe(("recursive node cap inclusive", reverse),
                              {"x": record}, tools=(rust,))
                    else:
                        probe(("recursive node cap exceeded", reverse),
                              tools=(rust,), marker=b"after record refinement")

            for reverse in (False, True):
                for count in (58, 59):
                    record = {f"v{i}": i for i in range(count)}
                    # Only the supplied leaf adds a meet. Charge every provider
                    # leaf even when the open candidate omits it.
                    install(fixture("x: " + meet("{v0: 0}", reverse),
                                    "#Room: " + json.dumps(record)))
                    probe(("open candidate node cap upstream", count, reverse),
                          {"x": record}, tools=(cue,))
                    if count == 58:
                        probe(("open candidate node cap inclusive", reverse),
                              {"x": record}, tools=(rust,))
                    else:
                        probe(("open candidate node cap exceeded", reverse),
                              tools=(rust,), marker=b"after record refinement")

            # Four fixed nodes plus three per label: the schema and datum
            # leaves, and the new conjunction. Raw parse and substitution
            # alone still fit at 21 labels.
            for reverse in (False, True):
                for count in (20, 21):
                    record = {f"v{i}": i for i in range(count)}
                    value = f"close({json.dumps(record)})"
                    install(fixture("x: " + meet(value, reverse), "#Room: " + value))
                    probe(("record node cap upstream", count, reverse), {"x": record},
                          tools=(cue,))
                    if count == 20:
                        probe(("record node cap inclusive", reverse), {"x": record},
                              tools=(rust,))
                    else:
                        probe(("record node cap exceeded", reverse), tools=(rust,),
                              marker=b"after record refinement")

            # Public upstream success establishes that these are deliberate
            # native exclusions, not malformed CUE or accidental conflicts.
            def exclusion(label, body, definition, answer, marker, extra=None):
                install(fixture(body, definition, extra))
                probe((label, "upstream control"), answer, tools=(cue,))
                probe((label, "native exclusion"), tools=(rust,), marker=marker)

            for constraint in (">=1 & <=21", "int & 3"):
                exclusion(("let source outside integer-bound profile", constraint),
                          "x: " + meet("{nights: 3, slots: [{day: 4}]}"),
                          f'#Room: {{nights: {constraint}, let LastDay = nights + 1, '
                          'slots: [...(#Activity & {day: <=LastDay})]}\n#Activity: {day: int}',
                          {"x": {"nights": 3, "slots": [{"day": 4}]}},
                          b"requires an unquoted outer field constrained by int")

            exclusion("bare reference", "x: p.#Room", '#Room: close({"value": 1})',
                      {"x": {"value": 1}}, b"requires a direct closed record meet")
            for expression in ("1 + 1", "int & 2", "_ & 2"):
                answer = 2
                for reverse in (False, True):
                    exclusion(("computed/abstract candidate", expression, reverse),
                              "x: " + meet(f'close({{"value": {expression}}})', reverse),
                              '#Room: close({"value": int})', {"x": {"value": answer}},
                              b"record candidate requires scalar literals")
            for expression, native_marker in (
                ('[2]', b"conflicting value types"),
                ('close({"nested": 2})', b"conflicting value types"),
            ):
                for reverse in (False, True):
                    install(fixture(
                        "x: " + meet(f'close({{"value": {expression}}})', reverse),
                        '#Room: close({"value": int})'))
                    probe(("container candidate", expression, reverse),
                          marker=(native_marker, b"mismatched types"))
            for label, definition in (
                ("computed list element", '#Room: {value: {nested: [1 + 1]}}'),
                ("list-valued tail", '#Room: {value: [...[int]]}'),
                ("typed list inside record tail", '#Room: {value: [...{n: [...int]}]}'),
                ("bound tail without int", '#Room: {value: [...>=0]}'),
                ("computed provider", '#Room: close({"value": 1 + 1})'),
                ("duplicate labels", '#Room: close({"value": 2, "value": 2})'),
                ("nonregular label", '#Room: close({"bad-label": 2})'),
            ):
                # Whole-provider admission includes unused definitions.
                exclusion(label, "x: p.#Scalar", "#Scalar: 1\n" + definition,
                          {"x": 1}, b"unsupported record definition")
            exclusion("nested computed leaf", "x: p.#Scalar",
                      '#Scalar: 1\n#Room: {value: {nested: 1 + 1}}', {"x": 1},
                      b"unsupported record definition")
            for label, overlay in (("unknown field", "{extra: <=5}"),
                                   ("closed overlay", 'close({"day": <=5})'),
                                   ("multiple bounds", "{day: <=5 & >0}")):
                exclusion(label, "x: " + meet("{}"),
                          f"#Room: {{slots: [...(#Activity & {overlay})]}}\n#Activity: {{day: int}}",
                          {"x": {"slots": []}}, b"requires an open single-field integer bound")
            exclusion("computed threshold", "x: " + meet("{slots: [{day: 4}], nights: 3}"),
                      '#Room: {nights: int, slots: [...(#Activity & {day: <=(nights + 1)})]}\n'
                      '#Activity: {day: int}', {"x": {"nights": 3, "slots": [{"day": 4}]}},
                      b"requires an open single-field integer bound")
            exclusion("local field alias chain", "x: " + meet("{}"),
                      '#Room: {lodging: #ZAlias}\n#ZAlias: #Lodging\n#Lodging: {n: 1}',
                      {"x": {"lodging": {"n": 1}}}, b"must name an inline record definition")
            exclusion("local tail alias chain", "x: " + meet("{slots: [{n: 2}]}"),
                      '#Room: {slots: [...#ZAlias]}\n#ZAlias: #Activity\n#Activity: {n: int}',
                      {"x": {"slots": [{"n": 2}]}}, b"must name an inline record definition")
            for options in ('"train" | "train"', '"train" | "car" | "flight" | "boat"',
                            '*"train" | "car"', '"train" | 1'):
                exclusion(("out-of-profile string choices", options),
                          'x: ' + meet('{mode: "train"}'),
                          '#Room: {mode: ' + options + '}', {"x": {"mode": "train"}},
                          b"unsupported record definition")
            for constraint in ('!="x"', 'string & !="x" & !="z"'):
                exclusion(("string exclusion outside profile", constraint),
                          'x: ' + meet('{name: "inn"}'), '#Room: {name: ' + constraint + '}',
                          {"x": {"name": "inn"}}, b"unsupported record definition")
            exclusion("record disjunction", "x: p.#Scalar",
                      '#Scalar: 1\n#Room: close({"value": 1}) | close({"value": 2})',
                      {"x": 1}, b"unsupported scalar definition")
            exclusion("provider imports a concrete scalar", 'x: p.#Room & close({"value": 2})',
                      '#Room: close({"value": 2})', {"x": {"value": 2}},
                      b"provider record fields can import only integer constraints", {
                          "policy/a.cue": f'package policy\nimport q "{MODULE}/other"\n'
                                          '#Room: close({"value": q.#Scalar})\n',
                          "other/a.cue": "package other\n#Scalar: 2\n",
                      })
    print("Record link CLI proof verified" if native_controls else
          "Record link upstream controls verified")


if __name__ == "__main__":
    check(*sys.argv[1:])
