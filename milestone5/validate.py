"""Offline integrity and benchmark gates, independent of retrieval ranking."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def compatibility(case, version):
    return case['labels'].get(version, 'unknown')

def validate(root=ROOT, report_path=None):
    if not __debug__:
        raise RuntimeError('Do not disable validation with python -O')
    benchmark = json.loads((root / 'benchmark.json').read_text())
    provenance = json.loads((root / 'provenance.json').read_text())
    evidence = json.loads((Path(report_path) if report_path else root / 'control-results.json').read_text())
    assert benchmark['split'] == 'development-only'
    assert benchmark['release_set'] == ['4.21.2', '5.1.0']
    sources = {s['id']: s for s in provenance}
    assert len(sources) == len(provenance) == 3
    for source in provenance:
        assert re.fullmatch('[0-9a-f]{40}', source['commit'])
        assert source['url'] == f"https://raw.githubusercontent.com/{source['repository']}/{source['commit']}/{source['upstream_path']}"
        assert digest(root / source['file']) == source['sha256'], 'Source bytes changed'
    corpus = json.loads((root / 'corpus.json').read_text())
    assert len(corpus) == len({d['id'] for d in corpus}) == 4
    for doc in corpus:
        source = sources[doc['source_id']]
        lines = (root / source['file']).read_bytes().decode().splitlines(keepends=True)
        assert 1 <= doc['first_line'] <= doc['last_line'] <= len(lines)
        assert doc['text'] == ''.join(lines[doc['first_line']-1:doc['last_line']])
        assert hashlib.sha256(doc['text'].encode()).hexdigest() == doc['text_sha256']
        assert doc['document_release'] == source['release']
    assert evidence['kind'] == 'trusted-control-validation-not-model-results'
    assert evidence['runner_sha256'] == digest(root / 'run_controls.cjs'), 'Runner changed after validation'
    assert len(evidence['rows']) == 8
    rows = {(r['id'], r['version']): r for r in evidence['rows']}
    expected_keys = {(c, v) for c in ['legacy','stable','wrong-status','wrong-verb'] for v in benchmark['release_set']}
    assert set(rows) == expected_keys, 'Missing or duplicate controls'
    for key, row in rows.items():
        expected = ('API_UNAVAILABLE' if key == ('legacy', '5.1.0') else
                    'ASSERTION_FAILURE' if key[0].startswith('wrong-') else 'PASS')
        assert row['status'] == row['expected'] == expected and row['matched'] is True
        if expected != 'API_UNAVAILABLE':
            observations = row['observations']
            assert [(o['verb'],o['url'],o['expected']) for o in observations] == [
                ('DELETE','/items/7',204), ('DELETE','/items/abc',204), ('GET','/items/7',404), ('DELETE','/other',404)]
            assert all(o['expected'] == o['observed'] for o in observations) == (expected == 'PASS')
            if expected == 'PASS':
                assert all(o['body_bytes'] == 0 for o in observations if o['expected'] == 204)
    assert len(benchmark['cases']) == len({c['id'] for c in benchmark['cases']}) == 2
    for case in benchmark['cases']:
        assert case['anchor'] in (root / sources[case['source_id']]['file']).read_text(encoding='utf-8')
        assert set(case['labels']) == set(benchmark['release_set'])
        for version, label in case['labels'].items():
            assert label in ('supported', 'unsupported')
            assert (label == 'supported') == (rows[case['id'], version]['status'] == 'PASS'), 'Label contradicts execution'
    releases = {r['version']: r for r in evidence['releases']}
    assert set(releases) == set(benchmark['release_set']) and len(evidence['releases']) == 2
    for version, release in releases.items():
        assert re.fullmatch('[0-9a-f]{64}', release['lock_sha256'])
        assert digest(root / 'locks' / ('express-' + version + '.json')) == release['lock_sha256']
        assert release['application_sha256'] == sources['application-' + version + '.js']['sha256'], 'Installed code differs from upstream'
    tasks = benchmark['tasks']
    assert len(tasks) == len({t['id'] for t in tasks}) == 2
    assert {t['release'] for t in tasks} == set(benchmark['release_set'])
    assert all(t['family'] == 'delete-route' for t in tasks)
    assert tasks[0]['prompt'] == tasks[1]['prompt'], 'Paired prompts differ'
    return {'source_files': 3, 'exact_release_labels': 4, 'task_instances': 2, 'independent_task_families': 1,
            'controls_matched': 8, 'model_trials': 0, 'held_out_evaluation_ready': False}

if __name__ == '__main__':
    print(json.dumps(validate(), indent=2))
