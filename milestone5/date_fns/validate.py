"""Offline evidence validation. Requires no npm installation or network."""
import hashlib
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
VERSIONS = ['1.30.1','2.0.0','2.0.1']
IDS = ['legacy-string','date-object','parse-iso','invalid-date','offset-mutant','noop-mutant']
FIXTURES = [('2020-02-28',1,[2020,2,29]),('2020-02-29',1,[2020,3,1]),
            ('2019-12-31',1,[2020,1,1]),('2020-03-01',-1,[2020,2,29]),('2020-03-08',1,[2020,3,9])]

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read(root, name): return json.loads((root/name).read_text(encoding='utf-8'))
def expected_status(case, version):
    if case == 'invalid-date': return 'INVALID_DATE'
    if case.endswith('mutant'): return 'ASSERTION_FAILURE'
    if case == 'legacy-string' and version != '1.30.1': return 'INVALID_DATE'
    if case == 'parse-iso' and version == '1.30.1': return 'API_UNAVAILABLE'
    return 'PASS'

def validate(root=ROOT, report_path=None):
    if not __debug__: raise RuntimeError('Do not run with python -O')
    source = read(root,'provenance.json')
    bench = read(root,'benchmark.json')
    report = json.loads(Path(report_path).read_text(encoding='utf-8')) if report_path else read(root,'control-results.json')
    corpus = read(root,'corpus.json')
    assert bench['split'] == 'development-only' and bench['releases'] == VERSIONS
    frame = source['stable_v1_v2_publication_frame']
    boundary = source['selection_boundary']
    assert boundary == frame['2.0.0']
    key = lambda v: tuple(map(int,v.split('.')))
    assert max((v for v,t in frame.items() if v.startswith('1.') and t<boundary),key=key) == VERSIONS[0]
    assert min((v for v in frame if v.startswith('2.')),key=key) == VERSIONS[1]
    assert min((v for v in frame if v.startswith('2.0.') and v!='2.0.0'),key=key) == VERSIONS[2]
    assert len(source['releases']) == 3
    releases = {r['version']:r for r in source['releases']}
    assert set(releases) == set(VERSIONS)
    known_files = set()
    for version,release in releases.items():
        assert release['published_at'] == frame[version]
        assert release['tarball_url'] == f'https://registry.npmjs.org/date-fns/-/date-fns-{version}.tgz'
        assert release['license'] == 'MIT'
        for file in release['files']:
            assert digest(root/file['path']) == file['sha256'], 'Changed historical file'
            known_files.add(file['path'])
        assert f'snapshots/{version}/LICENSE.md' in known_files
        lock = read(root,f'packages/{version}/package-lock.json')
        assert lock['packages']['']['dependencies'] == {'date-fns':version}
        entry = lock['packages']['node_modules/date-fns']
        assert entry['version'] == version and entry['integrity'] == release['integrity']
        assert entry['resolved'] == release['tarball_url']
    docs = {d['id']:d for d in corpus}
    assert len(docs) == len(corpus) == 5
    for doc in corpus:
        assert doc['source'] in known_files
        assert doc['source'].startswith('snapshots/'+doc['version']+'/')
        lines = (root/doc['source']).read_bytes().decode().splitlines(keepends=True)
        assert 1 <= doc['first_line'] <= doc['last_line'] <= len(lines)
        assert doc['text'] == ''.join(lines[doc['first_line']-1:doc['last_line']])
        assert hashlib.sha256(doc['text'].encode()).hexdigest() == doc['sha256']
    assert report['kind'] == 'trusted-control-validation-not-model-results' and report['passed'] is True
    assert report['runner_sha256'] == digest(root/'run_controls.cjs')
    assert report['benchmark_sha256'] == digest(root/'benchmark.json')
    assert len(report['runs']) == 2
    assert {r['timezone'] for r in report['runs']} == {'UTC','America/New_York'}
    for run in report['runs']:
        assert run['resolved_timezone'] == run['timezone']
        assert len(run['releases']) == 3 and {r['version'] for r in run['releases']} == set(VERSIONS)
        for release in run['releases']:
            version = release['version']
            assert release['integrity'] == releases[version]['integrity']
            assert release['lock_sha256'] == digest(root/f'packages/{version}/package-lock.json')
        rows = {(r['id'],r['version']):r for r in run['rows']}
        assert len(run['rows']) == len(rows) == 18
        assert set(rows) == {(c,v) for c in IDS for v in VERSIONS}
        for (case,version),row in rows.items():
            status = expected_status(case,version)
            assert row['timezone'] == run['timezone']
            assert row['expected'] == row['status'] == status and row['matched'] is True
            observations = row['observations']
            if case == 'invalid-date':
                assert observations == [{'invalid':True}]
            elif status == 'API_UNAVAILABLE':
                assert observations == []
            else:
                assert len(observations) == len(FIXTURES)
                for observed,(text,amount,expected) in zip(observations,FIXTURES):
                    expected = expected + [0 if case in ('legacy-string','parse-iso') else 12]
                    assert observed['input'] == text and observed['amount'] == amount and observed['expected'] == expected
                    assert observed['input_unchanged'] is True
                    assert observed['passed'] == (observed['actual'] == expected)
                    if status == 'PASS': assert observed['actual'] == expected
                    elif status == 'INVALID_DATE': assert observed['actual'] is None
                    else: assert observed['actual'] is not None and observed['actual'] != expected
    assert len(bench['capabilities']) == 3 and {c['id'] for c in bench['capabilities']} == set(IDS[:3])
    for capability in bench['capabilities']:
        assert set(capability['labels']) == set(VERSIONS)
        assert capability['documents'] and all(d in docs for d in capability['documents'])
        for version,label in capability['labels'].items():
            assert label == ('supported' if expected_status(capability['id'],version) == 'PASS' else 'unsupported')
    assert len(bench['tasks']) == len({t['id'] for t in bench['tasks']}) == 3
    assert {t['release'] for t in bench['tasks']} == set(VERSIONS)
    assert all(t['family'] == bench['family'] for t in bench['tasks'])
    return {'library':'date-fns','releases':3,'historical_excerpts':5,'exact_release_labels':9,
            'controls_matched':36,'task_instances':3,'task_families':1,'model_trials':0}

if __name__ == '__main__': print(json.dumps(validate(),indent=2))
