"""Exercise package loading and source-scope admission through both public CLIs."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


GO_EXPORT = b'{\n    "name": "museum",\n    "nights": 2,\n    "cost": 30000\n}\n'
NATIVE_EXPORT = b'{"cost":30000,"name":"museum","nights":2}\n'


def require(ok, result):
    if not ok:
        raise ValueError(result)


def write_language(root, version):
    (root / "cue.mod/module.cue").write_text(
        f'module: "example.org/package-probe@v0"\nlanguage: version: "{version}"\n',
        encoding="utf-8",
    )


@contextmanager
def trip_fixture(*tools):
    for tool in map(Path, tools):
        require(tool.is_absolute() and tool.is_file() and os.access(tool, os.R_OK | os.X_OK),
                f"expected an absolute path to a readable executable: {tool}")
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        (root / "home").mkdir()
        (root / "cue.mod").mkdir()
        package = root / "trip"
        package.mkdir()
        (package / "b.cue").write_text('package trip\nnights: 2\ncost: 15000 * 2\n', encoding="utf-8")
        (package / "a.cue").write_text('package trip\nname: "museum"\nnights: 2\n', encoding="utf-8")
        (package / "empty.cue").write_text('package trip\n', encoding="utf-8")
        env = {"HOME": str(root / "home"), "PATH": "/nonexistent", "CUE_REGISTRY": "none"}

        def run(tool, cwd, *args):
            return subprocess.run([tool, *args], cwd=cwd, env=env, capture_output=True,
                                  stdin=subprocess.DEVNULL, timeout=10, check=False)

        yield root, package, run


def check_go_version(run, root, cue, *, executable, language):
    proc = run(cue, root, "version")
    lines = proc.stdout.splitlines()
    expected = [f"cue version {executable}".encode(), f"CUE language version {language}".encode()]
    reported = [line for line in lines if line.startswith((b"cue version ", b"CUE language version "))]
    require(proc.returncode == 0 and not proc.stderr and lines[:1] == expected[:1]
            and reported == expected, ("unexpected Go CUE version/setup", expected, proc))


def check_language_rows(run, root, tool, export_stdout, rows):
    for version, category in rows:
        write_language(root, version)
        for args in (("export", "./trip"), ("vet", "-c", "./trip")):
            proc = run(tool, root, *args)
            if category is None:
                stdout = export_stdout if args[0] == "export" else b""
                ok = (proc.returncode, proc.stdout, proc.stderr) == (0, stdout, b"")
            else:
                # Native prefixes the module diagnostic with a path and byte offset.
                lines = proc.stderr.splitlines()
                ok = (proc.returncode == 1 and not proc.stdout and len(lines) == 1
                      and (lines[0] == category or lines[0].endswith(b": " + category)))
            require(ok, ("module language", version, category, proc))


def go_too_new(version, ceiling):
    return (f'language version "{version}" declared in module.cue is too new '
            f'for current language version "{ceiling}"').encode()


def check_native_language(run, root, rust):
    # These expectations are independent of the Go executable and its ceiling.
    check_language_rows(run, root, rust, NATIVE_EXPORT, (
        ("v0.14.0", None),
        ("v0.16.1", None),
        *((version, (f"unsupported module language version {version}; "
                     "maximum supported is v0.16.1").encode())
          for version in ("v0.16.2", "v0.17.0", "v0.18.0", "v0.18.1")),
        ("v0.016.1", b"expected canonical language vX.Y.Z"),
    ))


def check_reviewed_go_language(run, root, cue):
    check_go_version(run, root, cue, executable="(devel)", language="v0.16.1")
    check_language_rows(run, root, cue, GO_EXPORT, (
        ("v0.14.0", None),
        ("v0.16.1", None),
        *((version, go_too_new(version, "v0.16.1"))
          for version in ("v0.16.2", "v0.17.0", "v0.18.0", "v0.18.1")),
    ))


def check(rust, cue):
    with trip_fixture(rust, cue) as (root, package, run):
        check_reviewed_go_language(run, root, cue)
        check_native_language(run, root, rust)
        write_language(root, "v0.14.0")
        expected = {"name": "museum", "nights": 2, "cost": 30000}
        for tool in (rust, cue):
            for cwd, target in ((root, ("./trip",)), (package, ())):
                proc = run(tool, cwd, "export", *target, "--out", "json")
                require(proc.returncode == 0 and not proc.stderr, proc)
                require(json.dumps(json.loads(proc.stdout), sort_keys=True) ==
                        json.dumps(expected, sort_keys=True), proc)
            for cwd, args in ((root, ("vet", "-c", "./trip")), (package, ("vet",))):
                proc = run(tool, cwd, *args)
                require((proc.returncode, proc.stdout, proc.stderr) == (0, b"", b""), proc)

        package_invocations = (
            (root, ("export", "./trip"), ("vet", "-c", "./trip")),
            (package, ("export",), ("vet",)),
        )

        def package_outcome(result, args, output, rejection=None):
            if rejection:
                require(result.returncode != 0 and not result.stdout and
                        all(marker in result.stderr for marker in rejection), result)
            elif args[0] == "export":
                require(result.returncode == 0 and not result.stderr and
                        json.loads(result.stdout) == output, result)
            else:
                require((result.returncode, result.stdout, result.stderr) == (0, b"", b""), result)

        policy = root / "policy.cue"
        for name in ("trip", "other"):
            policy.write_text(f"package {name}\nnights: >=3\n", encoding="utf-8")
            for cwd, export, vet in package_invocations:
                for tool in (rust, cue):
                    rejection = None
                    if name == "trip":
                        rejection = ((b"unsupported ancestor source for package trip", b"policy.cue")
                                     if tool == rust else (b"nights", b"out of bound", b"policy.cue"))
                    for args in (export, vet):
                        package_outcome(run(tool, cwd, *args), args, expected, rejection)
        policy.unlink()

        for filename in ("features_test.cue", "features_tool.cue", "features.cue"):
            feature = package / filename
            ordinary = filename == "features.cue"
            for field in ("debug: true", "nights: 9"):
                feature.write_text(f"package trip\n{field}\n", encoding="utf-8")
                conflict = ordinary and field == "nights: 9"
                output = dict(expected, debug=True) if ordinary else expected
                for cwd, export, vet in package_invocations:
                    for tool in (rust, cue):
                        rejection = None
                        if conflict:
                            rejection = ((b"conflicting integer values 2 and 9",) if tool == rust
                                         else (b"conflict", b"nights"))
                        for args in (export, vet):
                            package_outcome(run(tool, cwd, *args), args, output, rejection)
            if not ordinary:
                # Preserve the native explicit-file profile; this isn't a parity claim.
                feature.write_text("debug: true\n", encoding="utf-8")
                args = ("export", filename)
                package_outcome(run(rust, package, *args), args, {"debug": True})
            feature.unlink()

        for left, right in ((2, 3), (3, 2)):
            (package / "a.cue").write_text(f"package trip\nnights: {left}\n", encoding="utf-8")
            (package / "b.cue").write_text(f"package trip\nnights: {right}\n", encoding="utf-8")
            for tool in (rust, cue):
                for args in (("export", "./trip"), ("vet", "-c", "./trip")):
                    proc = run(tool, root, *args)
                    require(proc.returncode == 1 and not proc.stdout and b"conflict" in proc.stderr, proc)
        for source, marker in (
            ('package trip\nimport "list"\nnights: 2\n', b"unused import list"),
            ('package trip\nnights: 1+1\n', b"requires scalar literals"),
            ('package wrong\nnights: 2\n', b"expected package wrong, found trip"),
        ):
            (package / "a.cue").write_text(source, encoding="utf-8")
            proc = run(rust, root, "export", "./trip")
            require(proc.returncode == 1 and not proc.stdout and marker in proc.stderr, proc)

        (package / "b.cue").write_text("package trip\n", encoding="utf-8")
        for alias, declaration in (("list", '"list"'), ("mathlist", 'mathlist "list"')):
            (package / "a.cue").write_text(
                f'package trip\nimport {declaration}\n'
                f'zero: {alias}.Sum([])\nnet: {alias}.Sum([9, -4, 2])\n'
                f'edge: {alias}.Sum([9223372036854775807, 1, -1])\n', encoding="utf-8")
            for tool in (rust, cue):
                proc = run(tool, root, "export", "./trip", "--out", "json")
                require(proc.returncode == 0 and not proc.stderr, proc)
                require(json.loads(proc.stdout) == {"zero": 0, "net": 7, "edge": 9223372036854775807}, proc)
                proc = run(tool, root, "vet", "-c", "./trip")
                require((proc.returncode, proc.stdout, proc.stderr) == (0, b"", b""), proc)
        for expression, marker in (
            ('list.Sum([1, "2"])', b"integer literals"),
            ('list.Sum([9223372036854775807, 1])', b"signed 64 bits"),
            ('list.Sum([1 + 2])', b"integer literals"),
        ):
            (package / "a.cue").write_text(f'package trip\nimport "list"\na: {expression}\n', encoding="utf-8")
            for args in (("export", "./trip"), ("vet", "-c", "./trip")):
                proc = run(rust, root, *args)
                require(proc.returncode != 0 and not proc.stdout and marker in proc.stderr, proc)
        (package / "b.cue").write_text("package trip\nother: list.Sum([1])\n", encoding="utf-8")
        (package / "a.cue").write_text('package trip\nimport "list"\na: list.Sum([2])\n', encoding="utf-8")
        for tool in (rust, cue):
            proc = run(tool, root, "export", "./trip")
            require(proc.returncode != 0 and not proc.stdout, proc)

        # Sibling ASTs fit independently but the combined program must not get
        # a fresh decoder budget for each file.
        for count in (63, 64):
            for name, indexes in (("a.cue", range(32)), ("b.cue", range(32, count))):
                (package / name).write_text("package trip\n" + "".join(
                    f"field{i}: {i}\n" for i in indexes), encoding="utf-8")
            for args in (("export", "./trip"), ("vet", "-c", "./trip")):
                proc = run(rust, root, *args)
                if count == 64:
                    require(proc.returncode == 1 and not proc.stdout and
                            b"exceeds 63 field declarations" in proc.stderr, proc)
                else:
                    require(proc.returncode == 0 and not proc.stderr, proc)
                    expected = {f"field{i}": i for i in range(count)}
                    require(json.loads(proc.stdout) == expected if args[0] == "export"
                            else not proc.stdout, proc)
        (package / "a.cue").write_text("package trip\na: 1 + 2\n", encoding="utf-8")
        proc = run(rust, root, "export", "./trip")
        require(proc.returncode == 0 and not proc.stderr and json.loads(proc.stdout)["a"] == 3, proc)
        (package / "b.cue").write_text("package trip\n" + "".join(
            f"field{i}: {i}\n" for i in range(62)), encoding="utf-8")
        proc = run(rust, root, "export", "./trip")
        require(proc.returncode == 1 and not proc.stdout and b"exceeds 64 expression nodes" in proc.stderr, proc)


    check_shadowing(rust, cue)


def check_shadowing(rust, cue):
    def probe(label, files, *, expected=None, native_error=None, go_error=None):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            env = {"HOME": scratch, "PATH": "/nonexistent", "CUE_REGISTRY": "none"}
            sources = {"cue.mod/module.cue": 'module: "example.org/shadow@v0"\n'
                       'language: version: "v0.16.1"\n', **files}
            for name, text in sources.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            for tool, error in ((rust, native_error), (cue, go_error)):
                for command in (("export", "./client"), ("vet", "-c", "./client")):
                    result = subprocess.run([tool, *command], cwd=root, env=env,
                                            capture_output=True, timeout=10, check=False)
                    if error is not None:
                        ok = (result.returncode == 1 and not result.stdout
                              and all(token in result.stderr for token in error))
                    elif command[0] == "export":
                        ok = (result.returncode == 0 and not result.stderr
                              and json.loads(result.stdout) == expected)
                    else:
                        ok = (result.returncode, result.stdout, result.stderr) == (0, b"", b"")
                    if not ok:
                        raise ValueError(label, result)

    def entry(a, b):
        return {f"client/{name}.cue": f"package client\n{text}\n"
                for name, text in (("a", a), ("b", b))}

    def client_match(definition, candidate, *, siblings="", provider_header=""):
        return {
            **entry('import "example.org/shadow/policy"\nx: policy.#R & ' + candidate, siblings),
            "policy/record.cue": f"package policy\n{provider_header}#R: {definition}\n",
        }

    def shadow(name):
        return (b"unsupported use of shadowed predeclared name " + name,)

    for reverse in (False, True):
        def order(pair):
            return pair[::-1] if reverse else pair

        probe(("package sibling conflict", reverse),
              entry(*order(("int: 1", "value: int & 2"))),
              native_error=shadow(b"int"), go_error=(b"value: conflicting values 1 and 2",))
        probe(("valid upstream lexical reference (not native parity)", reverse),
              entry(*order(("int: 1", "value: int & 1"))),
              expected={"int": 1, "value": 1}, native_error=shadow(b"int"))
        probe(("provider record conflict", reverse),
              client_match("{" + ", ".join(order(("int: 1", "value: int"))) + "}", "{value: 2}"),
              native_error=shadow(b"int"), go_error=(b"x.value: conflicting values 1 and 2",))

    probe("sibling call shadow", entry("len: 7", "value: len([1])"),
          native_error=shadow(b"len"), go_error=(b"value: cannot call non-function len",))
    probe("harmless name and string", entry('int: 1\ntext: "int"', "value: 2"),
          expected={"int": 1, "text": "int", "value": 2})
    probe("quoted close label", entry("", 'value: close({"len": 7, "n": len([1])}).n'),
          expected={"value": 1})
    for label in ('int', '"int"'):
        probe(("root embedding is not a file binding", label),
              entry("{" + label + ": 1}", "value: int & 2"), expected={"int": 1, "value": 2})
    probe("same-package ancestor still rejected", {**entry("", "value: int & 2"),
                                                   "ancestor.cue": "package client\nint: 1\n"},
          native_error=(b"unsupported ancestor source for package client", b"ancestor.cue"),
          go_error=(b"value: conflicting values 1 and 2",))
    probe("different-package ancestor is not a binder", {**entry("", "value: int & 2"),
                                                          "ancestor.cue": "package other\nint: 1\n"},
          expected={"value": 2})

    probe("outer bare binding reaches nested list record",
          client_match("{int: 1, items: [{value: int}]}", "{items: [{value: 2}]}"),
          native_error=shadow(b"int"), go_error=(b"x.items.0.value: conflicting values 1 and 2",))
    probe("a nested binding does not escape to its sibling",
          client_match("{metadata: {int: 1}, value: int}", "{value: 2}"),
          expected={"x": {"metadata": {"int": 1}, "value": 2}})
    probe("quoted bare label does not bind", client_match(r'{"\u0069nt": 1, value: int}', "{value: 2}"),
          expected={"x": {"int": 1, "value": 2}})
    probe("unused builtin-labelled field in a dependent record",
          client_match("{bool: 1, let End = nights + 1, nights: int, "
                       "days: [...(#Day & {n: <=End})]}\n#Day: {n: int}",
                       "{nights: 2, days: [{n: 3}]}"),
          expected={"x": {"bool": 1, "nights": 2, "days": [{"n": 3}]}})
    probe("unused tail still checks enclosing scope",
          client_match("{int: 1, items: [...int]}", "{items: []}"),
          expected={"x": {"int": 1, "items": []}}, native_error=shadow(b"int"))
    probe("entry names do not capture linked provider types",
          client_match("{value: int}", "{value: 2}", siblings="int: 1"),
          expected={"int": 1, "x": {"value": 2}})

    sums = 'import nums "list"\nvalue: nums.Sum([2])'
    probe("sibling predeclared shadow in importing package",
          entry(sums + "\nbound: int & 2", "int: 1"),
          native_error=shadow(b"int"), go_error=(b"bound: conflicting values 1 and 2",))
    probe("sibling label does not shadow qualified file import", entry(sums, "nums: 1"),
          expected={"nums": 1, "value": 2})
    probe("same-file import redeclaration", entry(sums + "\nnums: 1", ""),
          native_error=(b"unsupported redeclaration of file-local import alias nums",),
          go_error=(b"nums redeclared as imported package name",))
    probe("alias named as a builtin is file-local",
          entry('import int "list"\nsum: int.Sum([1])', "value: int & 2"),
          expected={"sum": 1, "value": 2})
    probe("alias hides builtin only in its declaring file",
          entry('import int "list"\nsum: int.Sum([1])\nvalue: int & 2', ""),
          native_error=shadow(b"int"), go_error=(b"value: conflicting values 2 and", b"mismatched types"))
    probe("lexical record binding hides a list alias",
          client_match("{nums: 1, nested: {value: nums.Sum([2])}}", "{}",
                       provider_header='import nums "list"\n'),
          native_error=(b"unsupported use of shadowed import alias nums",),
          go_error=(b'imported and not used: "list" as nums',))
    probe("quoted record label does not hide a list alias",
          client_match('{"nums": 1, nested: {value: nums.Sum([2])}}', "{}",
                       provider_header='import nums "list"\n'),
          expected={"x": {"nums": 1, "nested": {"value": 2}}})
    dep = 'import q "example.org/shadow/platform"\n'
    platform = {"platform/limit.cue": "package platform\n#N: int\n"}
    probe("lexical record binding hides a qualified definition alias",
          {**client_match("{q: 1, value: q.#N}", "{value: 2}", provider_header=dep), **platform},
          native_error=(b"unsupported use of shadowed import alias q",),
          go_error=(b'imported and not used: "example.org/shadow/platform" as q',))
    probe("quoted label does not hide a qualified definition alias",
          {**client_match('{"q": 1, value: q.#N}', "{value: 2}", provider_header=dep), **platform},
          expected={"x": {"q": 1, "value": 2}})


if __name__ == "__main__":
    check(*sys.argv[1:])
