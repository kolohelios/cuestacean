"""Public CUE oracle for the first imported-definition slice of #326."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def check(cue, native):
    if not Path(cue).is_absolute() or not os.access(cue, os.R_OK | os.X_OK):
        raise ValueError("expected an absolute pinned CUE executable")
    vacation = Path(__file__).resolve().parent / "vacation"
    cases = (
        ("currency", 'usd: policy.#Currency & "USD"\neur: "EUR" & policy.#Currency',
         {"usd": "USD", "eur": "EUR"}, None),
        ("preferred", 'usd: *"USD" | policy.#Currency\neur: policy.#Currency | *"EUR"',
         {"usd": "USD", "eur": "EUR"}, None),
        ("preferred-refined", 'a: (*"USD" | policy.#Currency) & "EUR"\nb: "EUR" & (policy.#Currency | *"USD")',
         {"a": "EUR", "b": "EUR"}, None),
        ("preferred-conflict", 'currency: (*"USD" | policy.#Currency) & "GBP"',
         None, b"currency: conflicting values"),
        ("currency-incomplete", "currency: policy.#Currency", None, b"currency: incomplete value"),
        ("currency-conflict", 'currency: policy.#Currency & "GBP"', None, b"currency: conflicting values"),
        ("forward", "rate: policy.#NightlyRate & 12000", {"rate": 12000}, None),
        ("reverse", "rate: 12000 & policy.#NightlyRate", {"rate": 12000}, None),
        ("two-uses", "low: policy.#NightlyRate & 0\nhigh: policy.#NightlyRate & 40000",
         {"low": 0, "high": 40000}, None),
        ("incomplete", "rate: policy.#NightlyRate", None, b"rate: incomplete value"),
        ("range", "rate: policy.#NightlyRate & 40001", None,
         b"rate: invalid value 40001 (out of bound <=40000)"),
        ("missing", "rate: policy.#DoesNotExist", None, b"undefined field: #DoesNotExist"),
        ("unused", "rate: 1", None, b"imported and not used"),
    )
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for name in ("cue.mod", "platform"):
            shutil.copytree(vacation / name, root / name)
        (root / "home").mkdir()
        (root / "client").mkdir()
        env = {"HOME": str(root / "home"), "PATH": "/nonexistent", "CUE_REGISTRY": "none"}

        def run(tool, *args):
            return subprocess.run([tool, *args], cwd=root, env=env, stdin=subprocess.DEVNULL,
                                  capture_output=True, timeout=10, check=False)

        version = run(cue, "version")
        if version.returncode or version.stderr or b"CUE language version v0.16.1" not in version.stdout.splitlines():
            raise ValueError(version)
        for label, body, expected, marker in cases:
            (root / "client/trip.cue").write_text(
                'package client\nimport policy "example.org/vacation-planner/platform"\n' + body + "\n",
                encoding="utf-8",
            )
            native_markers = {
                "currency-incomplete": b"incomplete string alternatives",
                "currency-conflict": b"conflicting string alternatives",
                "preferred-conflict": b"conflicting string alternatives",
                "incomplete": b"requires a concrete scalar",
                "range": b"conflicting",
                "missing": b"undefined definition policy.#DoesNotExist",
                "unused": b"unused import policy",
            }
            for tool, diagnostic in ((cue, marker), (native, native_markers.get(label))):
                for args in (("export", "./client", "--out", "json"), ("vet", "-c", "./client")):
                    result = run(tool, *args)
                    if diagnostic is not None:
                        ok = result.returncode == 1 and not result.stdout and diagnostic in result.stderr
                    else:
                        ok = result.returncode == 0 and not result.stderr
                        if ok and args[0] == "export":
                            ok = json.dumps(json.loads(result.stdout), sort_keys=True) == json.dumps(expected, sort_keys=True)
                        elif ok:
                            ok = not result.stdout
                    if not ok:
                        raise ValueError((label, result))
        entry = root / "client/trip.cue"
        prefix = 'package client\nimport policy "example.org/vacation-planner/platform"\n'
        for body, marker in (
            ('x: *"GBP" | policy.#Currency', b"preferred string must belong"),
            ('x: (*"GBP" | policy.#Currency) & "USD"', b"preferred string must belong"),
            ('x: [*"USD" | policy.#Currency]', b"string alternatives are only supported in providers"),
            ('x: *"USD"', b"unsupported preferred string context"),
            ('x: *"USD" | policy.#NightlyRate', b"preferred string requires an imported two-string definition"),
        ):
            entry.write_text(prefix + body + "\n", encoding="utf-8")
            for args in (("export", "./client"), ("vet", "-c", "./client")):
                result = run(native, *args)
                if result.returncode != 1 or result.stdout or marker not in result.stderr:
                    raise ValueError((body, result))
            if 'GBP' in body:
                result = run(cue, "export", "./client")
                if result.returncode != 0 or result.stderr or not result.stdout:
                    raise ValueError((body, result))

        # 12 preferences cost 60 nodes after expansion. With the file root and
        # three literals this meets the cap; a fourth must fail even though
        # every successfully selected preference reduces to a single literal.
        preferred = ''.join(f'f{i}: *"USD" | policy.#Currency\n' for i in range(12))
        for extra in (3, 4):
            entry.write_text(prefix + preferred + ''.join(f'n{i}: 0\n' for i in range(extra)),
                             encoding="utf-8")
            result = run(native, "export", "./client")
            if extra == 3:
                expected = {**{f'f{i}': 'USD' for i in range(12)}, **{f'n{i}': 0 for i in range(3)}}
                if result.returncode or result.stderr or json.loads(result.stdout) != expected:
                    raise ValueError(result)
            elif (result.returncode != 1 or result.stdout or
                  b"exceeds 64 expression nodes after definition expansion" not in result.stderr):
                raise ValueError(result)
    print("Imported scalar definitions verified with the original platform provider")


if __name__ == "__main__":
    check(*sys.argv[1:])
