"""Exercise the native import-free package profile through both public CLIs."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def check(rust, cue):
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        (root / "home").mkdir()
        (root / "cue.mod").mkdir()
        def language(version):
            (root / "cue.mod/module.cue").write_text(
                f'module: "example.org/package-probe@v0"\nlanguage: version: "{version}"\n',
                encoding="utf-8",
            )

        language("v0.14.0")
        package = root / "trip"
        package.mkdir()
        (package / "b.cue").write_text('package trip\nnights: 2\ncost: 15000 * 2\n', encoding="utf-8")
        (package / "a.cue").write_text('package trip\nname: "museum"\nnights: 2\n', encoding="utf-8")
        (package / "empty.cue").write_text('package trip\n', encoding="utf-8")
        env = {"HOME": str(root / "home"), "PATH": "/nonexistent", "CUE_REGISTRY": "none"}

        def run(tool, cwd, *args):
            return subprocess.run([tool, *args], cwd=cwd, env=env, capture_output=True,
                                  stdin=subprocess.DEVNULL, timeout=10, check=False)

        def require(ok, result):
            if not ok:
                raise ValueError(result)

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

        for version in ("v0.16.1", "v0.16.2", "v0.17.0"):
            language(version)
            for tool in (rust, cue):
                for args in (("export", "./trip"), ("vet", "-c", "./trip")):
                    proc = run(tool, root, *args)
                    if version == "v0.16.1":
                        require(proc.returncode == 0 and not proc.stderr, proc)
                        require(json.loads(proc.stdout) == expected if args[0] == "export"
                                else not proc.stdout, proc)
                    else:
                        marker = (b"maximum supported is v0.16.1" if tool == rust
                                  else b"too new")
                        require(proc.returncode != 0 and not proc.stdout and
                                version.encode() in proc.stderr and marker in proc.stderr, proc)
        language("v0.016.1")
        for args in (("export", "./trip"), ("vet", "-c", "./trip")):
            proc = run(rust, root, *args)
            require(proc.returncode != 0 and not proc.stdout and
                    b"expected canonical language vX.Y.Z" in proc.stderr, proc)
        language("v0.14.0")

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


if __name__ == "__main__":
    check(*sys.argv[1:])
