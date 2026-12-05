#!/usr/bin/env python3
"""Replay #401's string PROGRAM exports; never build or stage production inputs."""

import hashlib
import json
from pathlib import Path
import subprocess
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
SETTINGS = ((OLD, ()), (NEW, ()), *((NEW, ("--language-version", f"v0.{x}"))
                                  for x in ("16.1", "17.0", "18.0")))
OPS = ("advance", "advanceChar", "break", "reject", "repeat", "setFlag", "while")
BLOCKER = b"#StringLiteralScanner.body.0: 7 errors in empty disjunction:"
SITES = (
    '{op: "if", condition: #WideSurrogate, then: [{op: "setFlag", value: true}]}',
    '{op: "if", condition: {op: "flagIs", value: true}, '
    'then: [{op: "reject", reason: "invalid Unicode scalar escape"}]}',
)


def replace(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after, 1)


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

    def digest(data):
        return hashlib.sha256(data).hexdigest()

    old, new = SETTINGS[:2]
    for setting, version in ((old, b"v0.16.1"), (new, b"v0.18.0")):
        info = success(run(setting, "version"))
        assert b"CUE language version " + version in info and b"go1.26.10" in info, info
    raw_source = FRAG.read_text(encoding="utf-8")
    patch = raw_source
    for site in SITES:
        patch = replace(patch, site, "#ScanIf & " + site)
    fixed = stage("two-meets", patch)
    assert digest(fixed.read_bytes()) == "6cfc1aecd66520bf046aec1fd7b90b22cf9d70b89d478e50a5fa5ac130421319"
    for name in SELECTORS:
        selector = SOURCE / (name + ".cue")
        baseline = success(export(old, SCHEMA, FRAG, selector))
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
        one = stage(f"one-meet-{i}", replace(raw_source, site, "#ScanIf & " + site))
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


if __name__ == "__main__":
    checkout = Path(__file__).resolve().parents[2] / "bootstrap"
    for name in (SCHEMA.name, FRAG.name, *(s + ".cue" for s in SELECTORS)):
        assert (checkout / name).read_bytes() == (SOURCE / name).read_bytes(), name
    with tempfile.TemporaryDirectory(prefix="string-literal-closedness-") as temp:
        replay(Path(temp))
