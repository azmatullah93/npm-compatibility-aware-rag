import importlib.util,json,shutil,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('extra_validation',ROOT/'extra_families/validate.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class ExtraFamilyTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        base=Path(self.temp.name)
        self.root=base/'extra_families'
        shutil.copytree(ROOT/'extra_families',self.root,ignore=shutil.ignore_patterns('__pycache__'))
        for v in ['1.30.1','2.0.0','2.0.1']:
            target=base/'date_fns/packages'/v;target.mkdir(parents=True)
            shutil.copyfile(ROOT/'date_fns/packages'/v/'package-lock.json',target/'package-lock.json')
    def change(self,fn):
        p=self.root/'control-results.json';data=json.loads(p.read_text());fn(data);p.write_text(json.dumps(data))
    def test_real_controls(self):self.assertEqual(module.validate(self.root)['controls_matched'],48)
    def test_missing_family(self):
        self.change(lambda d:d['runs'][0]['rows'].pop())
        with self.assertRaises(AssertionError):module.validate(self.root)
    def test_timeout_not_negative(self):
        self.change(lambda d:d['runs'][0]['rows'][1].update(status='TIMEOUT'))
        with self.assertRaises(AssertionError):module.validate(self.root)
    def test_fake_success(self):
        self.change(lambda d:d['runs'][0]['rows'][0]['observations'][0].update(actual='wrong'))
        with self.assertRaises(AssertionError):module.validate(self.root)
    def test_mutant_survives(self):
        def survive(d):
            for o in d['runs'][0]['rows'][2]['observations']:o.update(actual=o['expected'],passed=True)
        self.change(survive)
        with self.assertRaises(AssertionError):module.validate(self.root)
    def test_source_tamper(self):
        with (self.root/'snapshots/1.30.1/format/index.js').open('a') as f:f.write('changed')
        with self.assertRaises(AssertionError):module.validate(self.root)
