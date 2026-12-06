"""Prospective fixed-retriever API-family transfer check. No model API calls.
Prepare downloads three public npm archives, authenticates them, freezes inputs.
Run is offline and refuses existing results. Never writes to package installs.
"""
import argparse, base64, hashlib, io, json, os, platform, re, subprocess, sys, tarfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
VERSIONS=['1.30.1','2.0.0','2.0.1']
QUERIES={
 'within':['Check whether a date lies between two dates, including both endpoints.',
           'Return false for a date outside the start and end bounds; otherwise return true.'],
 'days':['List every calendar day from a starting date through an ending date, inclusive.',
         'Produce midnight dates for each day in a span, including a leap day when present.'],
 'weekend':['Determine whether a date falls on Saturday or Sunday.',
            'Return true on weekend days and false on weekdays.']}
SOURCE_NAMES=['src/retrieval.py','src/dense_retrieval.py','milestone3/api_compatibility.py',
 'milestone3/documents.json','milestone3/tasks.json','milestone5/date_fns/provenance.json',
 'milestone5/transfer_dec06/run.py','milestone5/transfer_dec06/controls.cjs']
def sha(b): return hashlib.sha256(b).hexdigest()
def read(p):
    p=Path(p).resolve()
    return Path('\\\\?\\'+str(p) if os.name=='nt' else str(p)).read_bytes()
def write_json(p,obj):
    with p.open('x',encoding='utf-8',newline='\n') as f: json.dump(obj,f,indent=2); f.write('\n')
def prepare(out,packages):
    assert not out.exists(),'Choose a NEW output directory; do not overwrite an attempt.'
    for v in VERSIONS: assert (packages/v/'node_modules/date-fns/package.json').is_file(),v
    out.mkdir(parents=True)
    provenance=json.loads(read(ROOT/'milestone5/date_fns/provenance.json'))
    documents=[]; installed={}; releases=[]
    for v in VERSIONS:
        release=next(r for r in provenance['releases'] if r['version']==v)
        assert release['tarball_url']==f'https://registry.npmjs.org/date-fns/-/date-fns-{v}.tgz'
        with urllib.request.urlopen(release['tarball_url'],timeout=60) as r: archive=r.read()
        assert sha(archive)==release['tarball_sha256']
        assert 'sha512-'+base64.b64encode(hashlib.sha512(archive).digest()).decode()==release['integrity']
        lock=read(packages/v/'package-lock.json')
        entry=json.loads(lock)['packages']['node_modules/date-fns']
        assert entry['version']==v and entry['integrity']==release['integrity']
        (out/f'package-lock-{v}.json').write_bytes(lock)
        installed[v]={}
        with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as tar:
            # Authenticate runtime JS against the published archive, not just docs.
            for member in tar.getmembers():
                if member.isfile() and member.name.endswith('.js'):
                    rel=member.name.removeprefix('package/')
                    assert '..' not in Path(rel).parts and not Path(rel).is_absolute()
                    expected=sha(tar.extractfile(member).read())
                    assert sha(read(packages/v/'node_modules/date-fns'/rel))==expected,rel
                    installed[v][rel]=expected
            old=v=='1.30.1'
            for family,api,member in [
                ('within','isWithinRange' if old else 'isWithinInterval','is_within_range' if old else 'isWithinInterval'),
                ('days','eachDay' if old else 'eachDayOfInterval','each_day' if old else 'eachDayOfInterval'),
                ('weekend','isWeekend','is_weekend' if old else 'isWeekend')]:
                raw=tar.extractfile('package/'+member+'/index.js').read()
                comment=re.search(r'/\*\*[\s\S]*?\*/',raw.decode()).group()
                text='\n'.join(re.sub(r'^\s*\* ?', '',line) for line in comment.splitlines()[1:-1])
                file=out/f'{v}-{member}.js'; file.write_bytes(raw)
                valid=VERSIONS if family=='weekend' else [v] if old else VERSIONS[1:]
                documents.append(dict(id=f'datefns-{family}-{v}',package='date-fns',version=v,
                    family=family,api=api,text=text,valid_versions=valid,
                    valid_range=f'>={valid[0]} <={valid[-1]}',source_file=file.name,
                    source_sha256=sha(raw),source_member='package/'+member+'/index.js'))
            (out/f'LICENSE-{v}.md').write_bytes(tar.extractfile('package/LICENSE.md').read())
        releases.append({k:release[k] for k in ['version','tarball_url','integrity','tarball_sha256']})
    olddocs=json.loads(read(ROOT/'milestone3/documents.json'))
    oldtasks=json.loads(read(ROOT/'milestone3/tasks.json'))
    assert all(d['package']!='date-fns' for d in olddocs)
    assert all(t['package']!='date-fns' for t in oldtasks)
    tasks=[dict(id=f'{f}-{v}-q{i+1}',family=f,target_version=v,query=q)
           for f,queries in QUERIES.items() for v in VERSIONS for i,q in enumerate(queries)]
    protocol=dict(created_utc=datetime.now(timezone.utc).isoformat(),versions=VERSIONS,
      scope='Prospective new API-family transfer on a library previously used for different development controls; not independent library generalization.',
      selection='Convenience sample of two renamed interval APIs and one stable weekday API; fixed before retrieval outcomes.',
      models=['bm25','lsa'],modes=['unconstrained','exact','range'],k=3,
      fitting='Frozen implementation/settings. Refit unsupervised index on original 39 plus 9 new docs; no query or label fitting.',
      metric='Relevant iff matching API family and supported invocation in the target release; multiple acceptable docs, unlike original single-ID metric.',
      decision='Report all outcomes; no tuning, exclusion or replacement after observing results.',
      limitations='Three families; two queries and three releases per family are correlated. Authored queries; no independent adjudication; no generated code.',
      range_scope='Bounds are evaluated only at the three executable tested releases; no other release compatibility claim.',
      documents=documents,tasks=tasks,releases=releases,installed_js_sha256=installed,
      source_sha256={n:sha(read(ROOT/n)) for n in SOURCE_NAMES})
    write_json(out/'protocol.json',protocol)
    (out/'protocol.sha256').write_text(sha(read(out/'protocol.json'))+'\n',encoding='ascii')
    (out/'.gitattributes').write_text('* -text\n',encoding='ascii')
    print('FROZEN: 9 documents; 18 queries; 3 API families. No retrieval outcomes observed.')
    print('Protocol SHA256:',sha(read(out/'protocol.json')))

