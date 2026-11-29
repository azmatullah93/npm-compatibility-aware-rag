"""Deterministic verbatim extraction; source evidence remains separate from labels."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SLICES = [('legacy-alias', 'application-4.21.2.js', 527, 529),
          ('verbs-v4', 'application-4.21.2.js', 485, 503),
          ('verbs-v5', 'application-5.1.0.js', 467, 482),
          ('migration-del', 'migration.mdx', 37, 56)]

def build():
    sources = {x['id']: x for x in json.loads((ROOT / 'provenance.json').read_text())}
    rows = []
    for doc_id, source_id, first, last in SLICES:
        source = sources[source_id]
        lines = (ROOT / source['file']).read_bytes().decode('utf-8').splitlines(keepends=True)
        text = ''.join(lines[first-1:last])
        rows.append(dict(id=doc_id, source_id=source_id, first_line=first, last_line=last,
                         document_release=source['release'], text=text,
                         text_sha256=hashlib.sha256(text.encode()).hexdigest()))
    return rows

if __name__ == '__main__':
    with (ROOT / 'corpus.json').open('x', encoding='utf-8', newline='\n') as f:
        json.dump(build(), f, indent=2)
        f.write('\n')
