"""Check vacation package acceptance and rejection reasons in each engine."""

import json
import os
from pathlib import Path
import re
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

# Fresh copy per mutation. These independent diagnostic patterns apply to both
# commands. Native integer-bound conflicts don't carry a field path; upstream
# must still identify the exact field and violated bound in each case.
TRIP_FIELD = rb"cuestacean: .+/examples/city/trip\.cue: field vacation: "
NATIVE_BOUNDS = rb"cuestacean: package evaluation: conflicting integer bounds"
NEGATIVES = (
    ("budget", "trip.cue", "budgetCents: 60000", "budgetCents: 45000",
     rb"vacation\.totalCents: invalid value 46000 \(out of bound <=45000\):",
     NATIVE_BOUNDS),
    ("day", "activities.cue", "day: 2", "day: 4",
     rb"vacation\.activities\.0\.day: invalid value 4 \(out of bound <=3\):",
     NATIVE_BOUNDS),
    ("currency", "trip.cue", "budgetCents: 60000", 'currency: "GBP"\n    budgetCents: 60000',
     rb'vacation\.currency: conflicting values "(?:EUR|USD)" and "GBP":',
     TRIP_FIELD + rb"conflicting string alternatives: currency"),
    ("lodging", "trip.cue", "rooms: 1", "rooms: 1, bedrooms: 1",
     rb"vacation\.lodging\.bedrooms: field not allowed:",
     TRIP_FIELD + rb"record conflict: field not allowed: lodging\.bedrooms"),
    ("missing", "trip.cue", '    destination: "Mapleport"\n', "",
     rb"vacation\.destination: incomplete value .+:",
     TRIP_FIELD + rb"incomplete string exclusion: destination"),
    ("unknown", "trip.cue", "travelers: 2", "travelers: 2\n    surprise: true",
     rb"vacation\.surprise: field not allowed:",
     TRIP_FIELD + rb"record conflict: field not allowed: surprise"),
    ("sibling", "activities.cue", "vacation: activities:", "vacation: nights: 3\nvacation: activities:",
     rb"vacation\.nights: conflicting values 2 and 3:",
     rb"cuestacean: .+/examples/city/activities\.cue \(body at byte \d+\): "
     rb"source byte \d+: duplicate file field"),  # Native unsupported, not parity.
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def expect_rejection(case, result, diagnostic):
    require(result.returncode == 1 and result.stdout == b"" and
            any(re.fullmatch(diagnostic, line) for line in result.stderr.splitlines()),
            (case, diagnostic, result))


def check_rejection_guard():
    # An error status alone isn't evidence of reaching the expected constraint.
    args = ("export", "./examples/city")
    good = b"cuestacean: package evaluation: conflicting integer bounds\n"
    expect_rejection("guard positive", subprocess.CompletedProcess(args, 1, b"", good), NATIVE_BOUNDS)
    for code, stdout, stderr in (
        (1, b"", b"cuestacean: trip.cue: No such file or directory\n"),
        (1, b"", b"cuestacean: source byte 28: duplicate file field\n"),
        (1, b"", b"cuestacean: unrelated error quoting " + good),
        (2, b"", good),
        (-9, b"", good),
        (1, b"{}\n", good),
    ):
        try:
            expect_rejection("guard negative", subprocess.CompletedProcess(args, code, stdout, stderr),
                             NATIVE_BOUNDS)
        except ValueError:
            continue
        raise ValueError("vacation rejection guard accepted the wrong outcome")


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

    commands = (("export", "./examples/city", "--out", "json"), ("vet", "-c", "./examples/city"))
    for name, file, old, new, go_diagnostic, native_diagnostic in NEGATIVES:
        fixture = tmp / name
        # Copy bytes, not the read-only mode of files in the Nix store.
        shutil.copytree(root, fixture, copy_function=shutil.copyfile)
        source = fixture / "examples" / "city" / file
        data = source.read_text(encoding="utf-8")
        require(data.count(old) == 1, (file, old))
        source.write_text(data.replace(old, new), encoding="utf-8")
        diagnostic = go_diagnostic if upstream else native_diagnostic
        for args in commands:
            expect_rejection(name, run(fixture, *args), diagnostic)

    # Separate admitted test of cross-file unification. Only the second literal
    # changes between the agreeing control and the evaluated conflict.
    fixture = tmp / "sibling-literals"
    shutil.copytree(root, fixture, copy_function=shutil.copyfile)
    city = fixture / "examples" / "city"
    for file, suffix in (("trip.cue", b"\nwitness: 2\n"), ("activities.cue", b"\nwitness: 2\n")):
        with (city / file).open("ab") as source:
            source.write(suffix)
    export = run(fixture, *commands[0])
    require(export.returncode == 0 and not export.stderr and
            same_json(export.stdout, dict(CITY, witness=2)), export)
    vet = run(fixture, *commands[1])
    require((vet.returncode, vet.stdout, vet.stderr) == (0, b"", b""), vet)
    activity = city / "activities.cue"
    data = activity.read_bytes()
    require(data.count(b"\nwitness: 2\n") == 1, "expected one sibling control literal")
    activity.write_bytes(data.replace(b"\nwitness: 2\n", b"\nwitness: 3\n"))
    diagnostic = (rb"witness: conflicting values 2 and 3:" if upstream else
                  rb"cuestacean: package evaluation: conflicting integer values 3 and 2")
    for args in commands:
        expect_rejection("sibling-literals", run(fixture, *args), diagnostic)
    if not upstream:
        print("Vacation nested sibling mutation: native duplicate-field admission rejection "
              "(unsupported, not semantic parity); separate sibling literals conflict in both engines")


def main():
    require(len(sys.argv) in (2, 3), "usage: vacation_check.py ABSOLUTE_CUE [ABSOLUTE_CUESTACEAN]")
    tools = [Path(name) for name in sys.argv[1:]]
    for tool in tools:
        require(tool.is_absolute() and tool.is_file() and os.access(tool, os.R_OK | os.X_OK), tool)
    check_rejection_guard()
    with tempfile.TemporaryDirectory() as directory:
        for index, tool in enumerate(tools):
            verify(tool, Path(directory), upstream=index == 0)
    print("Vacation package oracle and native acceptance verified" if len(tools) == 2
          else "Vacation package oracle verified (native package acceptance not enabled)")


if __name__ == "__main__":
    main()
