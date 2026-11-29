"""Acquire release-pinned historical documentation from npm's integrity-checked tarballs.

No model endpoint. Only documentation/license files are extracted, never executed.
"""
import base64
import hashlib
import io
import json
import re
import tarfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
VERSIONS = ('1.30.1', '2.0.0', '2.0.1')

def fetch(url):
    with urlopen(Request(url, headers={'User-Agent': 'npm-compatibility-research'}), timeout=60) as r:
        return r.read()

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != data: raise FileExistsError(path)
    else:
        with path.open('xb') as f: f.write(data)

def main():
    if (ROOT / 'provenance.json').exists(): raise FileExistsError('Frozen provenance exists')
    metadata = json.loads(fetch('https://registry.npmjs.org/date-fns'))
    boundary = metadata['time']['2.0.0']
    candidates = {v: t for v, t in metadata['time'].items() if re.fullmatch(r'[12]\.\d+\.\d+', v)}
    prior = [v for v,t in candidates.items() if v.startswith('1.') and t < boundary]
    assert max(prior, key=lambda v: tuple(map(int,v.split('.')))) == '1.30.1'
    assert min((v for v in candidates if v.startswith('2.')), key=lambda v: tuple(map(int,v.split('.')))) == '2.0.0'
    records = []
    for version in VERSIONS:
        release = metadata['versions'][version]
        dist = release['dist']
        data = fetch(dist['tarball'])
        integrity = dist.get('integrity')
        if integrity:
            algo, encoded = integrity.split('-',1)
            assert base64.b64encode(hashlib.new(algo, data).digest()).decode() == encoded
        assert hashlib.sha1(data).hexdigest() == dist['shasum']
        files = []
        with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
            names = archive.getnames()
            wanted = ['package/README.md', 'package/LICENSE.md', 'package/CHANGELOG.md']
            wanted += (['package/add_days/index.js'] if version.startswith('1.') else
                       ['package/docs/upgradeGuide.md', 'package/addDays/index.js', 'package/parseISO/index.js'])
            for name in wanted:
                if name not in names: raise ValueError('Missing historical source: ' + name)
                content = archive.extractfile(name).read()
                relative = Path('snapshots') / version / name.removeprefix('package/')
                save(ROOT / relative, content)
                files.append({'path': relative.as_posix(), 'member': name, 'sha256': hashlib.sha256(content).hexdigest()})
        records.append({'version': version, 'published_at': metadata['time'][version], 'git_head': release.get('gitHead'),
                        'tarball_url': dist['tarball'], 'integrity': integrity, 'shasum': dist['shasum'],
                        'tarball_sha256': hashlib.sha256(data).hexdigest(), 'files': files, 'license': release.get('license')})
    result = {'package':'date-fns', 'retrieved_at':datetime.now(timezone.utc).isoformat(),
              'registry_url':'https://registry.npmjs.org/date-fns', 'selection_boundary':boundary,
              'stable_v1_v2_publication_frame':candidates, 'releases':records,
              'scope':'Historical files shipped in exact npm releases, not current website documentation'}
    save(ROOT / 'provenance.json', (json.dumps(result,indent=2)+'\n').encode())

if __name__ == '__main__': main()
