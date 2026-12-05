#!/usr/bin/env python3
"""Replay #401's string PROGRAM exports or stage sources for the opt-in bundle."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


STORE = Path("/nix/store")
OLD = STORE / "nzipa1yaw7f0zbdzkvqmqii100bzf5m2-cue-0.16.1/bin/cue"
NEW = STORE / "23fs1sgwjxjpyf2zs5p27dhfl1yq2jyh-cue-v018-candidate-0.18.0/bin/cue"
JQ = STORE / "5gzyrb8fdgqcj9qyg0dhz5c20m0k4b78-jq-1.8.2-bin/bin/jq"
SOURCE = STORE / "88cwgh5vsv8flyfwlps6bl3ks8b68l08-source"
BUNDLE = STORE / "h42ijq275fl447i8h7aml2fpz3rhcnw6-cuestacean-bootstrap-json"
SCHEMA = SOURCE / "scanner-schema.cue"
FRAG = SOURCE / "string-literal-fragments.cue"
SELECTORS = ("string-literal", *(f"tests/valid/string-{x}" for x in (
    "no-unicode", "no-wide", "nested", "unrolled",
)))
REVIEWED_SOURCES = {
    "scanner-schema.cue": "0c6778a4d2433bb755af0bf9ce14157cb6090ecfe7ba0c1b776bbd0f8a005f62",
    "string-literal-fragments.cue": "f3f50ec958bb75f2f7fa3eaec78aaf424b7a646647f88d3379edcf0c0549efe0",
    "string-literal.cue": "adcaef7b1cc4ddf048e56d8cf81ccc80495f6fb8b6b615f9a6ad38a799daa355",
    "tests/valid/string-no-unicode.cue": "75e2841b4fd3a2bd193047456e09fac014712197457230a8bbd27dea4b29b7b1",
    "tests/valid/string-no-wide.cue": "f394918656a90689d02c5aab784ab26de538664f02a4ff616a3c1a1f7060dc36",
    "tests/valid/string-nested.cue": "c70333fb259520b6cccfef9b5b18f5b3e57906694f644d58fce8e69044869be7",
    "tests/valid/string-unrolled.cue": "8d1e1cdec3ecc5ca23135717c597cdeebd700fed215db976c8fc5bc6b38c49ab",
}
STAGED_SHA256 = "6cfc1aecd66520bf046aec1fd7b90b22cf9d70b89d478e50a5fa5ac130421319"
SETTINGS = ((OLD, ()), (NEW, ()), *((NEW, ("--language-version", f"v0.{x}"))
                                  for x in ("16.1", "17.0", "18.0")))
OPS = ("advance", "advanceChar", "break", "reject", "repeat", "setFlag", "while")
BLOCKER = b"#StringLiteralScanner.body.0: 7 errors in empty disjunction:"
SITES = (
    '{op: "if", condition: #WideSurrogate, then: [{op: "setFlag", value: true}]}',
    '{op: "if", condition: {op: "flagIs", value: true}, '
    'then: [{op: "reject", reason: "invalid Unicode scalar escape"}]}',
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def replace(text, before, after):
    require(text.count(before) == 1, f"scratch edit anchor changed: {before!r}")
    return text.replace(before, after, 1)


def type_site(text, site):
    return replace(text, site, "#ScanIf & " + site)


def stage_meet(output, source, fixture, inputs):
    require(fixture in SELECTORS, f"unsupported string fixture: {fixture}")
    names = (SCHEMA.name, FRAG.name, fixture + ".cue")
    require(tuple(inputs) == tuple(source / name for name in names), "unexpected ordered string tuple")
    originals = [path.read_bytes() for path in inputs]
    for name, data in zip(names, originals, strict=True):
        require(digest(data) == REVIEWED_SOURCES[name], f"reviewed source drift: {name}")
    # Add the schema at both owners, before the closed steps are projected.
    patch = originals[1].decode("utf-8")
    for site in SITES:
        patch = type_site(patch, site)
    repaired = patch.encode("utf-8")
    require(digest(repaired) == STAGED_SHA256, "unexpected staged string fragments")
    with output.open("xb") as staged:
        staged.write(repaired)


def check_stage_guards(work):
    output = work / "unexpected.cue"

    def rejects(source, fixture, inputs, reason):
        try:
            stage_meet(output, source, fixture, inputs)
        except ValueError as exc:
            require(str(exc) == reason and not output.exists(), exc)
        else:
            raise ValueError("string stager accepted a changed tuple")

    unordered = "unexpected ordered string tuple"
    for fixture in SELECTORS:
        selector = SOURCE / (fixture + ".cue")
        inputs = (SCHEMA, FRAG, selector)
        other = SOURCE / (next(name for name in SELECTORS if name != fixture) + ".cue")
        rejects(SOURCE, fixture, (FRAG, SCHEMA, selector), unordered)
        rejects(SOURCE, fixture, (*inputs, other), unordered)
        rejects(SOURCE, fixture, inputs[:2], unordered)
        rejects(SOURCE, fixture, (SCHEMA, FRAG, other), unordered)
        source = work / "drift"
        copies = tuple(source / path.relative_to(SOURCE) for path in inputs)
        for path in copies:
            path.parent.mkdir(parents=True, exist_ok=True)
        for changed in inputs:
            for path, copy in zip(inputs, copies, strict=True):
                copy.write_bytes(path.read_bytes() + (b"\n" if path == changed else b""))
            rejects(source, fixture, copies, f"reviewed source drift: {changed.relative_to(SOURCE)}")
    original = (SCHEMA, FRAG, SOURCE / "string-literal.cue")
    rejects(SOURCE, "identifier", original, "unsupported string fixture: identifier")
    output.write_bytes(b"existing output\n")
    try:
        stage_meet(output, SOURCE, "string-literal", original)
    except FileExistsError:
        require(output.read_bytes() == b"existing output\n", "stager clobbered existing output")
    else:
        raise ValueError("string stager replaced existing output")
    print("Bundle stager rejects changed order, membership, selector, source bytes and existing output")


def success(result):
    assert result.returncode == 0 and not result.stderr, result
    return result.stdout


def reject(result, message=None):
    assert result.returncode == 1 and not result.stdout and result.stderr, result
    assert b"not found" not in result.stderr and b"undefined" not in result.stderr, result.stderr
    if message is not None:
        assert message in result.stderr, result.stderr
    return result.stderr


def meet(path, expr):
    for key in reversed(path):
        expr = "[" + "_, " * key + expr + ", ...]" if isinstance(key, int) else f"{{{key}: {expr}}}"
    return "#StringLiteralScanner & " + expr


def replay(work):
    for home in ("old", "new"):
        (work / home).mkdir()

    def run(setting, verb, *files):
        cli, flags = setting
        options = {"export": ("--out", "json"), "vet": ("-c=false",)}
        env = dict(HOME=str(work / ("old" if cli == OLD else "new")),
                   PATH="/nonexistent", CUE_REGISTRY="none", LC_ALL="C", TZ="UTC")
        return subprocess.run([cli, *flags, verb, *options.get(verb, ()), *files],
                              cwd=work, env=env, timeout=15, capture_output=True)

    def stage(name, text):
        dest = work / (name + ".cue")
        dest.write_text(text, encoding="utf-8")
        return dest

    def source(name, text):
        return stage(name, "package bootstrap\n" + text + "\n")

    def export(setting, *files):
        return run(setting, "export", *files)

    def phase_failure(setting, files, first=None):
        err = reject(export(setting, *files))
        if first is not None:
            assert err.splitlines()[0] == first, err
        for verb in ("eval", "vet"):
            assert reject(run(setting, verb, *files)) == err
        return err

    def normal(raw):
        return success(subprocess.run([JQ, "-S", "."], input=raw, cwd=work,
                                      env={"LC_ALL": "C"}, timeout=15, capture_output=True))

    old, new = SETTINGS[:2]
    for setting, version in ((old, b"v0.16.1"), (new, b"v0.18.0")):
        info = success(run(setting, "version"))
        assert b"CUE language version " + version in info and b"go1.26.10" in info, info
    check_stage_guards(work)
    for name in SELECTORS:
        selector = SOURCE / (name + ".cue")
        fixed = work / (selector.stem + "-meet.cue")
        stage_meet(fixed, SOURCE, name, (SCHEMA, FRAG, selector))
        baseline = success(export(old, SCHEMA, FRAG, selector))
        assert success(export(old, SCHEMA, FRAG, selector)) == baseline, name
        for verb in ("eval", "vet"):
            success(run(old, verb, SCHEMA, FRAG, selector))
            success(run(new, verb, SCHEMA, fixed, selector))
        normalized = normal(baseline)
        assert normalized == (BUNDLE / (name + ".json")).read_bytes(), name
        for setting in SETTINGS:
            if setting != old:
                failure = phase_failure(setting, (SCHEMA, FRAG, selector), BLOCKER)
                prefix = b"#StringLiteralScanner.body.0.op: conflicting values "
                expected = [prefix + f'"{op}" and "if":'.encode() for op in OPS]
                assert [line for line in failure.splitlines() if line.startswith(prefix)] == expected
                assert (b"body.0: 7 errors in empty disjunction:" in failure.splitlines()) == (name == "string-literal")
            for _ in range(2):
                result = success(export(setting, SCHEMA, fixed, selector))
                assert result == baseline and normal(result) == normalized, (setting, name)
        print(f"{name}: {len(baseline)} raw {digest(baseline)}; "
              f"{len(normalized)} normalized {digest(normalized)}")

    # One nested projected if is enough. Selecting #ScanIf exposes the child
    # error; keeping #ScanStatement at the outside prints only the seven clashes.
    leaf = '{op: "if", condition: {op: "hasByte"}, then: []}'
    outer = leaf.replace("[]", "[for step in #F {step}]")
    for shape, value, contribution, error in (
        ("flat", "#ScanIf", "[for step in #F {step}]", b"out.0.else: field not allowed:"),
        ("outer-if", "#ScanIf", f"[{outer}]", b"out.0.then.0: 8 errors in empty disjunction:"),
        ("outer-union", "#ScanStatement", f"[{outer}]", b"out.0: 7 errors in empty disjunction:"),
    ):
        text = f"#F: [{leaf}]\nout: [...{value}] & {contribution}"
        original = (SCHEMA, source(shape, text))
        baseline = success(export(old, *original))
        for setting in SETTINGS[1:]:
            err = phase_failure(setting, original, error)
            if shape == "outer-if":
                assert b"out.0.then.0.else: field not allowed:" in err
            if shape == "outer-union":
                assert b".else: field not allowed:" not in err
        for label, control in (
            ("typed", replace(text, f"#F: [{leaf}]", f"#F: [#ScanIf & {leaf}]")),
            ("bare", text.split("\n", 1)[1].replace("[for step in #F {step}]", f"[{leaf}]")),
        ):
            files = (SCHEMA, source(shape + "-" + label, control))
            for setting in (old, new):
                assert json.loads(success(export(setting, *files))) == json.loads(baseline), (shape, label, setting)
    direct = (SCHEMA, source("indexed", f"#F: [{leaf}]\nout: [...#ScanIf] & [#F[0]]"))
    for setting in (old, new):
        phase_failure(setting, direct, b"out.0.else: field not allowed:")
    no_default = source("required", '#F: [{op: "if"}]\nout: [{else: [1]}] & [for step in #F {step}]')
    pratt_shape = source("embedding", "#Body: {a: 1}\n#Body\n{b: 2}")
    assert json.loads(success(export(old, no_default))) == {"out": [{"op": "if", "else": [1]}]}
    for setting in SETTINGS[1:]:
        phase_failure(setting, (no_default,), b"out.0.else: field not allowed:")
        if setting[1] and setting[1][-1] in ("v0.16.1", "v0.17.0"):
            assert json.loads(success(export(setting, pratt_shape))) == {"a": 1, "b": 2}
        else:
            phase_failure(setting, (pratt_shape,), b"b: field not allowed:")
    print("shape controls: flat else rejection, nested 8, outer 7; no-default and language contrasts pass")

    selector = SOURCE / "string-literal.cue"
    fixed = work / "string-literal-meet.cue"
    raw_source = FRAG.read_text(encoding="utf-8")
    patch = fixed.read_text(encoding="utf-8")
    probe = source("wide-projection", "#WideProbe: [#ScanAdvance, #ScanIf, #ScanRepeat, #ScanIf]"
                   " & [for step in #WideUnicodeEscape {step}]")
    baseline = success(export(old, SCHEMA, FRAG, selector))
    for fragments in (FRAG, fixed):
        assert success(export(old, SCHEMA, fragments, selector, probe)) == baseline
    for setting in SETTINGS[1:]:
        err = phase_failure(setting, (SCHEMA, FRAG, selector, probe), BLOCKER)
        for site in (b"#WideProbe.1.then.0", b"#WideProbe.3"):
            assert site + b".else: field not allowed:" in err
        assert success(export(setting, SCHEMA, fixed, selector, probe)) == baseline
    print("real wide projection: both omitted else fields rejected before the two meets")

    outer_only = stage("outer-meet", replace(raw_source, 'body: [{\n\t\top: "if"',
                                            'body: [#ScanIf & {\n\t\top: "if"'))
    phase_failure(new, (SCHEMA, outer_only, selector), BLOCKER)
    for i, site in enumerate(SITES):
        one = stage(f"one-meet-{i}", type_site(raw_source, site))
        phase_failure(new, (SCHEMA, one, selector), BLOCKER)
    wide = ("body", 0, "then", 1, "body", 0, "else", 0, "then", 1, "else", 0, "else", 0, "then")
    for i, path in enumerate((wide + (1, "then", 0), wide + (3,))):
        overlay = source(f"refine-{i}", meet(path + ("else",), '[{op: "advance"}]'))
        expected = success(export(old, SCHEMA, FRAG, overlay))
        shape = json.loads(baseline)
        node = shape
        for key in path:
            node = node[key]
        assert node["else"] == []
        node["else"] = [{"op": "advance"}]
        assert shape == json.loads(expected)
        for setting in (old, new):
            assert success(export(setting, SCHEMA, fixed, overlay)) == expected
        site = SITES[i]
        frozen = stage(f"frozen-{i}", replace(patch, site, site[:-1] + ", else: []}"))
        assert success(export(new, SCHEMA, frozen, selector)) == baseline
        phase_failure(new, (SCHEMA, frozen, overlay))
        print(f"live else {i}: {len(expected)} raw {digest(expected)}; frozen counterexample rejected")

    extra_root = source("closed-root", "#StringLiteralScanner & {surprise: true}")
    for setting, fragments in ((old, FRAG), (new, fixed)):
        phase_failure(setting, (SCHEMA, fragments, extra_root), b"surprise: field not allowed:")
        for i, child, diag in (
            (0, 'else: [{op: "advance", surprise: true}]', b".else.0.surprise: field not allowed:"),
            (1, 'else: [{op: "bogus"}]', b'and "bogus":'),
        ):
            site = SITES[i]
            mutant = stage(f"bad-else-{i}", replace(fragments.read_text(encoding="utf-8"),
                                                    site, site[:-1] + ", " + child + "}"))
            err = phase_failure(setting, (SCHEMA, mutant, selector))
            if setting == new:
                assert diag in err, err
        for label, before, after, name in (
            ("range-else", '], else: [{op: "setFlag", value: true}]},',
             '], else: [{op: "setFlag", value: "no"}]},', "string-literal"),
            ("repeat-bound", 'op: "repeat", count: 8', 'op: "repeat", count: 65', "string-literal"),
            ("nested-rejection", 'condition: #LowTail, then: [{op: "reject", reason: "unexpected low surrogate escape"}]',
             'condition: #LowTail, then: [{op: "reject", reason: ""}]', "tests/valid/string-nested"),
        ):
            bad = stage(label, replace(fragments.read_text(encoding="utf-8"), before, after))
            phase_failure(setting, (SCHEMA, bad, SOURCE / (name + ".cue")))
    print("closedness controls: explicit root meet, recursive else fields/opcode, range else, repeat, nested override")


def main():
    args = sys.argv[1:]
    if args:
        require(len(args) == 7 and args[0] == "--stage-string-meet",
                "usage: string-literal-closedness-probe.py [--stage-string-meet OUT SOURCE FIXTURE SCHEMA FRAGMENTS SELECTOR]")
        _, output, source, fixture, *inputs = args
        stage_meet(Path(output), Path(source), fixture, tuple(map(Path, inputs)))
        return
    require(__debug__, "replay requires Python assertions")
    checkout = Path(__file__).resolve().parents[2] / "bootstrap"
    for name in REVIEWED_SOURCES:
        require((checkout / name).read_bytes() == (SOURCE / name).read_bytes(), f"source differs: {name}")
    with tempfile.TemporaryDirectory(prefix="string-literal-closedness-", dir="/tmp") as temp:
        replay(Path(temp))


if __name__ == "__main__":
    main()
