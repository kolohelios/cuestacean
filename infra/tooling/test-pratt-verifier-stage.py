"""Focused Linux host replay. Run with pinned Python and realized store inputs.

No Nix invocation. The published native DATA and untouched reviewed CUE are
independent references, never substitutes for the verifier's staged raw route.
"""

import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import unittest

TOOLING = Path(__file__).resolve().parent
PROBE = TOOLING / 'pratt-raw-probe.py'
STAGER = TOOLING / 'pratt-verifier-stage.py'
SLOTS = TOOLING / 'pratt-raw-probe' / 'slots.cue'
REPLAY = runpy.run_path(str(PROBE))
PINS, JQ, REVIEWED = (REPLAY[key] for key in ('PINS', 'JQ', 'REVIEWED'))
STORE = Path('/nix/store')
# Single-file paths and native DATA from the realized reviewed verifiers.
SCHEMA = STORE / 'nwqmbcp4kv5yv5r3akx72dc0c67x9zcq-schema.cue'
BRIDGE = STORE / 'gps26sfg7sxlh1qy3i47pq2jw8k22wv4-pratt-lowering-fragments.cue'
SELECTOR = STORE / 'v4sc45dy1zwkbb3byxmds07l8yq64h0h-pratt-lowering.cue'
OVERRIDE = STORE / '1p8195bhysdffw28rhpnrklr8my0ynld-pratt-lowering-no-increment.cue'
BODY = STORE / '03clck4r3g3q6rncar3wljwq6wfmh9ch-pratt-lowering-body.cue'
ADD = STORE / 'qys0akpg55pcr71mxvxkmklm0qskv83w-pratt-add-policy.cue'
TABLE_SOURCE = STORE / 'mlg3w4xyqfi043fxykfiy64fg9xddigw-source'
TABLES = TABLE_SOURCE / 'pratt-lowering-tables.cue'
TABLE_JSON = STORE / 'v92bgvzh6cl9lgclnkxkf15rzs8vylqd-cuestacean-native-pratt-tables/pratt-lowering-tables.json'
POLICY_JSON = STORE / 'kldsbd8b7q1wgjr425jwgswg0z4ajxn7-cuestacean-native-pratt-lowering-policy/pratt-lowering.json'
NATIVE = STORE / '438z72jnsak73fqvyfmh2h6alqnbhhjx-cuestacean-spec-export-0.1.0/bin/cuestacean-spec-export'
OWNERS = (BODY, ADD, TABLES)
TABLE_SHA = '025e97e6342c61d8a20f69a35d9bb15869b2690b243fee74cc49de3252f4001c'
RAW_STAGE_SHA = {
    'canonical': '5b57368b5fd80635d50fdc6cec1bdf11aa9de93555f1afb0ff8bbe63626f9876',
    'no-increment': '88e45eef803532a6d77fde2bbd92293f816e18cb363473fa398b8ea8f4695ca3',
}
LATE = r'^cases\.add\.op: conflicting values "lower" and "concat":$'


