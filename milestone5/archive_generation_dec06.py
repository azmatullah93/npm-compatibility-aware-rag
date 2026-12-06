"""Archive completed primary and post-hoc evaluations without rerunning them."""
import hashlib
import json
import re
import subprocess
import zipfile
from pathlib import Path

repo = Path(__file__).resolve().parents[1]
run = repo / 'milestone5/gemini-dec06'
sens = Path.home() / 'm5s-longpaths-dec06'
protocol = json.loads((sens / 'protocol.json').read_text())
for path, expected in protocol['primary_sha256'].items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected, path
controls = json.loads((sens / 'control-results.json').read_text())
assert [r['status'] for r in controls] == protocol['control_expected_statuses']
assert len(controls) == 42
summary = {}
for label, folder, counts in [('primary', run, [7, 10, 11, 10, 10]),
                              ('name_sensitivity', sens, [8, 11, 12, 12, 11])]:
    rows = json.loads((folder / 'execution-results.json').read_text())
    assert len(rows) == 60 and all(r['status'] in ['PASS', 'FAIL'] for r in rows)
    assert len({(r['method'], r['task_id']) for r in rows}) == 60
    summary[label] = {}
    for mode, expected in zip(['none','unconstrained','exact','range','oracle'], counts):
        selected = [r for r in rows if r['method'] == 'bm25_' + mode]
        passes = sum(r['status'] == 'PASS' for r in selected)
        assert len(selected) == 12 and passes == expected
        summary[label][mode] = {'passes': passes, 'trials': 12}
files = {}
for label, folder in [('primary', run), ('name_sensitivity', sens)]:
    for p in sorted(folder.iterdir()):
        if p.is_file() and p.suffix in ['.json', '.jsonl']:
            files[label + '/' + p.name] = p
    executor = folder / 'executor'
    for sub in ['milestone3', 'milestone4']:
        for p in sorted((executor / sub).glob('*')):
            if p.is_file() and p.suffix in ['.json', '.cjs']:
                files[label + '/executor/' + sub + '/' + p.name] = p
    packages = executor / 'milestone3/npm_workspaces'
    for p in sorted(packages.glob('*/package*.json')):
        files[label + '/locks/' + p.parent.name + '/' + p.name] = p
    for p in sorted(packages.glob('*/node_modules/*/package.json')):
        if p.parent.name in ['express', 'mongoose']:
            files[label + '/installed/' + p.parent.parent.parent.name + '/' + p.parent.name + '.json'] = p
    for p in sorted(packages.glob('reference12/golden.jsonl')):
        files[label + '/reference12/golden.jsonl'] = p
for p in sorted((repo / 'milestone5').glob('run_name_sensitivity*.py')):
    files['scripts/' + p.name] = p
files['scripts/' + Path(__file__).name] = Path(__file__)
dest = repo / 'milestone5/generation-evidence-dec06'
dest.mkdir(exist_ok=False)
payloads = {name: p.read_bytes() for name, p in files.items()}
assert not any(re.search(rb'AIza[0-9A-Za-z_-]{35}', b) for b in payloads.values()), 'Possible API key; stop for review'
image = subprocess.check_output(['docker', 'image', 'inspect', 'node:22.16.0-bookworm-slim',
    '--format', '{{json .RepoDigests}}'], text=True).strip()
manifest = {'scope': 'Primary frozen evaluation and separate post-hoc naming sensitivity',
            'summary': summary, 'controls_expected_outcomes_matched': 42,
            'node_image_digests_at_archive_time': json.loads(image),
            'image_note': 'Observed at archival time, not independently captured at execution time',
            'files_sha256': {n: hashlib.sha256(b).hexdigest() for n,b in payloads.items()}}
archive = dest / 'generation-and-sensitivity.zip'
with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED) as z:
    for name, data in payloads.items():
        z.writestr(name, data)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for name, data in payloads.items():
        assert z.read(name) == data
manifest['archive_sha256'] = hashlib.sha256(archive.read_bytes()).hexdigest()
(dest / 'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8', newline='\n')
(dest / '.gitattributes').write_bytes(b'* -text\n')
print(json.dumps(summary, indent=2))
print('Verified archive:', archive)
print('Original evidence unchanged; no model calls or experiments rerun.')
