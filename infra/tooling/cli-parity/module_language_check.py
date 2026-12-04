"""Opt-in module-language matrix; not part of the required CLI gate."""

import argparse
import importlib.util
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native", help="absolute path to the packaged Cuestacean CLI")
    parser.add_argument("reviewed", help="absolute path to the pinned Go CUE v0.16.1 CLI")
    parser.add_argument("candidate", help="absolute path to the packaged Go CUE v0.18.0 candidate CLI")
    args = parser.parse_args()

    # Load by path so this works with Python -I, like the required check.
    spec = importlib.util.spec_from_file_location("package_check", Path(__file__).with_name("package_check.py"))
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    with probe.trip_fixture(args.native, args.reviewed, args.candidate) as (root, _, run):
        probe.check_go_version(run, root, args.candidate, executable="v0.18.0", language="v0.18.0")
        probe.check_reviewed_go_language(run, root, args.reviewed)
        probe.check_native_language(run, root, args.native)
        probe.check_language_rows(run, root, args.candidate, probe.GO_EXPORT, (
            ("v0.14.0", None),
            ("v0.16.1", None),
            ("v0.16.2", None),
            ("v0.17.0", None),
            ("v0.18.0", None),
            ("v0.18.1", probe.go_too_new("v0.18.1", "v0.18.0")),
        ))
    print("Package export and vet: v0.18.0 candidate accepts v0.16.2, v0.17.0, and v0.18.0; "
          "native and reviewed Go reject them, and all three reject v0.18.1")


if __name__ == "__main__":
    main()
