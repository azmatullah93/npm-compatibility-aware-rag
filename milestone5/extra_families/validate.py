"""Offline validation of newly recorded local controls."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def load(root,name):return json.loads((root/name).read_text(encoding='utf-8'))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def validate(root=ROOT):
    if not __debug__:raise RuntimeError('Do not disable assertions')
    b=load(root,'benchmark.json');p=load(root,'provenance.json');r=load(root,'control-results.json')
    versions=['1.30.1','2.0.0','2.0.1'];zones=['UTC','America/New_York']
    assert b['split']=='development-only' and b['versions']==versions and b['timezones']==zones
    assert len(p['files'])==6 and {(f['version'],f['member']) for f in p['files']}=={
        (v,m) for v in versions for m in ['format/index.js','is_after/index.js' if v=='1.30.1' else 'isAfter/index.js']}
    for source in p['files']:assert digest(root/source['file'])==source['sha256']
    # Lock hashes bind this extension to the already preserved release installations.
    for version in versions:assert digest(root.parent/f'date_fns/packages/{version}/package-lock.json')==p['locks'][version]
    assert r['kind']=='trusted-development-controls-not-model-results'
    assert r['runner_sha256']==digest(root/'run.cjs') and r['benchmark_sha256']==digest(root/'benchmark.json')
    families={f['id']:f for f in b['families']}
    assert len(b['families'])==len(families)==2 and set(families)=={'format-tokens','comparison-arity'}
    assert len(r['runs'])==2 and {x['timezone'] for x in r['runs']}==set(zones)
    for run in r['runs']:
        assert run['resolved_timezone']==run['timezone']
        keys={(f,i,v) for f in families for i in ['correct','migration','mutant-one','mutant-two'] for v in versions}
        assert len(run['rows'])==len(keys)==24
        assert {(x['family'],x['id'],x['version']) for x in run['rows']}==keys
        for row in run['rows']:
            family= families[row['family']];case=row['id'];old=row['version']=='1.30.1'
            expected='PASS' if case=='correct' else 'ASSERTION_FAILURE' if case.startswith('mutant') else (
                ('PASS' if old else 'EXPECTED_RANGE_ERROR') if row['family']=='format-tokens' else ('LEGACY_FALSE' if old else 'EXPECTED_TYPE_ERROR'))
            assert row['timezone']==run['timezone']
            assert family['expected'][case][row['version']]==row['expected']==row['status']==expected and row['matched'] is True
            assert len(row['observations'])==len(family['fixtures'])==3
            passes=[]
            for obs,fixture in zip(row['observations'],family['fixtures']):
                assert obs['input']==fixture['input']
                if expected in ('EXPECTED_RANGE_ERROR','EXPECTED_TYPE_ERROR'):
                    assert obs['error']==('RangeError' if expected=='EXPECTED_RANGE_ERROR' else 'TypeError')
                    assert isinstance(obs['message'],str) and obs['message']
                elif expected=='LEGACY_FALSE':assert obs['error'] is None and obs['actual'] is False
                else:
                    assert obs['expected']==fixture['expected']
                    good=obs['actual']==fixture['expected']
                    assert obs['passed'] is good
                    passes.append(good)
            if expected=='PASS':assert all(passes)
            if expected=='ASSERTION_FAILURE':assert passes and not all(passes)
    return {'development_task_families':2,'release_family_pairs':6,'controls_matched':48,'model_trials':0,
            'independent_human_review':False,'complete_task_evaluation':False}
if __name__=='__main__':print(json.dumps(validate(),indent=2))
