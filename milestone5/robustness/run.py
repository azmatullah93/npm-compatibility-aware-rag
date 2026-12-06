"""Offline decision-level metadata stress test; does not modify pilot files."""
import argparse
import ast
import csv
import hashlib
import importlib.metadata
import json
import math
import platform
import random
import statistics
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MODES = ('unconstrained', 'exact', 'range')
RATES = (0, 0.10, 0.25, 0.50)
SEEDS = tuple(range(20))
METRICS = ('top1', 'recall3', 'mrr3', 'abstained', 'author_label_violation', 'gold_eligible')

def digest(data):
    return hashlib.sha256(data).hexdigest()

def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()

def fingerprint(path):
    if path.suffix == '.json':
        return digest(canonical(json.loads(path.read_text(encoding='utf-8'))))
    if path.suffix == '.py':
        return digest(ast.dump(ast.parse(path.read_text(encoding='utf-8')), include_attributes=False).encode())
    with path.open(encoding='utf-8', newline='') as f:
        rows = [{k: v for k, v in r.items() if k != 'latency_ms'} for r in csv.DictReader(f)]
    return digest(canonical(rows))

def selected_documents(documents, seed, rate):
    """Stratified nested selection; actual counts accompany nominal rates."""
    chosen = set()
    for package in sorted({d['package'] for d in documents}):
        ids = sorted(d['id'] for d in documents if d['package'] == package)
        random.Random(f'm5-metadata-v1:{seed}:{package}').shuffle(ids)
        count = math.floor(len(ids) * rate + 0.5)
        chosen.update(ids[:count])
    return chosen

def admit(mode, original, selected, scenario):
    if mode == 'unconstrained':
        return True
    if not selected:
        return original
    if scenario == 'missing':
        return False
    if scenario == 'flipped':
        return not original
    raise ValueError(scenario)

def hits_for(ranked, task, mode, eligibility, selected, scenario):
    return [doc_id for doc_id in ranked if admit(mode,
        eligibility[(task['id'], mode, doc_id)], doc_id in selected, scenario)][:3]

def score(hits, gold, original_valid, gold_eligible):
    rank = hits.index(gold) + 1 if gold in hits else 0
    return {'top1': int(bool(hits) and hits[0] == gold), 'recall3': int(rank > 0),
            'mrr3': 1 / rank if rank else 0.0, 'abstained': int(not hits),
            'author_label_violation': int(bool(hits) and not original_valid[hits[0]]),
            'gold_eligible': int(gold_eligible)}

def percentile(values, p):
    values = sorted(values)
    position = (len(values) - 1) * p
    lower = math.floor(position)
    upper = math.ceil(position)
    return values[lower] + (values[upper] - values[lower]) * (position - lower)

