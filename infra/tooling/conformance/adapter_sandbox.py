"""Verify the unchanged #540/#541 receipts from explicit #532 sandbox inputs."""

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
REPORTS = (
    ("candidate_literal.py", "candidate-literal.json", "5253dd9a3f566ff0552a707efccd3eca9074a793e3cfe5819f446db0c65aa068"),
    ("candidate_paths.py", "candidate-paths.json", "cc791cc2bed227198e5e0359ece414b9cf977511f1013994abe1e79adcaee0c2"),
)


def replay(paths, history, scratch):
    sandbox.verify_paths(sys.executable, paths)
    if history != HISTORY or HISTORY.resolve(strict=True) != HISTORY or not HISTORY.is_dir():
        raise ValueError("expected the physical #532 receipt output")

    first = {}
    for pass_name in ("first", "second"):
        root = scratch / pass_name
        root.mkdir()
        for script, name, digest in REPORTS:
            # The helper's hardcoded paths are now declared inputs. Keep its
            # argv unchanged, and reuse the #532 closed environment/launcher.
            phase = f"{pass_name} {name}"
            data = sandbox.run_report(script, root / name.removesuffix(".json"), phase=phase, timeout=300)
            sandbox.verify_digest(phase, data, digest)
            if pass_name == "first":
                first[name] = data
            elif data != first[name]:
                raise ValueError(f"{name} differs between isolated replays")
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
        with tempfile.TemporaryDirectory(prefix="adapter-sandbox-") as temporary:
            paths = tuple(getattr(args, name) for name in sandbox.INPUTS)
            reports = replay(paths, args.history, Path(temporary).resolve(strict=True))
        output.mkdir()
        for name, data in reports.items():
            (output / name).write_bytes(data)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"#401 adapter sandbox: {error}\n")


if __name__ == "__main__":
    main()
