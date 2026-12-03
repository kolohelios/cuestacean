"""Post-build probe of the packaged frontend, not an input to construction."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


ATOM = {
    "formatVersion": 1,
    "parameters": [{"name": "kind", "type": "string"}],
    "result": {
        "op": "object",
        "fields": [{"key": {"op": "string", "value": "kind"},
                    "value": {"op": "argument", "name": "kind"}}],
    },
}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def probe(native, cue, schema, atom):
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        (root / "home").mkdir()
        (root / "cue.mod").mkdir()
        (root / "cue.mod/module.cue").write_text(
            'module: "example.org/frontend-probe@v0"\nlanguage: version: "v0.16.1"\n',
            encoding="utf-8",
        )
        original = root / "original"
        original.mkdir()
        shutil.copyfile(schema, original / "ast-schema.cue")
        shutil.copyfile(atom, original / "ast-atom.cue")
        env = {"HOME": str(root / "home"), "PATH": "/nonexistent", "CUE_REGISTRY": "none"}

        def export(tool, *args):
            return subprocess.run((tool, "export", *args), cwd=root, env=env,
                                  stdin=subprocess.DEVNULL, timeout=15, check=False,
                                  capture_output=True)

        def expect_json(result, expected):
            require(result.returncode == 0 and not result.stderr, result)
            require(json.dumps(json.loads(result.stdout), sort_keys=True) ==
                    json.dumps(expected, sort_keys=True), result)

        def expect_field_parser_rejection(result, file):
            diagnostic = (rb"cuestacean: .+/" + re.escape(file.encode())
                          + rb" \(body at byte \d+\): source byte 0: ordinary file fields required\n")
            require(result.returncode == 1 and not result.stdout and
                    re.fullmatch(diagnostic, result.stderr), result)

        expect_field_parser_rejection(export(native, "./original"), "original/ast-atom.cue")
        expect_json(export(cue, "./original"), ATOM)
        expect_json(export(cue, "original/ast-schema.cue", "original/ast-atom.cue"), ATOM)

        # Same two-file context; change only the ordinary field into a literal
        # root struct embedding, then make that embedding conflict.
        control = root / "control"
        control.mkdir()
        (control / "sibling.cue").write_text("package bootstrap\nsibling: 2\n", encoding="utf-8")
        source = control / "input.cue"
        source.write_text("package bootstrap\nvalue: 1\n", encoding="utf-8")
        for tool in (native, cue):
            expect_json(export(tool, "./control"), {"sibling": 2, "value": 1})
        source.write_text("package bootstrap\n{value: 1}\n", encoding="utf-8")
        for tool in (native, cue):
            expect_json(export(tool, "./control"), {"sibling": 2, "value": 1})
        source.write_text("package bootstrap\n{sibling: 3}\n", encoding="utf-8")
        for tool, pattern in (
            (native, rb"cuestacean: package evaluation: conflicting integer values 3 and 2"),
            (cue, rb"sibling: conflicting values 2 and 3:"),
        ):
            result = export(tool, "./control")
            require(result.returncode == 1 and not result.stdout and
                    any(re.fullmatch(pattern, line) for line in result.stderr.splitlines()), result)
        print("AST atom frontend probe: literal embedding admitted; definition-backed embedding unsupported")


if __name__ == "__main__":
    probe(*sys.argv[1:])
