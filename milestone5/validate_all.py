"""Validate both development slices offline; never aggregate controls into model scores."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def load_and_validate(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.validate()

if __name__ == '__main__':
    results = [load_and_validate('express_quality', ROOT/'validate.py'),
               load_and_validate('date_fns_quality', ROOT/'date_fns/validate.py'),
               load_and_validate('extra_quality', ROOT/'extra_families/validate.py')]
    print(json.dumps({'status':'development-evidence-validated','libraries':2,
                      'development_task_families':4,'model_trials':0,'slices':results},indent=2))