def run(out,packages):
    raw=read(out/'protocol.json'); assert sha(raw)==(out/'protocol.sha256').read_text().strip()
    p=json.loads(raw)
    assert not (out/'results.json').exists() and not (out/'controls.json').exists(),'Existing run; preserve it.'
    for name,h in p['source_sha256'].items(): assert sha(read(ROOT/name))==h,name
    for v,files in p['installed_js_sha256'].items():
        for name,h in files.items(): assert sha(read(packages/v/'node_modules/date-fns'/name))==h,name
    controls=[]
    for zone in ['UTC','America/New_York']:
        cp=subprocess.run(['node',str(HERE/'controls.cjs'),str(packages),str(out/'protocol.json')],
            env={**os.environ,'TZ':zone},text=True,capture_output=True)
        (out/f'controls-{zone.replace("/","_")}.log').write_text(cp.stderr,encoding='utf-8')
        if cp.returncode: raise RuntimeError('Control gate failed; see saved log. No retrieval scored.')
        controls.extend(json.loads(cp.stdout))
    assert len(controls)==72 and all(r['actual']==r['expected'] for r in controls)
    write_json(out/'controls.json',controls)
    print('Control gate: 72/72 matched across two time zones (repeated checks).')
    sys.path[:0]=[str(ROOT/'src'),str(ROOT/'milestone3')]
    from retrieval import BM25
    from dense_retrieval import LSARetriever
    from api_compatibility import is_compatible
    docs=json.loads(read(ROOT/'milestone3/documents.json'))+p['documents']
    pool=list(range(len(docs)-9,len(docs)))
    models={'bm25':BM25(docs),'lsa':LSARetriever(docs,dimensions=16)}
    rows=[]
    for model,obj in models.items():
        for task in p['tasks']:
            ranked=obj.rank(task['query'],pool)
            gold={d['id'] for d in p['documents'] if d['family']==task['family'] and task['target_version'] in d['valid_versions']}
            assert gold
            for mode in p['modes']:
                hits=[d['id'] for d,s in ranked if is_compatible(d,task['target_version'],mode)][:3]
                ranks=[i+1 for i,d in enumerate(hits) if d in gold]
                rows.append(dict(model=model,mode=mode,**task,ranked_ids=hits,relevant_ids=sorted(gold),
                    top1=int(bool(hits) and hits[0] in gold),hit3=int(bool(ranks)),
                    mrr3=1/min(ranks) if ranks else 0,abstained=int(not hits)))
    assert len(rows)==108
    summaries=[]
    for model in models:
        for mode in p['modes']:
            selected=[r for r in rows if r['model']==model and r['mode']==mode]
            summary=dict(model=model,mode=mode,n=len(selected),
                **{k:sum(r[k] for r in selected)/len(selected) for k in ['top1','hit3','mrr3','abstained']},
                by_family={f:dict(n=6,top1_passes=sum(r['top1'] for r in selected if r['family']==f)) for f in QUERIES})
            summaries.append(summary)
            print(model,mode,'Top1',sum(r['top1'] for r in selected),'/18')
    write_json(out/'results.json',dict(protocol_sha256=sha(raw),rows=rows,summary=summaries,
        python=sys.version,platform=platform.platform(),model_api_calls=0))
    for name,h in p['source_sha256'].items(): assert sha(read(ROOT/name))==h,name
    write_json(out/'SHA256SUMS.json',{f.name:sha(read(f)) for f in out.iterdir() if f.is_file()})
    print('Complete. Source inputs unchanged. Results:',out)

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('action',choices=['prepare','run'])
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--packages',type=Path,required=True)
    args=parser.parse_args()
    (prepare if args.action=='prepare' else run)(args.output.resolve(),args.packages.resolve())
