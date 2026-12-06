"""Preserve both database-validation attempts; verify without rerunning experiments."""
import hashlib
import json
import re
import zipfile
from pathlib import Path

repo = Path(__file__).resolve().parents[1]
attempts = {'attempt1': Path.home()/'m5db-dec06',
            'attempt2': Path.home()/'m5db-v2-dec06'}
primary_path = repo/'milestone5/gemini-dec06/execution-results.json'
generated_path = repo/'milestone5/gemini-dec06/all_generated.jsonl'
generated = [json.loads(x) for x in generated_path.read_text().splitlines()]
by_key = {(r['method'],r['task_id']):r for r in generated}
payloads, reports = {}, {}
for label, folder in attempts.items():
    protocol = json.loads((folder/'protocol.json').read_text())
    for path, expected in protocol['original_sha256'].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected, path
    controls = json.loads((folder/'control-results.json').read_text())
    expected = protocol['control_expected']
    actual = [r['status'] for r in controls]
    if label == 'attempt1':
        assert len(controls) == 13 and len(expected) == 22
        assert actual[:12] == expected[:12]
        assert actual[12] == 'FAIL' and expected[12] == 'PASS'
        assert not (folder/'execution-results.json').exists(), 'Unexpected attempt1 candidates'
        reports[label] = {'status':'stopped_at_control_gate', 'controls_evaluated':13,
                          'control_mismatch_1_based':13,'candidate_evaluations':0}
    else:
        assert len(controls) == 23 and actual == expected
        rows = json.loads((folder/'execution-results.json').read_text())
        assert len(rows) == 30 and len({(r['method'],r['task_id']) for r in rows}) == 30
        assert all(r['status'] in ['PASS','FAIL'] for r in rows)
        summary = {}
        for mode, target in zip(['none','unconstrained','exact','range','oracle'],[5,4,5,5,5]):
            selected = [r for r in rows if r['method']=='bm25_'+mode]
            passed = sum(r['status']=='PASS' for r in selected)
            assert len(selected)==6 and passed==target
            summary[mode] = {'passes':passed,'tasks':6}
        for row in rows:
            original = by_key[row['method'],row['task_id']]
            assert original['package']=='mongoose'
            assert hashlib.sha256(original['code'].encode()).hexdigest()==row['code_sha256']
        reports[label] = {'status':'complete','controls_evaluated':23,
                          'expected_passes':actual.count('PASS'),
                          'expected_rejections':actual.count('FAIL'),
                          'candidate_evaluations':30,'summary':summary}
    for p in sorted(folder.rglob('*')):
        if p.is_file() and p.suffix in ['.json','.jsonl','.cjs']:
            payloads[label+'/'+p.relative_to(folder).as_posix()] = p.read_bytes()
for name in ['run_database_sensitivity.py','run_database_sensitivity_v2.py']:
    p=repo/'milestone5'/name
    payloads['scripts/'+name]=p.read_bytes()
    label='attempt1' if name=='run_database_sensitivity.py' else 'attempt2'
    protocol=json.loads(payloads[label+'/protocol.json'])
    assert hashlib.sha256(p.read_bytes()).hexdigest()==protocol['script_sha256'], name
assert payloads['attempt1/test.cjs']==payloads['attempt2/test.cjs'], 'Behavioral tests changed'
payloads['scripts/'+Path(__file__).name]=Path(__file__).read_bytes()
assert not any(re.search(rb'AIza[0-9A-Za-z_-]{35}',b) for b in payloads.values()), 'Possible key: stop'
out=repo/'milestone5/database-evidence-dec06'
out.mkdir(exist_ok=False)
archive=out/'database-validation-both-attempts.zip'
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
    for name,data in payloads.items(): z.writestr(name,data)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert all(z.read(name)==data for name,data in payloads.items())
manifest={'scope':'Post-hoc live-database model-name-neutral validation of six existing Mongoose tasks',
    'attempts':reports,'behavioral_test_identical_between_attempts':True,
    'primary_results_sha256':hashlib.sha256(primary_path.read_bytes()).hexdigest(),
    'original_generated_sha256':hashlib.sha256(generated_path.read_bytes()).hexdigest(),
    'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
    'files_sha256':{name:hashlib.sha256(data).hexdigest() for name,data in payloads.items()},
    'exclusions':'Docker database storage and installed dependencies; source, controls, fixtures and reported outcomes retained',
    'model_api_calls_during_archival':0}
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8',newline='\n')
(out/'.gitattributes').write_bytes(b'* -text\n')
print(json.dumps(reports,indent=2))
print('Verified archive:',archive)
print('Candidate code and primary results unchanged; no experiments rerun.')
