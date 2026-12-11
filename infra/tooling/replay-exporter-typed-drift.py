"""Check typed native API results on the fixed exporter drift recipes."""

import itertools
import json
import runpy
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

READINESS = "58ada850f5a96c40949f0f8b0817a5119beaa1344b7a284142336ab37b2d6fcb"
SCALAR = "72d9b824e00b83af8686b40ff987552f04317f2edda47f1b39fe7f3c2dc26c1d"
ERRORS = {
    "I": ('Incomplete', 'incomplete export demand'),
    "C": ('Conflict', 'conflicting constraints'),
    "D": ('Limit("output depth")', 'resource limit: output depth'),
    "B": ('Limit("copied strings")', 'resource limit: copied strings'),
    "U": ('Unsupported("syntax outside export profile")', 'unsupported: syntax outside export profile'),
    "K": ('Unsupported("value reference or type")', 'unsupported: value reference or type'),
}


def digest(data):
    return sha256(data).hexdigest()


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    driver, readiness_test, scalar_test, api, cli, output = (Path(a).resolve() for a in sys.argv[1:])
    assert api != cli and api.is_file() and cli.is_file()
    assert digest(readiness_test.read_bytes()) == READINESS and digest(scalar_test.read_bytes()) == SCALAR
    matrix = runpy.run_path(str(driver))
    rows = []

    with tempfile.TemporaryDirectory(prefix="cuestacean-api-drift-") as tmp:
        cwd = Path(tmp)

        def run(case, variant, tool, role, names, sources, want, expected):
            for name, data in zip(names, sources, strict=True):
                (cwd / name).write_bytes(data)
            p = subprocess.run([tool, *names], cwd=cwd, env={"PATH": "/unusable"}, input=b"",
                               capture_output=True, timeout=10, check=False)
            key = (case, variant, role, names)
            if want == "S":
                assert p.returncode == 0 and not p.stderr and p.stdout, (key, p.returncode, p.stderr)
                actual = json.loads(p.stdout, object_pairs_hook=matrix["obj"],
                                    parse_float=matrix["noninteger"], parse_constant=matrix["noninteger"])
                assert matrix["canonical"](actual) == matrix["canonical"](expected), key
            else:
                typed, display = ERRORS[want]
                status, error = (3, typed) if role == "api" else (2, display)
                assert p.returncode == status and not p.stdout and p.stderr == (error + "\n").encode(), (
                    key, p.returncode, p.stderr)
            rows.append({"case": case, "variant": variant, "role": role, "argv": names,
                         "inputs": [digest(data) for data in sources], "status": p.returncode,
                         "stdoutSha256": digest(p.stdout), "stderrSha256": digest(p.stderr),
                         "apiError": ERRORS[want][0] if role == "api" and want != "S" else None})
            return p.stdout

        def check(case, index, sources, want, expected, layouts):
            names = layouts[0]
            same = run(case, index, api, "api", names, sources, want, expected)
            assert run(case, index, api, "api", names[::-1], sources[::-1], want, expected) == same
            assert run(case, index, api, "api", names, sources, want, expected) == same
            for order, reverse in itertools.product(layouts, (False, True)):
                args, data = (order[::-1], sources[::-1]) if reverse else (order, sources)
                assert run(case, index, cli, "cli", args, data, want, expected) == same

        def readiness(case, definitions, expression, want, value=None, *, second=None, candidate=None):
            # The candidate role is intentionally not an input to this native replay.
            for index, sources in enumerate(matrix["source_pairs"](definitions, expression, second)):
                check(case, index, sources, want, {"value": value}, matrix["LAYOUTS"])

        matrix["recipes"](readiness)
        assert len(rows) == 595 and len({r["case"] for r in rows}) == 53
        package = b"package scalarprobe\n"
        for case, source, want, value in (
            ("adjacent", b"{v:(_|*1)}", "K", None),
            ("bare-top", b"{v:_}", "K", None),
            ("spaced", b"{v:(_ | *1)}", "S", 1),
            ("quoted-commented", b'{v:"_|"} // _| is also ordinary comment data', "S", "_|"),
        ):
            check(case, 0, (package, package + source + b"\n"), want, {"v": value}, (("z.cue", "a.cue"),))
    assert len(rows) == 615
    with output.open("x", encoding="utf-8") as stream:
        json.dump(rows, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Typed exporter replay: 267 native API and 348 native CLI calls")


if __name__ == "__main__":
    main()
