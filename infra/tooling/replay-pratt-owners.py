"""Compare each original Pratt owner through the library, CLI and both Go pins."""

import json
import runpy
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

CONSUMER = "ac2671591f1954fbc70d2c6c88e4bdcbc64a785367643d38af1924b0ff27f499"
TEST = "82c74f217b23e1fb16bb9430ee9cadf16e672a5bbb67788c3a96b06f6e479793"
OUTPUT_LIMIT = 65_536  # The original Rust test's parsed process-output bound.
PACKAGE = "a93d2b02de3194196c0dab5ae5d39382721fe78329dd2ffb6f5b7915fc7644c8"
# Whole compact, sorted expectations from the original Rust test constructors.
OWNERS = (
    ("body", "pratt-lowering-body.cue",
     "b96f8d4efe40d3913c5cb8fb05c9f04d8dde840b3aaf70e01aa0659fffdf23ba",
     "b5e64b7b0c0f61d504e88918a6ae69ab43ae5b452a5eb410decf20635525d70e"),
    ("add", "pratt-add-policy.cue",
     "df8039b59562fbd1f704d45d68ef732009ffa71aea65c87ea9b42828c003f9ec",
     "40aadbf11bf78aa77a9b47f66e6cffb4eac7d6f40693e29b2b7656d3dde99f38"),
    ("tables", "pratt-lowering-tables.cue",
     "1e6d3d0c26184b1b7829e81755543d2481fa78a6ada9c2c228faeb6de1e2f04f",
     "ef193abda9a9300b04a28ef0a9e1541bf0d142c078a9ecfc59954d0b412df6b1"),
)


def locked(path, digest):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == digest, path.name
    return data


def replay(p, root, canon, api, cli, pins):
    package = locked(root / "native-policy-package.cue", PACKAGE)
    inputs = [(name, locked(root / source, digest), want) for name, source, digest, want in OWNERS]
    assert all(tag in inputs[0][1] for tag in (b"#PrattLoweringBody", b"let L", b"let R"))
    assert all(tag not in inputs[1][1] for tag in (b"#PrattLoweringBody", b"let "))
    for name, owner, want in inputs:
        native = {"package.cue": package, "owner.cue": owner}
        foreign = {"different-package.cue": package, "different-owner.cue": owner}
        for reverse in (False, True):
            raw = p.run("native-api", api, name, [], native, reverse=reverse)
            value = json.loads(raw)
            assert sha256(canon(value)).hexdigest() == want, (name, reverse)
            for repeat in (1, 2):
                out = p.run("native-cli", cli, f"{name}-repeat-{repeat}", [], native, reverse=reverse)
                assert len(out) <= OUTPUT_LIMIT and out == raw, (name, reverse, repeat)
            for lane, cue in pins:
                out = p.run(lane, cue, name, ["export"], foreign, reverse=reverse)
                assert len(out) <= OUTPUT_LIMIT, (name, reverse, lane, len(out))
                assert canon(json.loads(out)) == canon(value), (name, reverse, lane)


def main():
    if not __debug__:
        raise RuntimeError("replay requires assertions")
    root, helper, api, cli, reviewed, candidate, out = (Path(arg).resolve() for arg in sys.argv[1:])
    locked(root / "spec-export/tests/pratt_policy.rs", TEST)
    locked(helper, CONSUMER)
    assert len({api, cli, reviewed, candidate}) == 4 and all(t.is_file() for t in (api, cli, reviewed, candidate))
    lib = runpy.run_path(str(helper))
    with tempfile.TemporaryDirectory() as temp:
        p = lib["Processes"](Path(temp) / "pratt-owners")
        home = p.home / "home"
        home.mkdir()
        p.env["HOME"] = str(home)
        replay(p, root, lib["canonical"], api, cli, (("reviewed", reviewed), ("candidate", candidate)))
    assert len(p.rows) == 30
    with out.open("x", encoding="utf-8") as stream:
        json.dump({"observations": p.rows}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Pratt standalone owners: six native API, twelve native CLI, six Go calls per pin")


if __name__ == "__main__":
    main()
