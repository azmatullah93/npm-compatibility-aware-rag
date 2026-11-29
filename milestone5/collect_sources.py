"""Explicit network-only acquisition; never calls a model API. Refuses replacement."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
DOC_COMMIT = 'fd01e6bd588b9c3428f5ef593688275cc8dd21a8'

def fetch(url):
    with urlopen(Request(url, headers={'User-Agent': 'npm-compatibility-research'}), timeout=60) as response:
        return response.read()

def collect():
    destination = ROOT / 'sources'
    if (ROOT / 'provenance.json').exists():
        raise FileExistsError('Existing provenance must not be replaced')
    destination.mkdir(exist_ok=True)
    records = []
    sources = [('expressjs/expressjs.com', DOC_COMMIT,
                'src/content/pages/en/guide/migrating-5.mdx', 'migration.mdx', None)]
    for version in ('4.21.2', '5.1.0'):
        import subprocess
        tag = version if version == '4.21.2' else 'v' + version
        resolved = subprocess.check_output(['git', 'ls-remote', 'https://github.com/expressjs/express.git',
                                            'refs/tags/' + tag, 'refs/tags/' + tag + '^{}'], text=True)
        commit = resolved.strip().splitlines()[-1].split()[0]
        sources.append(('expressjs/express', commit, 'lib/application.js', 'application-' + version + '.js', version))
    for repo, commit, path, filename, version in sources:
        url = f'https://raw.githubusercontent.com/{repo}/{commit}/{path}'
        data = fetch(url)
        target = destination / filename
        if target.exists() and target.read_bytes() != data:
            raise FileExistsError(target)
        if not target.exists():
            target.write_bytes(data)
        records.append(dict(id=filename, repository=repo, commit=commit, upstream_path=path,
                            url=url, file='sources/' + filename, sha256=hashlib.sha256(data).hexdigest(),
                            retrieved_at=datetime.now(timezone.utc).isoformat(), release=version,
                            kind='release-source-with-api-comments' if version else 'migration-documentation',
                            temporal_scope='release-tag-resolved' if version else 'current-snapshot-not-release-era'))
    (ROOT / 'provenance.json').write_text(json.dumps(records, indent=2) + '\n', encoding='utf-8')

if __name__ == '__main__':
    collect()
