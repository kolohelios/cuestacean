"""Verify the unchanged #543 report from explicit #532 sandbox inputs."""

import argparse
import importlib.util
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("sandbox_pilot", HERE / "sandbox_pilot.py")
sandbox = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sandbox)

HISTORY = Path("/nix/store/d8yqipwz5cx8n02sbjiw0p51xd699s6s-cue-v018-sandbox-pilot")
REPORT = "candidate-diagnostics.json"
SHA256 = "ff21f198265cac4aab1b35f002029e7904e9bec551a5d02c1c41b9642dff4ee6"


def replay(paths, history, scratch):
    sandbox.verify_paths(sys.executable, paths)
    if history != HISTORY or HISTORY.resolve(strict=True) != HISTORY or not HISTORY.is_dir():
        raise ValueError("expected the physical #532 receipt output")

    # The unchanged diagnostic helper authenticates the other three receipts,
    # tool bytes, and source NARs before any fixture runs. Check the remaining
    # historical receipt too, without replaying the pilot or rendering a ledger.
    name = "reconciliation-v10.json"
    sandbox.verify_digest(name, (history / name).read_bytes(), sandbox.LEDGER_SHA256[10])

    def run(pass_name):
        phase = f"{pass_name} {REPORT}"
        data = sandbox.run_report("candidate_diagnostics.py", scratch / pass_name, phase=phase, timeout=300)
        sandbox.verify_digest(phase, data, SHA256)
        return data

    first, second = run("first"), run("second")
    if second != first:
        raise ValueError(f"{REPORT} differs between isolated replays")
    return first


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in sandbox.INPUTS:
        parser.add_argument(name)
    parser.add_argument("history", type=Path)
    args = parser.parse_args()
    try:
        output = Path(os.environ["out"])
        if output.exists() or output.is_symlink():
            raise ValueError("output must not already exist")
        with tempfile.TemporaryDirectory(prefix="diagnostics-sandbox-") as temporary:
            paths = tuple(getattr(args, name) for name in sandbox.INPUTS)
            data = replay(paths, args.history, Path(temporary).resolve(strict=True))
        output.mkdir()
        (output / REPORT).write_bytes(data)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"#401 diagnostics sandbox: {error}\n")


if __name__ == "__main__":
    main()
