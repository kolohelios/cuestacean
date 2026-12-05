"""Prepare the v0.18.0 Go expectations in a private copy of CLI parity."""

from pathlib import Path
import shutil
import sys


def replace_once(path, old, new):
    data = path.read_bytes()
    if data.count(old) != 1:
        raise SystemExit(f"{path.name}: expected exactly one reviewed Go assertion: {old!r}")
    path.write_bytes(data.replace(old, new, 1))


def stage(shell, parity, dest):
    dest.mkdir()
    shell_copy = dest / "test-cli.sh"
    parity_copy = dest / "cli-parity"
    shutil.copyfile(shell, shell_copy)
    # Store inputs are read-only; copy contents, not permissions.
    shutil.copytree(parity, parity_copy, copy_function=shutil.copyfile)

    replace_once(shell_copy, rb"grep -Ex 'CUE language version v0\.16\.1' version",
                 rb"grep -Ex 'CUE language version v0\.18\.0' version")
    for name in ("check", "scalar_link_check", "record_link_check", "vacation_check", "imported_scalar_check"):
        replace_once(parity_copy / f"{name}.py", b'b"CUE language version v0.16.1"',
                     b'b"CUE language version v0.18.0"')

    # Only the oracle's ceiling moves. Keep the same fixture, row versions,
    # export/vet assertions and independent native matrix in package_check.py.
    replace_once(parity_copy / "package_check.py", b"        check_reviewed_go_language(run, root, cue)\n", b'''\
        check_go_version(run, root, cue, executable="v0.18.0", language="v0.18.0")
        check_language_rows(run, root, cue, GO_EXPORT, (
            ("v0.14.0", None),
            ("v0.16.1", None),
            ("v0.16.2", None),
            ("v0.17.0", None),
            ("v0.18.0", None),
            ("v0.18.1", go_too_new("v0.18.1", "v0.18.0")),
        ))
''')


if __name__ == "__main__":
    stage(*map(Path, sys.argv[1:]))