def write_csv(path, rows):
    with path.open('x', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def check_baseline(actual, archived):
    if set(actual) != set(archived):
        raise ValueError('Baseline identity mismatch; do not run stress experiments')
    for key, row in actual.items():
        old = archived[key]
        if row['ranked_ids'] != old['ranked_ids']:
            raise ValueError(f'Baseline ranked-list mismatch: {key}')
        for new, previous in [('top1', 'top1_correct'), ('recall3', 'recall_at3'),
                              ('mrr3', 'mrr_at3'), ('abstained', 'abstained')]:
            if not math.isclose(row[new], float(old[previous]), abs_tol=1e-12):
                raise ValueError(f'Baseline metric mismatch: {key}, {new}')

def run(output):
    started_at = datetime.now(timezone.utc).isoformat()
    expected = json.loads((HERE / 'expected_inputs.json').read_text())
    for name, value in expected.items():
        if fingerprint(ROOT / name) != value:
            raise ValueError(f'Input differs from reviewed bundle: {name}')
    raw_hashes = {name: digest((ROOT / name).read_bytes()) for name in expected}
    sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'milestone3')]
    from retrieval import BM25
    from dense_retrieval import LSARetriever
    from api_compatibility import in_range, is_compatible
    docs = json.loads((ROOT / 'milestone3/documents.json').read_text())
    tasks = json.loads((ROOT / 'milestone3/tasks.json').read_text())
    if len(docs) != 39 or len(tasks) != 42:
        raise ValueError('Expected the frozen 39-document, 42-task study')
    by_id = {d['id']: d for d in docs}
    if len(by_id) != len(docs) or len({t['id'] for t in tasks}) != len(tasks):
        raise ValueError('Duplicate document/task IDs')
    for task in tasks:
        resolved = task['package_lock']['packages']['node_modules/' + task['package']]['version']
        if resolved != task['target_version'] or task['correct_doc_id'] not in by_id:
            raise ValueError('Invalid task version or gold ID')
    models = {}
    index_times = {}
    for name, constructor in [('bm25', lambda: BM25(docs)), ('lsa', lambda: LSARetriever(docs, dimensions=16))]:
        start = time.perf_counter_ns()
        models[name] = constructor()
        index_times[name] = (time.perf_counter_ns() - start) / 1e6
    ranked = {}
    eligible = {}
    valid = {}
    for task in tasks:
        pool = [i for i, d in enumerate(docs) if d['package'] == task['package']]
        valid[task['id']] = {docs[i]['id']: in_range(task['target_version'], docs[i]['valid_range']) for i in pool}
        for mode in MODES:
            for i in pool:
                eligible[(task['id'], mode, docs[i]['id'])] = is_compatible(docs[i], task['target_version'], mode)
        for name, model in models.items():
            ranked[(name, task['id'])] = [d['id'] for d, _ in model.rank(task['query'], pool)]
    baseline = {}
    for name in models:
        for mode in MODES:
            for task in tasks:
                hits = hits_for(ranked[name, task['id']], task, mode, eligible, set(), 'missing')
                row = score(hits, task['correct_doc_id'], valid[task['id']], eligible[task['id'], mode, task['correct_doc_id']])
                baseline[(task['id'], name + '_' + mode)] = {**row, 'ranked_ids': '|'.join(hits)}
    with (ROOT / 'milestone3/retrieval_results.csv').open(newline='') as f:
        archived_rows = list(csv.DictReader(f))
    archived = {(r['task_id'], r['method']): r for r in archived_rows}
    if len(archived) != len(archived_rows):
        raise ValueError('Duplicate archived baseline rows')
    check_baseline(baseline, archived)
    print('Baseline gate: all 252 task/method ranked lists and metrics matched.', flush=True)

    aggregates = defaultdict(list)
    draws = []
    with (output / 'trials.csv').open('x', encoding='utf-8', newline='') as f:
        writer = None
        for scenario in ('missing', 'flipped'):
            for rate in RATES:
                for seed in SEEDS:
                    selected = selected_documents(docs, seed, rate)
                    draws.append({'scenario': scenario, 'nominal_rate': rate, 'seed': seed,
                                  'selected_doc_ids': sorted(selected), 'realized_rate': len(selected)/len(docs)})
                    for name in models:
                        for mode in MODES:
                            for task in tasks:
                                hits = hits_for(ranked[name, task['id']], task, mode, eligible, selected, scenario)
                                gold = task['correct_doc_id']
                                gold_ok = admit(mode, eligible[task['id'], mode, gold], gold in selected, scenario)
                                metrics = score(hits, gold, valid[task['id']], gold_ok)
                                if mode == 'unconstrained' and '|'.join(hits) != baseline[task['id'], name+'_'+mode]['ranked_ids']:
                                    raise ValueError('Unfiltered ranking unexpectedly changed')
                                row = dict(scenario=scenario, nominal_rate=rate, realized_rate=len(selected)/len(docs),
                                    seed=seed, model=name, mode=mode, task_id=task['id'], package=task['package'],
                                    api_id=task['api_id'], task_type=task['task_type'], ranked_ids='|'.join(hits), **metrics)
                                if writer is None:
                                    writer=csv.DictWriter(f,fieldnames=list(row));writer.writeheader()
                                writer.writerow(row)
                                for subset in ('all', task['task_type']):
                                    aggregates[(scenario,rate,seed,name,mode,subset)].append(metrics)
    per_seed = []
    grouped = defaultdict(list)
    seed_scores = {}
    for key, values in sorted(aggregates.items()):
        scenario,rate,seed,name,mode,subset = key
        means = {m: statistics.mean(v[m] for v in values) for m in METRICS}
        seed_scores[key] = means
        row = dict(scenario=scenario,nominal_rate=rate,seed=seed,model=name,mode=mode,subset=subset,tasks=len(values),**means)
        per_seed.append(row)
        grouped[(scenario,rate,name,mode,subset)].append(row)
    summary=[]
    for key, values in sorted(grouped.items()):
        scenario,rate,name,mode,subset=key
        for metric in METRICS:
            numbers=[v[metric] for v in values]
            summary.append(dict(scenario=scenario,nominal_rate=rate,model=name,mode=mode,subset=subset,
                metric=metric,mean=statistics.mean(numbers),seed_p025=percentile(numbers,.025),
                seed_p975=percentile(numbers,.975),minimum=min(numbers),maximum=max(numbers)))
    paired=[]
    for key, exact in seed_scores.items():
        scenario,rate,seed,name,mode,subset=key
        if mode!='exact': continue
        ranged=seed_scores[(scenario,rate,seed,name,'range',subset)]
        paired.append(dict(scenario=scenario,nominal_rate=rate,seed=seed,model=name,subset=subset,
                           **{m:ranged[m]-exact[m] for m in METRICS}))
    write_csv(output/'per_seed.csv',per_seed)
    write_csv(output/'summary.csv',summary)
    write_csv(output/'paired_range_minus_exact.csv',paired)
    (output/'perturbations.json').write_text(json.dumps(draws,indent=2)+'\n')

    # Separate clean-query timings include scoring and filtering; stress scores use cached ranks.
    timings=[]
    conditions=[(n,m) for n in models for m in MODES]
    for repetition in range(-3,10):
        order=conditions.copy();random.Random(1000+repetition).shuffle(order)
        for name,mode in order:
            task_order=tasks.copy();random.Random(2000+repetition).shuffle(task_order)
            for task in task_order:
                pool=[i for i,d in enumerate(docs) if d['package']==task['package']]
                start=time.perf_counter_ns()
                scores=models[name].rank(task['query'],pool)
                hits=[d['id'] for d,_ in scores if eligible[task['id'],mode,d['id']]][:3]
                elapsed=(time.perf_counter_ns()-start)/1e6
                if '|'.join(hits)!=baseline[task['id'],name+'_'+mode]['ranked_ids']:
                    raise ValueError('Timing path changed retrieval results')
                if repetition>=0:
                    timings.append(dict(repetition=repetition,model=name,mode=mode,task_id=task['id'],latency_ms=elapsed))
    write_csv(output/'latency.csv',timings)
    timing_summary=[]
    for name,mode in conditions:
        values=[r['latency_ms'] for r in timings if r['model']==name and r['mode']==mode]
        timing_summary.append(dict(model=name,mode=mode,queries=len(values),median_ms=statistics.median(values),
                                   p95_ms=percentile(values,.95),index_build_ms_single_observation=index_times[name]))
    write_csv(output/'latency_summary.csv',timing_summary)
    if any(digest((ROOT/n).read_bytes())!=v for n,v in raw_hashes.items()):
        raise ValueError('Input files changed during experiment')
    manifest={'status':'complete','experiment':'metadata-decision-stress-v1','model_api_calls':0,
        'started_at_utc':started_at,'completed_at_utc':datetime.now(timezone.utc).isoformat(),
        'tasks':42,'documents':39,'api_families':21,'trial_rows':40320,'seeds':list(SEEDS),
        'baseline_rows_matched':252,'python':sys.version,'platform':platform.platform(),
        'dependencies':{n:importlib.metadata.version(n) for n in ('numpy','scikit-learn','scipy')},
        'inputs_sha256':raw_hashes,'patch_sha256':{p.name:digest(p.read_bytes()) for p in HERE.iterdir() if p.is_file()},
        'outputs_sha256':{p.name:digest(p.read_bytes()) for p in output.iterdir() if p.is_file()},
        'interpretation':'Exploratory synthetic metadata stress; seed intervals are not population confidence intervals. Original author ranges are not independent ground truth.'}
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Complete: 40,320 scored rows; 2,520 measured timing queries; no input files changed.')
    for row in summary:
        if row['subset']=='all' and row['metric']=='top1' and row['model']=='bm25':
            print(f"{row['scenario']:7} {row['nominal_rate']:.0%} {row['mode']:13} Top1={row['mean']:.4f}")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    output=args.output.resolve()
    output.mkdir(parents=True,exist_ok=False)
    try:
        run(output)
    except Exception as error:
        (output/'FAILED.json').write_text(json.dumps({'status':'failed','error':str(error),'type':type(error).__name__},indent=2)+'\n')
        raise

if __name__=='__main__':main()
