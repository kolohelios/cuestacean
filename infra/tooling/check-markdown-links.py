"""Check local inline Markdown destinations against a repository path inventory."""

import json
import posixpath
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit


LINK = re.compile(r"(?<!\\)\[[^\]\n]*\]\(\s*(?:<([^>\n]+)>|([^\s)]+))")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


def broken_links(root, paths):
    known = {"."}
    for name in paths:
        known.add(name)
        known.update(parent.as_posix() for parent in Path(name).parents)
    for name in sorted(paths):
        if not name.endswith(".md"):
            continue
        fence = None
        for line_no, line in enumerate((root / name).read_text(encoding="utf-8").splitlines(), 1):
            mark = FENCE.match(line)
            if mark:
                marker, rest = mark.groups()
                if fence is None:
                    fence = marker
                elif marker.startswith(fence) and not rest.strip():
                    fence = None
                continue
            if fence is not None:
                continue
            for match in LINK.finditer(line):
                destination = match[1] or match[2]
                # External destinations do not need URL validation here.
                if destination.startswith(("/", "#")) or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", destination):
                    continue
                target = unquote(urlsplit(destination).path)
                if target and posixpath.normpath(posixpath.join(posixpath.dirname(name), target)) not in known:
                    yield f"{name}:{line_no}: missing relative target: {destination}"


def main():
    root, manifest = map(Path, sys.argv[1:])
    errors = list(broken_links(root, json.loads(manifest.read_text(encoding="utf-8"))))
    for error in errors:
        print(error, file=sys.stderr)
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())
