"""Verbatim historical doc excerpts; no model-produced text."""
import hashlib
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent

def build():
    rows = []
    for version in ['1.30.1','2.0.0','2.0.1']:
        prefix = 'v1' if version == '1.30.1' else 'v2' if version == '2.0.0' else 'v2-patch'
        code = f'snapshots/{version}/' + ('add_days/index.js' if version == '1.30.1' else 'addDays/index.js')
        specs = [(prefix+'-add-days', code, '/**', ' */')]
        if version != '1.30.1':
            specs.append((prefix+'-string-migration',f'snapshots/{version}/docs/upgradeGuide.md', '### String arguments', '### Arguments conversion'))
        for doc_id, source, start, end in specs:
            lines = (ROOT/source).read_bytes().decode().splitlines(keepends=True)
            first = next(i for i,l in enumerate(lines) if l.rstrip() == start)
            last = next(i for i,l in enumerate(lines) if i>first and l.rstrip() == end)
            if end == ' */': last += 1
            text = ''.join(lines[first:last])
            rows.append({'id':doc_id,'version':version,'source':source,'first_line':first+1,'last_line':last,
                         'text':text,'sha256':hashlib.sha256(text.encode()).hexdigest()})
    return rows
if __name__ == '__main__':
    with (ROOT/'corpus.json').open('x',encoding='utf-8',newline='\n') as f:
        f.write(json.dumps(build(),indent=2)+'\n')
