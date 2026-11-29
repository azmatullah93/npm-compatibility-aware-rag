import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent/'date_fns'
spec = importlib.util.spec_from_file_location('date_fns_validation',ROOT/'validate.py')
validation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validation)

class DateFnsQuality(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)/'slice'
        shutil.copytree(ROOT,self.root,ignore=shutil.ignore_patterns('node_modules','__pycache__'))

    def change(self,name,fn):
        p=self.root/name
        data=json.loads(p.read_text())
        fn(data)
        p.write_text(json.dumps(data))

    def test_evidence(self): self.assertEqual(validation.validate(self.root)['controls_matched'],36)

    def test_live_report_is_validated_instead_of_archive(self):
        report = json.loads((self.root/'control-results.json').read_text())
        report['runs'].pop()
        live = self.root/'live.json'
        live.write_text(json.dumps(report))
        with self.assertRaises(AssertionError): validation.validate(self.root, report_path=live)

    def test_corrupt_doc(self):
        with (self.root/'snapshots/2.0.0/docs/upgradeGuide.md').open('a') as f: f.write('changed')
        with self.assertRaises(AssertionError): validation.validate(self.root)

    def test_missing_patch_control(self):
        self.change('control-results.json',lambda d:d['runs'][0]['rows'].pop())
        with self.assertRaises(AssertionError): validation.validate(self.root)

    def test_duplicate_timezone(self):
        self.change('control-results.json',lambda d:d['runs'].__setitem__(1,d['runs'][0]))
        with self.assertRaises(AssertionError): validation.validate(self.root)

    def test_forged_success(self):
        self.change('control-results.json',lambda d:d['runs'][0]['rows'][1]['observations'][0].update(actual=[2000,1,1,12]))
        with self.assertRaises(AssertionError): validation.validate(self.root)

    def test_infrastructure_not_negative(self):
        self.change('control-results.json',lambda d:d['runs'][0]['rows'][6].update(status='TIMEOUT'))
        with self.assertRaises(AssertionError): validation.validate(self.root)

    def test_forged_label(self):
        self.change('benchmark.json',lambda d:d['capabilities'][0]['labels'].update({'2.0.0':'supported'}))
        # Update report hash too, to exercise the semantic gate rather than only integrity.
        self.change('control-results.json',lambda d:d.update(benchmark_sha256=validation.digest(self.root/'benchmark.json')))
        with self.assertRaises(AssertionError): validation.validate(self.root)

if __name__ == '__main__': unittest.main()
