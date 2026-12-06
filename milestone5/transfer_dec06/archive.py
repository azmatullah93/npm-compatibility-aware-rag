"""Verify and archive a completed transfer run, without rerunning experiments."""
import hashlib,json,math,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def sha(b): return hashlib.sha256(b).hexdigest()
def main():
    src=ROOT/'milestone5/transfer-results-dec06'
    dst=ROOT/'milestone5/transfer-evidence-dec06'
    assert not dst.exists(),'STOP: evidence destination exists.'
    hashes=json.loads((src/'SHA256SUMS.json').read_text())
    assert set(hashes)=={p.name for p in src.iterdir() if p.is_file()}-{'SHA256SUMS.json'}
    for name,h in hashes.items(): assert sha((src/name).read_bytes())==h,name
    p=json.loads((src/'protocol.json').read_text())
    assert sha((src/'protocol.json').read_bytes())==(src/'protocol.sha256').read_text().strip()
    for name,h in p['source_sha256'].items(): assert sha((ROOT/name).read_bytes())==h,name
    data=json.loads((src/'results.json').read_text());rows=data['rows']
    assert data['protocol_sha256']==sha((src/'protocol.json').read_bytes())
    assert len(rows)==108 and len({(r['model'],r['mode'],r['id']) for r in rows})==108
    docs={d['id']:d for d in p['documents']}; tasks={t['id']:t for t in p['tasks']}
    assert len(tasks)==18 and len(docs)==9
    for r in rows:
        task=tasks[r['id']]
        for k,v in task.items(): assert r[k]==v
        gold={d['id'] for d in docs.values() if d['family']==task['family'] and task['target_version'] in d['valid_versions']}
        assert set(r['relevant_ids'])==gold
        hits=r['ranked_ids']; assert len(hits)<=3 and len(hits)==len(set(hits)) and set(hits)<=docs.keys()
        positions=[i+1 for i,d in enumerate(hits) if d in gold]
        expected=dict(top1=int(bool(hits) and hits[0] in gold),hit3=int(bool(positions)),mrr3=1/min(positions) if positions else 0,abstained=int(not hits))
        for k,v in expected.items(): assert math.isclose(r[k],v,abs_tol=1e-12)
    for s in data['summary']:
        rr=[r for r in rows if r['model']==s['model'] and r['mode']==s['mode']]
        assert len(rr)==18==s['n']
        for k in ['top1','hit3','mrr3','abstained']: assert math.isclose(s[k],sum(r[k] for r in rr)/18,abs_tol=1e-12)
        for family,f in s['by_family'].items():
            subset=[r for r in rr if r['family']==family]
            assert len(subset)==f['n']==6 and sum(r['top1'] for r in subset)==f['top1_passes']
    controls=json.loads((src/'controls.json').read_text())
    assert len(controls)==72 and all(r['actual']==r['expected'] for r in controls)
    payload={f'run/{f.name}':f.read_bytes() for f in src.iterdir() if f.is_file()}
    for name in ['run.py','controls.cjs','README.md','archive.py']:
        payload[f'scripts/{name}']=(Path(__file__).parent/name).read_bytes()
    dst.mkdir()
    archive=dst/'transfer-run.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(payload.items()):z.writestr(name,b)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for name,b in payload.items(): assert z.read(name)==b
    manifest=dict(archive_sha256=sha(archive.read_bytes()),files_sha256={n:sha(b) for n,b in payload.items()},
        protocol_sha256=data['protocol_sha256'],controls_matched=72,task_rows=18,api_families=3,summary=data['summary'],
        scope=p['scope'],model_api_calls=0)
    (dst/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8',newline='\n')
    (dst/'.gitattributes').write_bytes(b'* -text\n')
    print('Verified and archived',len(payload),'files:',archive)
    print('No experiments rerun. Original evidence unchanged.')
if __name__=='__main__':main()
