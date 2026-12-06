"""Host-only replay of the default_observer test's 24 public CLI cases."""

from collections import Counter
import hashlib
from pathlib import Path
import re
import subprocess
import sys


PINS = {
    "reviewed": (
        "nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue",
        "e67cd476bb3e54cab81b60a3a041fdc969377d659001984368bfe28a77ec294a",
    ),
    "candidate": (
        "23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue",
        "9e7677fa8f9dc559cbe6036194d124f7b156c0b7a514d638410e3f3b05f29deb",
    ),
}
SOURCE_HASH = "2649577bbf6d5a9f1766ce96b5d1079a71e0db727bf7720642adc9a1dd0d1662"
REPORT_HASH = "a11443c80f128bf76a3edd2d72279485ac4ccfac9f9beef10ff867a049e4dcb8"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_cases():
    source = Path(__file__).resolve().parents[1] / "bootstrap/executor/tests/default_observer.rs"
    raw = source.read_bytes()
    if digest(raw) != SOURCE_HASH:
        raise ValueError("default_observer test source differs from the reviewed replay input")
    start = "fn handwritten_public_api_observations_and_separate_inline_exports() {"
    body = raw.decode().split(start, 1)[1].split("    for case in cases {", 1)[0]
    literal = r'"([^"\\\n]+)"'
    pattern = (
        r"case!\(\s*" + literal + r",\s*" + literal + r",\s*" + literal
        + r",\s*\[[^\]]+\],\s*\[(?:true|false), (?:true|false)\],\s*\["
        + literal + r", " + literal + r"\]\s*\),"
    )
    rows = re.findall(pattern, body)
    assert len(rows) == body.count("case!(") == len({row[0] for row in rows}) == 24
    return rows


def run(executable, cwd, selector, operation, expected):
    p = subprocess.run(
        [executable, operation, "probe.cue", "-e", selector],
        cwd=cwd,
        env={"PATH": "/nonexistent", "HOME": str(cwd / "home"), "CUE_REGISTRY": "none", "LC_ALL": "C"},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=10,
    )
    prefix = cwd / f"{selector}.{operation}"
    for suffix, value in [("out", p.stdout), ("err", p.stderr), ("status", f"{p.returncode}\n".encode())]:
        Path(f"{prefix}.{suffix}").write_bytes(value)
    if expected not in ("incomplete", "conflict"):
        assert p.returncode == 0 and not p.stderr and p.stdout.strip() == expected.encode(), prefix
    elif operation == "eval" and expected == "incomplete":
        assert p.returncode == 0 and p.stdout and not p.stderr, prefix
    else:
        assert p.returncode == 1 and not p.stdout and p.stderr, prefix
        assert b"not found" not in p.stderr and b"undefined" not in p.stderr, prefix
    return p.returncode, p.stdout, p.stderr


def main():
    if not __debug__:
        raise RuntimeError("do not disable assertions")
    interfaces = Path("/proc/net/dev").read_text().splitlines()[2:]
    if [line.split(":")[0].strip() for line in interfaces] != ["lo"]:
        raise RuntimeError("run in a fresh user/network namespace with unshare -Urn")
    root = Path(sys.argv[1]).resolve()
    cases = load_cases()
    for path, expected in PINS.values():
        if digest(Path("/nix/store", path).read_bytes()) != expected:
            raise ValueError(f"wrong executable bytes: {path}")
    root.mkdir()
    report = []
    counts = Counter()
    for name, left, right, forward, reverse in cases:
        assert re.fullmatch(r"[a-z0-9-]+", name)
        data = f"left: ({left})\nright: ({right})\nsourceExpr: ({left}) & ({right})\nsourceReverse: ({right}) & ({left})\n"
        for lane in PINS:
            cwd = root / lane / name
            (cwd / "home").mkdir(parents=True)
            (cwd / "probe.cue").write_bytes(data.encode())
        for selector, expected in [("sourceExpr", forward), ("sourceReverse", reverse)]:
            ops = ["export", "eval"] if expected in ("incomplete", "conflict") else ["export"]
            for op in ops:
                a, b = [run("/nix/store/" + p, root / lane / name, selector, op, expected) for lane, (p, _) in PINS.items()]
                label = "identical" if a == b else "receipt-drift"
                if label == "receipt-drift":
                    assert (op, expected) == ("export", "incomplete") and a[:2] == b[:2]
                    x, y = [r[2].decode().splitlines() for r in (a, b)]
                    assert x[0].rstrip(":") == y[0].rstrip(":")
                    assert all(re.fullmatch(r"\s+\./probe\.cue:\d+:\d+", line) for line in x[1:] + y[1:])
                counts[op, label] += 1
                report.append("\t".join((name, selector, op, expected, label)) + "\n")
    result = "".join(report).encode()
    assert digest(result) == REPORT_HASH
    (root / "observations.tsv").write_bytes(result)
    for key, n in sorted(counts.items()):
        print(*key, n)


if __name__ == "__main__":
    main()
