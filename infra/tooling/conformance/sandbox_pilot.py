#!/usr/bin/env python3
"""Replay the fixed #401 reports from the verifier's declared sandbox inputs."""

import argparse
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PYTHON = "/nix/store/kp6p38x6zb21n7gdlnp9nsm2aagq7sg2-python3-3.13.17/bin/python3"
INVENTORY_SHA256 = "7ffafe0a0a31711ed819dc5f2d9537e375f9ad7afcda1704ca74324b00fcedf6"
LEDGER_SHA256 = {
    10: "70b83a928cf712b0d7810154c4489e4b45b83e3ade18172ff27a9d89dcc19bf9",
    11: "48df1c47c53a28346bf7e3a1364cfe54dfddb04d91570e9bfd7694de23b1967f",
}
INPUTS = ("nix", "reviewed_source", "candidate_source", "native_cli", "reviewed_cli", "candidate_cli")


def load_local(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


pilot = load_local("candidate_pilot")
ledger = load_local("reconcile_401")


def verify_paths(python, paths):
    expected = (str(pilot.NIX), *(str(pilot.ROOTS[role]) for role in ("reviewed", "candidate")),
                *(pilot.TOOLS[role][0] for role in ("native", "reviewed", "candidate")))
    if python != PYTHON or len(paths) != len(expected):
        raise ValueError("setup failed: expected locked Python and six declared inputs")
    for label, path, fixed in zip(INPUTS, paths, expected, strict=True):
        if path != fixed:
            raise ValueError(f"setup failed: {label} must be {fixed}, got {path}")


def run_report(script, cwd, args=(), *, phase, timeout):
    cwd.mkdir()
    home, tmp = cwd / "home", cwd / "tmp"
    home.mkdir()
    tmp.mkdir()
    # hash path reads the supplied filesystem tree directly. The dummy store
    # has no daemon or database and does not allow realization of any paths.
    env = {"HOME": str(home), "TMPDIR": str(tmp), "LC_ALL": "C", "PATH": "/nonexistent",
           "CUE_REGISTRY": "none", "NIX_REMOTE": "dummy://", "NIX_CONF_DIR": "/nonexistent",
           "NIX_USER_CONF_FILES": "/dev/null"}
    try:
        result = subprocess.run([PYTHON, "-I", "-B", HERE / script, *args], cwd=cwd, env=env,
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as error:
        raise ValueError(f"{phase} failed: {error}") from error
    if result.returncode != 0 or result.stderr:
        diagnostic = result.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(f"{phase} failed (exit {result.returncode}): {diagnostic}")
    return result.stdout


def verify_digest(label, data, expected):
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected:
        raise ValueError(f"{label} SHA-256 mismatch: expected {expected}, got {digest}")


def render_ledgers(pilot_data):
    current = ledger.load(pilot_data)
    # Reconcile v11 using the unchanged role/case mapping; independently replay
    # the original v10 byte projection against the historical ledger receipt.
    historical = dict(current, formatVersion=10, cases=current["cases"][:27])
    baseline = (HERE / "baseline.json").read_bytes()
    review = (HERE / "reconciliation-401.json").read_bytes()
    reports = {}
    for version, data in ((11, pilot_data), (10, ledger.json_receipt(historical).encode("utf-8"))):
        report = ledger.reconcile(baseline, data, review).encode("utf-8")
        verify_digest(f"v{version} ledger", report, LEDGER_SHA256[version])
        reports[f"reconciliation-v{version}.json"] = report
    return reports


def replay(paths, scratch):
    verify_paths(sys.executable, paths)
    reports = {}
    for pass_dir in (scratch / "first", scratch / "second"):
        pass_dir.mkdir()
        # Hash both sources and match the reviewed inventory before any pilot
        # fixture launch. The pilot independently checks the NARs and binaries.
        inventory = run_report("candidate_inventory.py", pass_dir / "inventory", paths[:3],
                               phase="inventory setup", timeout=180)
        verify_digest("candidate inventory", inventory, INVENTORY_SHA256)
        live = run_report("candidate_pilot.py", pass_dir / "pilot", phase="pilot replay", timeout=300)
        verify_digest("v11 pilot", live, ledger.PILOT_V11_SHA256)
        current = {"candidate-inventory.json": inventory, "pilot-v11.json": live, **render_ledgers(live)}
        if reports and reports != current:
            raise ValueError("reports differ between isolated replays")
        reports = current
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in INPUTS:
        parser.add_argument(name)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.output.exists() or args.output.is_symlink():
            raise ValueError("output must not already exist")
        with tempfile.TemporaryDirectory(prefix="sandbox-pilot-") as temporary:
            reports = replay(tuple(getattr(args, name) for name in INPUTS), Path(temporary).resolve())
        args.output.mkdir()
        for name, data in reports.items():
            (args.output / name).write_bytes(data)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"#401 sandbox pilot: {error}\n")


if __name__ == "__main__":
    main()
