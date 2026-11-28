"""Issue 326 package acceptance contract. CI currently runs the upstream oracle only."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


CITY = {"vacation": {
    "name": "Museum weekend", "destination": "Mapleport", "travelers": 2,
    "nights": 2, "currency": "USD", "budgetCents": 60000,
    "lodging": {"kind": "hotel", "name": "Station Inn", "nightlyCents": 15000, "rooms": 1},
    "transport": {"mode": "train", "cents": 12000},
    "activities": [{"day": 2, "title": "City museum", "cents": 4000}],
    "totalCents": 46000,
}}
COAST = {"vacation": {
    "name": "Coastal getaway", "destination": "Shell Bay", "travelers": 4,
    "nights": 4, "currency": "EUR", "budgetCents": 120000,
    "lodging": {"kind": "rental", "name": "Dune Cottage", "nightlyCents": 20000, "bedrooms": 2},
    "transport": {"mode": "car", "cents": 18000},
    "activities": [{"day": 5, "title": "Harbor tour", "cents": 7000}],
    "totalCents": 105000,
}}

# Each mutation gets a fresh copy, so earlier rejection cannot mask the next case.
NEGATIVES = (
    ("budget", "trip.cue", "budgetCents: 60000", "budgetCents: 45000",
     b"vacation.totalCents: invalid value 46000 (out of bound <=45000)"),
    ("day", "activities.cue", "day: 2", "day: 4",
     b"vacation.activities.0.day: invalid value 4 (out of bound <=3)"),
    ("currency", "trip.cue", "budgetCents: 60000", 'currency: "GBP"\n    budgetCents: 60000',
     b"vacation.currency: conflicting values"),
    ("lodging", "trip.cue", "rooms: 1", "rooms: 1, bedrooms: 1",
     b"vacation.lodging.bedrooms: field not allowed"),
    ("missing", "trip.cue", '    destination: "Mapleport"\n', "",
     b"vacation.destination: incomplete value"),
    ("unknown", "trip.cue", "travelers: 2", "travelers: 2\n    surprise: true",
     b"vacation.surprise: field not allowed"),
    ("sibling", "activities.cue", "vacation: activities:", "vacation: nights: 3\nvacation: activities:",
     b"vacation.nights: conflicting values 2 and 3"),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate output key: {key!r}")
        result[key] = value
    return result


def same_json(data, expected):
    # Python equality alone equates bools and floats with integers.
    actual = json.loads(data, object_pairs_hook=unique_object)
    return json.dumps(actual, sort_keys=True, allow_nan=False) == json.dumps(expected, sort_keys=True)


def verify(tool, scratch, upstream):
    root = Path(__file__).resolve().parent / "vacation"
    tmp = scratch / ("oracle" if upstream else "native")
    tmp.mkdir()
    home = tmp / "home"
    home.mkdir()
    env = {"HOME": str(home), "PATH": "/nonexistent", "CUE_REGISTRY": "none"}

    def run(cwd, *args):
        return subprocess.run([str(tool), *args], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=15, check=False)

    if upstream:
        version = run(root, "version")
        require(version.returncode == 0 and not version.stderr and
                b"CUE language version v0.16.1" in version.stdout.splitlines(), version)
    for name, expected in (("city", CITY), ("coast", COAST)):
        subdir = f"./examples/{name}"
        for cwd, package in ((root, (subdir,)), (root / subdir, ())):
            export = run(cwd, "export", *package, "--out", "json")
            require(export.returncode == 0 and not export.stderr, export)
            require(same_json(export.stdout, expected), (name, cwd, export.stdout))
        for cwd, args in ((root, ("vet", "-c", subdir)), (root / subdir, ("vet",))):
            vet = run(cwd, *args)
            require((vet.returncode, vet.stdout, vet.stderr) == (0, b"", b""), vet)

    for name, file, old, new, marker in NEGATIVES:
        fixture = tmp / name
        # Copy bytes, not the read-only mode of files in the Nix store.
        shutil.copytree(root, fixture, copy_function=shutil.copyfile)
        source = fixture / "examples" / "city" / file
        data = source.read_text(encoding="utf-8")
        require(data.count(old) == 1, (file, old))
        source.write_text(data.replace(old, new), encoding="utf-8")
        for args in (("export", "./examples/city", "--out", "json"), ("vet", "-c", "./examples/city")):
            result = run(fixture, *args)
            require(result.returncode > 0 and not result.stdout and result.stderr.strip(), (name, result))
            if upstream:
                require(marker in result.stderr, (name, result))


def main():
    require(len(sys.argv) in (2, 3), "usage: vacation_check.py ABSOLUTE_CUE [ABSOLUTE_CUESTACEAN]")
    tools = [Path(name) for name in sys.argv[1:]]
    for tool in tools:
        require(tool.is_absolute() and tool.is_file() and os.access(tool, os.R_OK | os.X_OK), tool)
    with tempfile.TemporaryDirectory() as directory:
        for index, tool in enumerate(tools):
            verify(tool, Path(directory), upstream=index == 0)
    print("Vacation package oracle and native acceptance verified" if len(tools) == 2
          else "Vacation package oracle verified (native package acceptance not enabled)")


if __name__ == "__main__":
    main()
