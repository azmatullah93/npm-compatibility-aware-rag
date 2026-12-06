"""Verify archived generation evidence and recompute descriptive tables; no execution/API."""
import hashlib
import json
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
folder = root / 'milestone5/generation-evidence-dec06'
manifest = json.loads((folder / 'manifest.json').read_text())
archive = folder / 'generation-and-sensitivity.zip'
assert hashlib.sha256(archive.read_bytes()).hexdigest() == manifest['archive_sha256']
modes = ['none', 'unconstrained', 'exact', 'range', 'oracle']
analysis = {}
with zipfile.ZipFile(archive) as z:
    for name, expected in manifest['files_sha256'].items():
        assert hashlib.sha256(z.read(name)).hexdigest() == expected, name
    for label in ['primary', 'name_sensitivity']:
        rows = json.loads(z.read(label + '/execution-results.json'))
        assert len(rows) == 60
        assert all(r['status'] in ['PASS', 'FAIL'] for r in rows)
        keyed = {(r['method'], r['task_id']): r for r in rows}
        assert len(keyed) == 60
        summary, paired = {}, {}
        for mode in modes:
            selected = [r for r in rows if r['method'] == 'bm25_' + mode]
            assert len(selected) == 12
            summary[mode] = {'passes': sum(r['status'] == 'PASS' for r in selected),
                'n': len(selected), 'packages': {p: {
                    'passes': sum(r['status'] == 'PASS' for r in selected if r['package'] == p),
                    'n': sum(r['package'] == p for r in selected)}
                    for p in ['express', 'mongoose']}}
        for mode in ['none', 'unconstrained', 'exact', 'oracle']:
            wins = losses = 0
            for r in rows:
                if r['method'] != 'bm25_range':
                    continue
                a = r['status'] == 'PASS'
                b = keyed['bm25_' + mode, r['task_id']]['status'] == 'PASS'
                wins += a and not b
                losses += b and not a
            paired[mode] = {'range_wins': wins, 'range_losses': losses,
                            'ties': 12-wins-losses}
        analysis[label] = {'conditions': summary, 'paired_range_vs': paired}
print(json.dumps(analysis, indent=2))
