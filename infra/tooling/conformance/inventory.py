#!/usr/bin/env python3
"""Inventory the upstream test inputs without running or importing them."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys


PIN = {
    "version": "v0.16.1",
    "revision": "6d609d768f1686f9a3a2a20197cacdbb70e5c79d",
    "narHash": "sha256-mTj3XMWByNrKjm+/MOQGLyUKIv4JJ8i6Oaphbzls84U=",
}


def family(path):
    parts = path.parts
    if path.name.endswith("_test.go"):
        return "go-tests/" + path.parent.as_posix()
    for index, part in enumerate(parts[:-1]):
        if part in ("testdata", "test", "tests", "fixtures", "golden"):
            prefix = parts[:index + 1]
            # Distinguish evaluator and CLI sub-suites when present.
            if prefix in (("cue", "testdata"), ("cmd", "cue", "cmd", "testdata")) and index + 2 < len(parts):
                prefix = parts[:index + 2]
            return "/".join(prefix)
    if path.suffix == ".txtar":
        return "unclassified-archives/" + path.parent.as_posix()
    if parts[0] == ".github" and len(parts) > 2 and parts[1] == "workflows":
        return "upstream-ci"
    return None


def disposition(name):
    if name.startswith("go-tests/"):
        return "go-harness"
    if name.startswith("cue/testdata/"):
        return "evaluator-archive"
    if name == "cmd/cue/cmd/testdata/script":
        return "cli-script"
    if name.startswith("internal/_e2e/") or name == "upstream-ci":
        return "upstream-infrastructure"
    if name.startswith("unclassified-archives/"):
        raise ValueError(f"unclassified archive family: {name}")
    return "subsystem-fixture"


def grouped_files(root):
    groups = defaultdict(list)
    for file in sorted(root.rglob("*")):
        path = file.relative_to(root)
        name = family(path)
        if name and (file.is_file() or file.is_symlink()):
            groups[name].append((path, file))
    if not groups or not (root / "LICENSE").is_file():
        raise ValueError("expected the complete upstream source tree")
    return groups


def inventory(root, groups=None):
    if groups is None:
        groups = grouped_files(root)
    rows = []
    for name, files in sorted(groups.items()):
        digest = hashlib.sha256()
        formats = Counter()
        for path, file in files:
            formats["symlink" if file.is_symlink() else path.suffix or "none"] += 1
            data = str(file.readlink()).encode() if file.is_symlink() else file.read_bytes()
            digest.update(path.as_posix().encode() + b"\0" + hashlib.sha256(data).digest())
        rows.append([name, disposition(name), len(files), dict(formats), digest.hexdigest()])
    return {"formatVersion": 1, "pin": PIN,
            "columns": ["family", "disposition", "files", "formats", "sha256"],
            "families": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--check", type=Path, help="compare against a committed manifest")
    args = parser.parse_args()
    try:
        current = inventory(args.source)
        if args.check:
            expected = json.loads(args.check.read_text(encoding="utf-8"))
            if current != expected:
                before = {row[0]: row for row in expected["families"]}
                after = {row[0]: row for row in current["families"]}
                for key in sorted(before.keys() | after.keys()):
                    if before.get(key) != after.get(key):
                        print(f"inventory changed: {key}", file=sys.stderr)
                raise ValueError("upstream test inventory differs")
        else:
            # One family per line keeps the committed receipt reviewable.
            header = {key: value for key, value in current.items() if key != "families"}
            print(json.dumps(header, indent=2)[:-2] + ',\n  "families": [')
            print(",\n".join("    " + json.dumps(row, sort_keys=True) for row in current["families"]))
            print("  ]\n}")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
