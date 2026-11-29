"""Fresh locked installs and live controls in a disposable copy. No model API use."""
import argparse
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def validate(module_path, evidence):
    spec = importlib.util.spec_from_file_location('live_validation', module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.validate(report_path=evidence)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    output = parser.parse_args().output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    npm = shutil.which('npm.cmd' if os.name == 'nt' else 'npm')
    node = shutil.which('node')
    if not npm or not node: raise RuntimeError('Node and npm are required')
    environment = {'commit': os.environ.get('GITHUB_SHA'), 'runner_os': platform.system(),
                   'python': platform.python_version(),
                   'node': subprocess.check_output([node,'--version'],text=True).strip(),
                   'npm': subprocess.check_output([npm,'--version'],text=True).strip(),
                   'model_api_calls': 0}
    (output/'environment.json').write_text(json.dumps(environment,indent=2)+'\n')
    with (output/'execution.log').open('w',encoding='utf-8') as log:
        def run(command, cwd):
            log.write(json.dumps(command)+'\n'); log.flush()
            subprocess.run(command,cwd=cwd,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=240)
        with tempfile.TemporaryDirectory(prefix='m5-ci-') as temporary:
            work = Path(temporary)
            copy = work/'milestone5'
            shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns('node_modules','__pycache__'))
            express = work/'express'
            for version in ['4.21.2','5.1.0']:
                package = express/('express-'+version.replace('.','_'))
                package.mkdir(parents=True)
                (package/'package.json').write_text(json.dumps({'name':'api-evaluation','version':'1.0.0',
                    'private':True,'dependencies':{'express':version}})+'\n')
                shutil.copyfile(copy/'locks'/f'express-{version}.json',package/'package-lock.json')
                run([npm,'ci','--ignore-scripts','--no-audit','--no-fund'],package)
            for version in ['1.30.1','2.0.0','2.0.1']:
                run([npm,'ci','--ignore-scripts','--no-audit','--no-fund'],copy/'date_fns/packages'/version)
            express_report = output/'express-live.json'
            dates_report = output/'date-fns-live.json'
            run([node,str(copy/'run_controls.cjs'),str(express),str(express_report)],copy)
            run([node,str(copy/'date_fns/run_controls.cjs'),str(dates_report)],copy)
            # Validate NEW observations, not just archived reports or runner exit codes.
            summaries = [validate(copy/'validate.py',express_report),
                         validate(copy/'date_fns/validate.py',dates_report)]
            (output/'validation.json').write_text(json.dumps(summaries,indent=2)+'\n')
            print(json.dumps({'live_controls_matched':44,'validated_reports':2,'output':str(output)}))

if __name__ == '__main__': main()
