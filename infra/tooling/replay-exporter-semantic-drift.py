"""Opt-in replay of exporter behavior differences, without running Cargo."""

import contextlib
import hashlib
import itertools
import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


SCALAR_TEST = "72d9b824e00b83af8686b40ff987552f04317f2edda47f1b39fe7f3c2dc26c1d"


def lexical(pins, test, decode):
    assert hashlib.sha256(test.read_bytes()).hexdigest() == SCALAR_TEST
    package = b"package scalarprobe\n"
    cases = (
        ("adjacent", b"{v:(_|*1)}", 1),
        ("spaced", b"{v:(_ | *1)}", 1),
        ("quoted-commented", b'{v:"_|"} // _| is also ordinary comment data', "_|"),
    )
    for case, source, value in cases:
        with tempfile.TemporaryDirectory(prefix="cuestacean-lexical-") as temp:
            cwd = Path(temp)
            home = cwd / "home"
            home.mkdir()
            contents = {"z.cue": package, "a.cue": package + source + b"\n"}
            for name, data in contents.items():
                (cwd / name).write_bytes(data)
            for (role, tool), reverse in itertools.product(pins, (False, True)):
                operands = list(contents)
                if reverse:
                    operands.reverse()
                for action in (("export", "eval") if role != "native" else (None,)):
                    argv = [action, *operands] if action else operands
                    p = subprocess.run([tool, *argv], cwd=cwd, env={"HOME": str(home), "PATH": "/unusable"},
                                       input=b"", capture_output=True, timeout=10, check=False)
                    key = (case, role, reverse, action)
                    if case == "adjacent" and role != "candidate":
                        if role == "native":
                            assert p.returncode == 2 and not p.stdout and p.stderr == b"unsupported: value reference or type\n", key
                            phase = "native-unsupported"
                        else:
                            assert p.returncode == 1 and not p.stdout and p.stderr.startswith(b"illegal token '_|'; expected '_':\n"), key
                            phase = "lexical-refusal"
                    else:
                        assert p.returncode == 0 and not p.stderr and p.stdout, key
                        want = json.dumps(value)
                        if action == "eval":
                            assert p.stdout == f"v: {want}\n".encode(), key
                        else:
                            compact = json.dumps(decode(p.stdout), separators=(",", ":"))
                            assert compact == f'{{"v":{want}}}', key
                        phase = "complete"
                    yield {
                        "case": case, "argv": argv, "role": role, "phase": phase, "status": p.returncode,
                        "inputs": {n: hashlib.sha256(contents[n]).hexdigest() for n in operands},
                        "stdoutSha256": hashlib.sha256(p.stdout).hexdigest(),
                        "stderrSha256": hashlib.sha256(p.stderr).hexdigest(),
                    }


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    driver, readiness_test, scalar_test, reviewed, candidate, native, output = map(Path, sys.argv[1:])
    pins = [(name, tool) for name, tool in zip(("reviewed", "candidate", "native"), (reviewed, candidate, native), strict=True)]
    readiness = runpy.run_path(str(driver))

    def decode(data):
        return json.loads(data, object_pairs_hook=readiness["obj"],
                          parse_float=readiness["noninteger"], parse_constant=readiness["noninteger"])
    output.mkdir()
    with (output / "readiness.tsv").open("x", encoding="utf-8") as stream, contextlib.redirect_stdout(stream):
        readiness["replay"](pins, readiness_test)
    rows = (output / "readiness.tsv").read_text().splitlines()[1:]
    assert len(rows) == 53 and sum(int(r.split("\t")[1]) for r in rows) == 340
    observed = list(lexical(pins, scalar_test, decode))
    assert len(observed) == 30
    with (output / "lexical.json").open("x", encoding="utf-8") as stream:
        json.dump(observed, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Exporter behavior replay: 1020 readiness calls and 30 lexical calls")


if __name__ == "__main__":
    main()
