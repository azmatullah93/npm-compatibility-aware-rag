import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from validate import ROOT, compatibility, validate

class QualityGates(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'slice'
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns('__pycache__', 'date_fns', 'extra_families'))

    def alter(self, filename, change):
        p = self.root / filename
        data = json.loads(p.read_text())
        change(data)
        p.write_text(json.dumps(data))

    def test_real_evidence(self):
        self.assertEqual(validate(self.root)['controls_matched'], 8)

    def test_live_report_is_validated_instead_of_archive(self):
        report = json.loads((self.root/'control-results.json').read_text())
        report['rows'].pop()
        live = self.root/'live.json'
        live.write_text(json.dumps(report))
        with self.assertRaises(AssertionError): validate(self.root, report_path=live)

    def test_missing_metadata_is_unknown(self):
        case = {'labels': {'4.21.2': 'supported'}}
        self.assertEqual(compatibility(case, '5.1.0'), 'unknown')

    def test_corrupt_source(self):
        with (self.root / 'sources/migration.mdx').open('a') as f:
            f.write('changed')
        with self.assertRaises(AssertionError): validate(self.root)

    def test_wrong_label(self):
        self.alter('benchmark.json', lambda b: b['cases'][0]['labels'].update({'5.1.0': 'supported'}))
        with self.assertRaises(AssertionError): validate(self.root)

    def test_changed_corpus(self):
        self.alter('corpus.json', lambda b: b[0].update(text='invented documentation'))
        with self.assertRaises(AssertionError): validate(self.root)

    def test_missing_control(self):
        self.alter('control-results.json', lambda b: b['rows'].pop())
        with self.assertRaises(AssertionError): validate(self.root)

    def test_lock_tampering(self):
        with (self.root / 'locks/express-4.21.2.json').open('a') as f: f.write(' ')
        with self.assertRaises(AssertionError): validate(self.root)

    def test_duplicate_control(self):
        self.alter('control-results.json', lambda b: b['rows'].__setitem__(0, copy.deepcopy(b['rows'][1])))
        with self.assertRaises(AssertionError): validate(self.root)

    def test_infrastructure_is_not_expected_negative(self):
        self.alter('control-results.json', lambda b: b['rows'][4].update(status='TIMEOUT'))
        with self.assertRaises(AssertionError): validate(self.root)

    def test_mutant_survival(self):
        self.alter('control-results.json', lambda b: b['rows'][2].update(status='PASS'))
        with self.assertRaises(AssertionError): validate(self.root)

    def test_changed_runner(self):
        with (self.root / 'run_controls.cjs').open('a') as f: f.write('// change')
        with self.assertRaises(AssertionError): validate(self.root)

if __name__ == '__main__': unittest.main()
