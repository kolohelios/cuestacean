"""Independent packed-CLI proof for #326's bounded scalar-definition linker.

Run with absolute packaged Rust and pinned CUE paths: check(rust, cue).
No generated artifacts, source-tree runtime dependencies, network, or CUE fallback.
The unchanged imported_scalar_check.py vacation oracle remains upstream-only.
"""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


MODULE = "example.org/scalar-link"
MIN = -9223372036854775808
MAX = 9223372036854775807


def _exact(value):
    """Ignore JSON layout/key order only; bool is not an integer in this proof."""
    if isinstance(value, dict):
        return (dict, tuple(sorted((key, _exact(item)) for key, item in value.items())))
    if isinstance(value, list):
        return (list, tuple(map(_exact, value)))
    if type(value) not in (str, int, bool, type(None)):
        raise ValueError(("non-profile JSON value", value))
    return (type(value), value.encode("utf-8") if isinstance(value, str) else value)


def check(rust, cue):
    _check(rust, cue, native_controls=True)


def _check(rust, cue, *, native_controls):
    # Resolve before changing cwd; reject PATH lookups rather than accidentally
    # testing a host installation instead of the two supplied packed executables.
    for tool in (rust, cue):
        if not Path(tool).is_absolute() or not os.access(tool, os.R_OK | os.X_OK):
            raise ValueError("expected absolute readable executable: " + str(tool))
    with tempfile.TemporaryDirectory(prefix="scalar-link-") as scratch:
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
            return (f'package client\nimport {alias} "{MODULE}/{provider}"\n' + body + "\n")

        def fixture(body, definitions, extra=None):
            files = {"client/a.cue": client(body),
                     "policy/a.cue": "package policy\n" + definitions + "\n"}
            files.update(extra or {})
            return files

        def probe(label, expected=None, tools=None, marker=None, portable=False):
            for tool in tools or (rust, cue):
                # Same source inventory from explicit module-relative target and
                # implicit current package. Never concatenate sibling buffers.
                for cwd, target in ((root, ("./client",)), (root / "client", ())):
                    for command in (("export", *target, "--out", "json"),
                                    (("vet", "-c", *target) if target else ("vet",))):
                        result = run(tool, cwd, *command)
                        if expected is None:
                            # Bare upstream vet suppresses some category details
                            # (notably missing references) as "incomplete". Keep
                            # that cwd command, but require an explicit-target
                            # concrete-vet probe to expose the actual category.
                            if (tool == cue and command == ("vet",) and
                                    b"some instances are incomplete" in result.stderr):
                                require(result.returncode == 1 and not result.stdout,
                                        (label, "bare vet"), result)
                                result = run(tool, cwd, "vet", "-c", ".")
                            require(result.returncode == 1 and not result.stdout and
                                    bool(result.stderr) and
                                    (marker is None or
                                     (marker[0 if tool == rust else 1]
                                      if isinstance(marker, tuple) else marker) in result.stderr),
                                    (label, tool, cwd, command), result)
                            continue
                        require(result.returncode == 0 and not result.stderr,
                                (label, tool, cwd, command), result)
                        if command[0] == "vet":
                            require(not result.stdout, label, result)
                            continue
                        require(_exact(json.loads(result.stdout)) == _exact(expected), label, result)
                        if portable:
                            # Original producer bytes, not a Python reserialization,
                            # go to both JSON consumers, preserving i64s and UTF-8.
                            for consumer in (rust, cue):
                                copied = run(consumer, root, "export", "json:", "-",
                                             "--out", "json", data=result.stdout)
                                require(copied.returncode == 0 and not copied.stderr and
                                        _exact(json.loads(copied.stdout)) == _exact(expected),
                                        (label, "portable", tool, consumer), copied)

        provider_sums = ('import sums "list"\n'
                         '#Total: sums.Sum([12, -5, 3])\n'
                         '#Plan: {details: {cost: sums.Sum([8, 2]), empty: sums.Sum([])}}')
        for expression in ('p.#Plan & {}', '{} & p.#Plan'):
            install(fixture(f'total: p.#Total\nplan: {expression}', provider_sums))
            probe(("provider sums", expression), {
                "total": 10, "plan": {"details": {"cost": 10, "empty": 0}},
            })
        install(fixture("a: p.#T", '#T: 1', {
            "policy/b.cue": 'package policy\n#Other: list.Sum([2])\n',
            "policy/c.cue": 'package policy\nimport "list"\n#Used: list.Sum([])\n',
        }))
        probe("list alias is file-local", tools=(rust,))
        install(fixture("a: p.#T", 'import "list"\n#T: 1\n#Bad: {list: 0, v: list.Sum([1])}'))
        probe("provider list alias shadowed", tools=(rust,), marker=b"shadows import alias")
        install(fixture("a: p.#T", 'import "list"\n#T: 1\n#Bad: {v: list.Sum([1, "x"])}'))
        probe("unused provider definition still validated", tools=(rust,),
              marker=b"integer literals")
        probe("upstream defers unused provider definition", {"a": 1}, tools=(cue,))

        definitions = ('#Rate: int & >=0 & <=40000\n#Flag: bool\n#Text: string\n'
                       f'#Min: {MIN}\n#Max: {MAX}\n#Nil: null\n#Yes: true\n'
                       '#Word: "é 🦀 \\u0000 \\n \\""\n')
        # Each expected result is independently specified, not derived from the
        # provider AST or from an export used as a golden for the other CLI.
        for reverse in (False, True):
            def refine(name, literal):
                reference = "p.#" + name
                return f"{literal} & {reference}" if reverse else f"{reference} & {literal}"

            body = "\n".join(f"{field}: {expression}" for field, expression in (
                ("rate", refine("Rate", "12000")),
                ("zero", refine("Rate", "0")),
                ("high", refine("Rate", "40000")),
                ("flag", refine("Flag", "false")),
                ("text", refine("Text", '"12000"')),
                ("minimum", "p.#Min"), ("maximum", "p.#Max"),
                ("nil", "p.#Nil"), ("yes", "p.#Yes"), ("word", "p.#Word"),
            ))
            install(fixture(body, definitions))
            probe(("scalar", reverse), {
                "rate": 12000, "zero": 0, "high": 40000, "flag": False,
                "text": "12000", "minimum": MIN, "maximum": MAX,
                "nil": None, "yes": True, "word": 'é 🦀 \x00 \n "',
            }, portable=True)

        # Definitions in separate provider buffers; same alias spelling in two
        # client files intentionally binds to two distinct provider package IDs.
        install({
            "policy/a.cue": "package policy\n#One: 1\n",
            "policy/b.cue": "package policy\n#Two: 2\n",
            "other/a.cue": 'package other\n#One: "1"\n',
            "client/a.cue": client("a: p.#One\nb: p.#Two"),
            "client/b.cue": client("c: p.#One", provider="other"),
        })
        probe("file-local alias and cross-file definitions", {"a": 1, "b": 2, "c": "1"})
        install(fixture("a: p.#One", "#One: 1", {
            "client/b.cue": client("b: q.#One", alias="q"),
        }))
        probe("distinct aliases for one provider", {"a": 1, "b": 1})

        incomplete = (b"requires a concrete scalar", b"incomplete")
        bounds = (b"conflicting integer bounds", b"out of bound")
        types = (b"conflicting value types", b"mismatched types")
        unused = (b"unused import", b"imported and not used")
        for label, body, definition, markers in (
            ("incomplete int", "a: p.#T", "#T: int & >=0 & <=40000", incomplete),
            ("incomplete bool", "a: p.#T", "#T: bool", incomplete),
            ("incomplete string", "a: p.#T", "#T: string", incomplete),
            ("lower bound", "a: p.#T & -1", "#T: int & >=0 & <=40000", bounds),
            ("upper bound", "a: 40001 & p.#T", "#T: int & >=0 & <=40000", bounds),
            ("exclusive lower", "a: p.#T & 0", "#T: int & >0 & <2", bounds),
            ("exclusive upper", "a: 2 & p.#T", "#T: int & >0 & <2", bounds),
            ("wrong bool", "a: p.#T & 1", "#T: bool", types),
            ("wrong string", "a: true & p.#T", "#T: string", types),
            ("missing definition", "a: p.#Missing", "#T: 1",
             (b"undefined definition", b"undefined field")),
            ("unused import", "a: 1", "#T: 1", unused),
        ):
            install(fixture(body, definition))
            probe(label, marker=markers)
        install(fixture("a: p.#T & 1", "#T: int & >0 & <2"))
        probe("exclusive interior", {"a": 1})
        install(fixture("a: p.#T", "#T: 1", {
            "client/b.cue": "package client\nb: p.#T\n",
        }))
        probe("alias must not leak to sibling",
              marker=(b"unknown import alias", b'reference "p" not found'))
        install(fixture("a: p.#T", "#T: 1", {
            "client/b.cue": client("b: 2"),
        }))
        probe("usage in sibling must not satisfy unused import", marker=unused)

        if native_controls:
            # Upstream accepts these fixtures; the entire provider must still
            # satisfy native admission, including definitions never referenced.
            for label, unsupported in (
                ("flat disjunction", "#Unused: 1 | 2"),
                ("ordinary provider body", "unused: 2"),
                ("computed nested list member", "#Unused: {x: {y: [1 + 1]}}"),
                ("definition reference", "#Unused: #T"),
                ("bound without explicit int", "#Unused: >=0 & <=2"),
                ("computed bound", "#Unused: int & >=(1 + 1)"),
            ):
                install(fixture("a: p.#T", "#T: 1\n" + unsupported))
                probe((label, "upstream control"), {"a": 1}, tools=(cue,))
                probe((label, "native exclusion"), tools=(rust,))
            install(fixture("a: p.#T", "#T: 1", {
                "policy/b.cue": "package policy\n#T: 1\n",
            }))
            probe("duplicate definitions upstream", {"a": 1}, tools=(cue,))
            probe("definitions unique across files", tools=(rust,))
            install(fixture("a: p.#T", "#T: 1", {
                "policy/b.cue": f'package policy\nimport q "{MODULE}/other"\n#Unused: q.#T\n',
                "other/a.cue": "package other\n#T: 2\n",
            }))
            probe("provider imports upstream", {"a": 1}, tools=(cue,))
            probe("provider imports excluded", tools=(rust,))
            for path in ("list", "outside.example/remote"):
                install({"client/a.cue": f'package client\nimport p "{path}"\na: p.#T\n'})
                probe(("builtin/external", path), tools=(rust,))

            # Root + 21 * (conjunction + expanded literal + candidate) = 64.
            # The siblings fit separately at 22 fields, but not in aggregate.
            for count in (21, 22):
                install({
                    "policy/a.cue": "package policy\n#T: 1\n",
                    "client/a.cue": client("\n".join(
                        f"f{i}: p.#T & 1" for i in range(11))),
                    "client/b.cue": client("\n".join(
                        f"f{i}: 1 & p.#T" for i in range(11, count))),
                })
                expected = {f"f{i}": 1 for i in range(count)}
                probe(("node budget upstream", count), expected, tools=(cue,))
                probe(("aggregate expanded node budget", count),
                      expected if count == 21 else None, tools=(rust,),
                      marker=b"package exceeds 64 expression nodes")

            # Expansion-only witness. Every raw sibling/aggregate parses within
            # 64 nodes: 1 + 3*count + 3. The provider is THREE nodes (int,
            # bound, conjunction), so substitution adds two nodes per use.
            # Exactly 1 + 12*5 + 3 = 64 expanded nodes; 13 uses need 69.
            for count in (12, 13):
                install({
                    "policy/a.cue": "package policy\n#T: int & >=0\n",
                    "client/a.cue": client("\n".join(
                        f"f{i}: p.#T & 1" for i in range(6))),
                    "client/b.cue": client("\n".join(
                        f"f{i}: 1 & p.#T" for i in range(6, count)) +
                        "\npad0: 0\npad1: 1\npad2: 2"),
                })
                expected = {**{f"f{i}": 1 for i in range(count)},
                            "pad0": 0, "pad1": 1, "pad2": 2}
                probe(("expansion-only upstream", count), expected, tools=(cue,))
                probe(("expansion-only native", count),
                      expected if count == 12 else None, tools=(rust,),
                      marker=b"exceeds 64 expression nodes after definition expansion")

            # Each NUL becomes six serialized JSON bytes. Five uses fit below
            # 1 MiB, six exceed it cumulatively, although even all six decoded
            # payloads total only 196608 bytes. Each source file is <1 MiB and
            # the aggregate AST has just 7 nodes: neither guard can mask this.
            # Split uses across entry files to catch per-file ledger resets.
            text = "\x00" * 32768
            encoded = json.dumps(text)
            for count in (5, 6):
                install({
                    "policy/a.cue": "package policy\n#T: " + encoded + "\n",
                    "client/a.cue": client("\n".join(
                        f"f{i}: p.#T" for i in range(3))),
                    "client/b.cue": client("\n".join(
                        f"f{i}: p.#T" for i in range(3, count))),
                })
                expected = {f"f{i}": text for i in range(count)}
                probe(("escaped bytes upstream", count), expected, tools=(cue,))
                probe(("cumulative serialized byte cap", count),
                      expected if count == 5 else None, tools=(rust,),
                      marker=b"package definition expansion exceeds 1 MiB")
    print("Scalar link CLI proof verified" if native_controls else "Scalar link upstream controls verified")


if __name__ == "__main__":
    check(*sys.argv[1:])