class VerifierStage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = cls.enterClassContext(tempfile.TemporaryDirectory(prefix='pratt-verifier-stage.'))
        cls.work = Path(scratch).resolve()
        cls.replay = REPLAY['Run'](cls.work)
        cls.meet = cls.work / 'meet.cue'

    def stage(self, selector, mode, *inputs, probe=PROBE, slots=SLOTS, bridge=BRIDGE, error=None):
        self.meet.unlink(missing_ok=True)
        result = subprocess.run((sys.executable, STAGER, probe, self.meet, slots, bridge, selector,
                                 mode, *inputs), cwd=self.work, timeout=8, capture_output=True,
                                env=dict(HOME=str(self.work), PATH='/nonexistent', LC_ALL='C'))
        self.assertEqual(result.stdout, b'')
        if error is not None:
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn(b'Pratt verifier staging failed:', result.stderr)
            self.assertIn(error.encode(), result.stderr)
            self.assertFalse(self.meet.exists())
        else:
            self.assertEqual((result.returncode, result.stderr), (0, b''))
            return self.meet.read_text(encoding='utf-8')

    def export(self, pin, label, **expect):
        return self.replay.cue(pin, label, SCHEMA, self.meet, **expect)

    def normalized(self, data):
        return self.replay.tool('normalize', JQ, '-S', '.', data=data)

    def test_selections_and_late_override(self):
        self.assertEqual(REPLAY['sha'](TABLE_JSON.read_bytes()), TABLE_SHA)
        for name, selector in (('canonical', SELECTOR), ('no-increment', OVERRIDE)):
            expected = self.replay.cue('reviewed', f'untouched {name}', SCHEMA, BRIDGE, selector, *OWNERS)
            normalized = self.normalized(expected)
            self.assertEqual(tuple(map(REPLAY['sha'], (expected, normalized))), REPLAY['POLICY_RECEIPTS'][name])
            reference = POLICY_JSON.read_bytes() if name == 'canonical' else normalized
            self.assertEqual(normalized, reference)
            for mode, inputs in (('raw', OWNERS), ('tables', (BODY, ADD, TABLE_JSON))):
                with self.subTest(name=name, mode=mode):
                    staged = self.stage(selector, mode, *inputs)
                    root = selector.read_text(encoding='utf-8').split('\n\n', 1)[1]
                    suffix = root.split('#PrattLowering', 1)[1]
                    self.assertTrue(staged.endswith(suffix))
                    if mode == 'raw':
                        self.assertEqual(REPLAY['sha'](self.meet.read_bytes()), RAW_STAGE_SHA[name])
                        self.assertTrue(staged.endswith(root.replace(
                            '#PrattLowering', '#ProbeBridge & RawBody & RawAdd & RawTables')))
                    else:
                        self.assertNotIn('let RawTables', staged)
                        self.assertIn('#ProbeBridge & RawBody & RawAdd & {', staged)
                    for pin in PINS:
                        result = self.export(pin, f'{mode} {name}')
                        self.assertEqual(result if mode == 'raw' else self.normalized(result),
                                         expected if mode == 'raw' else reference)
        staged = self.stage(SELECTOR, 'policy', POLICY_JSON)
        self.assertIn('#ProbeBridge & {', staged)
        self.assertNotIn('let Raw', staged)
        for pin in PINS:
            self.assertEqual(self.normalized(self.export(pin, 'policy canonical')), POLICY_JSON.read_bytes())
        staged = self.stage(OVERRIDE, 'policy', POLICY_JSON)
        self.assertTrue(staged.endswith(OVERRIDE.read_text(encoding='utf-8').split('#PrattLowering', 1)[1]))
        for pin in PINS:
            self.export(pin, 'late override', status=1, diagnose=(LATE,))

    def test_live_owner_variants(self):
        original = POLICY_JSON.read_bytes()
        for owner, edits in (
            (0, (('_frame.set_binding_power(', '_frame.set_binding_power_changed('),)),
            (1, (('_frame.binding_add(', '_frame.binding_changed('),)),
            (2, (('"parse_group"', '"parse_group_changed"'),)),
            (2, (('parseGroup:', 'temporaryKey:'), ('parseNot:', 'parseGroup:'), ('temporaryKey:', 'parseNot:'))),
            (2, (('value: method', 'value: "table_template"'),)),
        ):
            with self.subTest(owner=owner, edit=edits[0]):
                variant = self.work / 'variant.cue'
                text = OWNERS[owner].read_text(encoding='utf-8')
                for before, after in edits:
                    self.assertEqual(text.count(before), 2 if before == 'value: method' else 1)
                    text = text.replace(before, after)
                variant.write_text(text, encoding='utf-8')
                inputs = list(OWNERS)
                inputs[owner] = variant
                # Mixed directories mirror the verifiers; pass the actual variant operand.
                untouched = self.replay.cue('reviewed', 'mutated original layout', SCHEMA, BRIDGE, SELECTOR, *inputs)
                expected = self.normalized(untouched)
                self.assertNotEqual(expected, original)
                self.stage(SELECTOR, 'raw', *inputs)
                for pin in PINS:
                    self.assertEqual(self.export(pin, 'mutated raw'), untouched)
                if owner == 2:
                    table = self.work / 'variant.json'
                    table.write_bytes(self.replay.tool('native table variant', NATIVE,
                                                      TABLE_SOURCE / 'native-policy-package.cue', variant))
                    self.assertNotEqual(table.read_bytes(), TABLE_JSON.read_bytes())
                    self.stage(SELECTOR, 'tables', BODY, ADD, table)
                    for pin in PINS:
                        self.assertEqual(self.normalized(self.export(pin, 'mutated materialized table')), expected)

    def test_actual_json_slot_deletions_and_omissions(self):
        for mode, artifact, base, count, absent in (
            ('policy', POLICY_JSON, (), 47, 'cases.action'),
            ('tables', TABLE_JSON, (BODY, ADD), 9, 'aliases.parseIndex'),
        ):
            original = artifact.read_bytes()
            keys = [(section, key) for section, slots in json.loads(original).items()
                    if section in ('cases', 'aliases') for key in slots]
            self.assertEqual(len(keys), count)
            self.stage(SELECTOR, mode, *base)
            self.incomplete(f'absent {mode} operand', absent)
            for section, key in keys:
                slot = f'{section}.{key}'
                with self.subTest(mode=mode, slot=slot):
                    missing = json.loads(original)
                    del missing[section][key]
                    path = self.work / 'missing.json'
                    path.write_text(json.dumps(missing), encoding='utf-8')
                    self.stage(SELECTOR, mode, *base, path)
                    self.incomplete(f'{mode} minus {slot}', slot)

    def incomplete(self, label, slot):
        for pin in PINS:
            self.export(pin, label, status=1, diagnose=(rf'^{re.escape(slot)}: incomplete value ',))
            # Run requires exit 0, nonempty stdout, and empty stderr on eval.
            self.export(pin, label, action='eval')

    def test_json_literal_passes_data_not_source(self):
        expected = json.loads(POLICY_JSON.read_bytes())
        expected['cases']['minimum']['value'] = '\\(not_a_reference) 😁 /'
        path = self.work / 'changed.json'
        path.write_text(json.dumps(expected, indent=2, separators=('\n,', '\n:\n')), encoding='utf-8')
        self.stage(SELECTOR, 'policy', path)
        for pin in PINS:
            self.assertEqual(json.loads(self.export(pin, 'literal JSON')), expected)
        expected['typo'] = True
        path.write_text(json.dumps(expected), encoding='utf-8')
        self.stage(SELECTOR, 'policy', path)
        for pin in PINS:
            self.export(pin, 'closed materialized meet', status=1, diagnose=(r'^typo: field not allowed:$',))

    def test_bad_cli_inputs_fail_before_cue(self):
        for mode, inputs, diagnostic in (
            ('other', (), 'expected raw'),
            ('raw', OWNERS[:2], 'expected raw'),
            ('raw', (*OWNERS, OVERRIDE), 'expected raw'),
            ('raw', (BODY, ADD, TABLE_JSON), 'expected a .cue owner'),
            ('raw', (BODY, TABLES, ADD), 'owner anchors changed'),
            ('tables', (BODY, ADD, TABLES), 'must be a .json file'),
            ('policy', (ADD,), 'must be a .json file'),
            ('policy', (POLICY_JSON, POLICY_JSON), 'expected raw'),
        ):
            with self.subTest(mode=mode, diagnostic=diagnostic):
                self.stage(SELECTOR, mode, *inputs, error=diagnostic)
        self.stage(SELECTOR, 'policy', '--extra', error='expected PROBE_PY')
        self.stage(SELECTOR, 'policy', probe=self.work / PROBE.name, error='expected a regular file')
        self.stage(SELECTOR, 'policy', bridge=SLOTS, error='BRIDGE: expected the unchanged')
        fake = self.work / 'extra.cue'
        fake.write_bytes(OVERRIDE.read_bytes())
        self.stage(fake, 'raw', *OWNERS, error='expected the canonical or no-increment selector')
        fake = self.work / 'pratt-lowering-no-increment.cue'
        fake.write_bytes(OVERRIDE.read_bytes().replace(b'"lower"', b'"concat"'))
        self.stage(fake, 'policy', error='SELECTOR: expected the unchanged')
        changed_body = self.work / 'body.cue'
        changed_body.write_bytes(BODY.read_bytes().replace(b'\n\t\taction: ', b'\n\t\twrongAction: '))
        self.stage(SELECTOR, 'raw', changed_body, ADD, TABLES, error='body projection does not exactly cover')
        path = self.work / 'bad.json'
        for data, diagnostic in (
            (b'null', 'must be a JSON object'), (b'{} & {}', 'Extra data'),
            (b'{"x":NaN}', 'non-JSON numeric constant'),
            (b'{"x":1,"\\u0078":2}', 'duplicate key'), (b'{"x":"\xff"}', 'utf-8'),
            (b' ' * 65536 + b'{}', 'input cap exceeded'),
            (b'{"x":"' + b'x' * 65000 + b'"}', 'staged source cap exceeded'),
        ):
            with self.subTest(diagnostic=diagnostic):
                path.write_bytes(data)
                self.stage(SELECTOR, 'policy', path, error=diagnostic)


if __name__ == '__main__':
    unittest.main()
