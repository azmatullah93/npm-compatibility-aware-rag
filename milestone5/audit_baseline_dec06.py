"""Offline forensic audit of saved official retrieval outputs; never rewrites them."""
import argparse,ast,collections,contextlib,hashlib,io,json,platform,sys,zipfile
from pathlib import Path

def sha(b): return hashlib.sha256(b).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--reproduction',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    root=args.reproduction.resolve();out=args.output.resolve()
    assert not out.exists(),'STOP: use an unused output directory.'
    files={};reports={};read_files={}
    def read(p):
        b=p.read_bytes();files[str(p.relative_to(root))]=sha(b);read_files[p]=sha(b);return b
    archive=root/'docprompting_data.zip'
    # Hash by streaming rather than retaining a second copy of the data archive.
    with archive.open('rb') as f: archived_hash=hashlib.file_digest(f,'sha256').hexdigest()
    assert archived_hash=='9d2b7fa5ac68b4ff1e2b3b95b4007c18cc3db06e43c41dfd072e254047d1dd1a'
    evaluator=root/'upstream-shallow/retriever/eval.py'
    tree=ast.parse(read(evaluator).decode())
    calc=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='calc_hit')
    ns={};exec(compile(ast.Module(body=[calc],type_ignores=[]),str(evaluator),'exec'),ns)
    key='bash_man_whole.nl.manual.retrieved';scorekey='bash_man_whole.nl.manual.score'
    with zipfile.ZipFile(archive) as z:
        inventory=[n for n in z.namelist() if not n.startswith('__MACOSX/') and not n.endswith('/')]
        for split in ['dev','test']:
            base=root/'run-cpu/data/tldr'
            seedname=f'cmd_{split}.seed.json';oraclename=f'cmd_{split}.oracle_man.full.json'
            seedbytes=read(base/seedname);oraclebytes=read(base/oraclename)
            assert seedbytes==z.read('docprompting_data/tldr/'+seedname)
            assert oraclebytes==z.read('docprompting_data/tldr/'+oraclename)
            seed=json.loads(seedbytes);oracle=json.loads(oraclebytes)
            ranked=json.loads(read(base/f'cmd_{split}.full.bash_man_whole.nl.manual.json'))
            assert len(seed)==len(oracle)==len(ranked)
            fields=['question_id','nl','cmd','cmd_name']
            for a,b,c in zip(seed,oracle,ranked):
                assert all(a[k]==b[k]==c[k] for k in fields)
            gold=[r['cmd_name'] for r in ranked];pred=[r[key] for r in ranked]
            capture=io.StringIO()
            with contextlib.redirect_stdout(capture):
                upstream=ns['calc_hit'](gold,pred,top_k=list(range(1,36)))
            cutoffs=[]
            for k in range(1,36):
                substring=sum(any(g in d for d in rr[:k]) for g,rr in zip(gold,pred))
                exact=sum(g in rr[:k] for g,rr in zip(gold,pred))
                assert abs(upstream[k]-substring/len(ranked))<1e-12
                cutoffs.append(dict(k=k,substring_hits=substring,exact_hits=exact,n=len(ranked),
                                    substring_percent=100*substring/len(ranked),exact_percent=100*exact/len(ranked)))
            duplicates={}
            for field in ['question_id','nl']:
                groups=collections.defaultdict(list)
                for i,r in enumerate(ranked):groups[str(r[field])].append(i)
                repeated={v:indices for v,indices in groups.items() if len(indices)>1}
                # Diagnostic only; retain all rows for the primary metric.
                unique=[ranked[ix[0]] for ix in groups.values()]
                duplicates[field]=dict(extra_rows=len(ranked)-len(unique),groups=repeated,
                    diagnostic_keep_first={str(k):100*sum(any(r['cmd_name'] in d for d in r[key][:k]) for r in unique)/len(unique) for k in [1,5,10,20]})
            boundaries=[];nonmonotonic=[];duplicate_rankings=[]
            for i,r in enumerate(ranked):
                scores=r[scorekey];ids=r[key]
                assert len(scores)==len(ids)
                if any(a<b for a,b in zip(scores,scores[1:])):nonmonotonic.append(i)
                if len(set(ids))!=len(ids):duplicate_rankings.append(i)
                if len(scores)>20 and scores[19]==scores[20]:
                    value=scores[19];indices=[j for j,s in enumerate(scores) if s==value]
                    boundaries.append(dict(row=i,question_id=r['question_id'],cmd_name=r['cmd_name'],
                        tie_first_rank=min(indices)+1,tie_last_retained_rank=max(indices)+1,
                        tie_reaches_truncation=max(indices)==len(scores)-1,
                        substring_gold_in_tie=any(r['cmd_name'] in ids[j] for j in indices),
                        substring_gold_before_tie=any(r['cmd_name'] in ids[j] for j in range(min(indices)))))
            reports[split]=dict(n=len(ranked),released_seed_and_oracle_byte_match=True,row_alignment=True,
                upstream_evaluator_agreement=True,cutoffs=cutoffs,duplicates=duplicates,
                empty_rankings=sum(not rr for rr in pred),ranking_length_counts=dict(collections.Counter(map(len,pred))),
                nonmonotonic_score_rows=nonmonotonic,duplicate_document_rows=duplicate_rankings,
                score_ties_at20=boundaries,raw_upstream_evaluator_stdout=capture.getvalue())
            print(split,'N =',len(ranked),'release bytes and row alignment verified; upstream evaluator agrees.')
            for k in [1,5,10,15,20,30]:
                c=cutoffs[k-1];print(f"  @{k}: substring {c['substring_hits']}/{len(ranked)} = {c['substring_percent']:.4f}%; exact {c['exact_percent']:.4f}%")
            print('  Duplicate extras (ID/NL):',duplicates['question_id']['extra_rows'],duplicates['nl']['extra_rows'])
            print('  Score ties crossing @20:',len(boundaries),'nonmonotonic:',len(nonmonotonic))
    # Check known working files at end, without altering originals.
    for p,h in read_files.items():assert sha(p.read_bytes())==h,p
    report=dict(scope='Forensic diagnostics of existing results; not a new retrieval or generation run.',
        published_dev_table4={'1':32.81,'5':51.73,'10':59.86,'20':62.01},
        interpretation='No diagnostic subset replaces primary results. Differences do not by themselves identify a causal explanation.',
        original_data_archive_sha256=archived_hash,input_sha256=files,dataset_archive_inventory=inventory,
        splits=reports,python=sys.version,platform=platform.platform(),model_api_calls=0)
    out.mkdir(parents=True)
    with (out/'audit.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(report,f,indent=2);f.write('\n')
    (out/'evaluator-calc-hit.py').write_text(ast.unparse(calc)+'\n',encoding='utf-8',newline='\n')
    (out/'.gitattributes').write_bytes(b'* -text\n')
    print('Saved:',out/'audit.json','; original files unchanged.')
if __name__=='__main__':main()
