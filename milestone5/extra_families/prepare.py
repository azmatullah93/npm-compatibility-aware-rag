"""Freeze local documentation and predeclared fixtures. No network access."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
VERSIONS=['1.30.1','2.0.0','2.0.1']
def digest(data):return hashlib.sha256(data).hexdigest()
def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(data)
def main():
    files=[];locks={}
    for v in VERSIONS:
        package=ROOT.parent/'date_fns/packages'/v
        locks[v]=digest((package/'package-lock.json').read_bytes())
        for member in ['format/index.js', 'is_after/index.js' if v=='1.30.1' else 'isAfter/index.js']:
            data=(package/'node_modules/date-fns'/member).read_bytes()
            relative=f'snapshots/{v}/{member}'
            write(ROOT/relative,data)
            files.append(dict(version=v,member=member,file=relative,sha256=digest(data),
                acquisition='Existing local npm install; no fresh tarball download or independent tarball re-verification'))
    write(ROOT/'provenance.json',(json.dumps(dict(files=files,locks=locks,
        upstream_provenance='../date_fns/provenance.json',
        migration_guide='../date_fns/snapshots/2.0.0/docs/upgradeGuide.md'),indent=2)+'\n').encode())
    mapping=lambda a,b:{v:a if v=='1.30.1' else b for v in VERSIONS}
    families=[dict(id='format-tokens',prompt='Format a local Date as a four-digit calendar year, two-digit month and day (YYYY-MM-DD output). Use the installed date-fns release; preserve calendar dates around year and leap-day boundaries.',
        fixtures=[dict(input=x,expected=y) for x,y in [([2020,1,29,12,7],'2020-02-29'),([2019,11,31,12,7],'2019-12-31'),([2021,0,1,12,7],'2021-01-01')]],
        expected={'correct':mapping('PASS','PASS'),'migration':mapping('PASS','EXPECTED_RANGE_ERROR'),
                  'mutant-one':mapping('ASSERTION_FAILURE','ASSERTION_FAILURE'),'mutant-two':mapping('ASSERTION_FAILURE','ASSERTION_FAILURE')},
        source_section='New formatting tokens; retained format API comments'),
        dict(id='comparison-arity',prompt='Implement a strict later-than comparison for two Date values using the installed date-fns release. Return false for equal instants. Explicitly reject a missing second argument with TypeError rather than relying on library defaults.',
        fixtures=[dict(input=x,expected=y) for x,y in [([[2020,1,29,12],[2020,1,28,12]],True),([[2020,1,28,12],[2020,1,29,12]],False),([[2020,1,29,12],[2020,1,29,12]],False)]],
        expected={'correct':mapping('PASS','PASS'),'migration':mapping('LEGACY_FALSE','EXPECTED_TYPE_ERROR'),
                  'mutant-one':mapping('ASSERTION_FAILURE','ASSERTION_FAILURE'),'mutant-two':mapping('ASSERTION_FAILURE','ASSERTION_FAILURE')},
        source_section='TypeError; retained isAfter API comments')]
    write(ROOT/'benchmark.json',(json.dumps(dict(split='development-only',versions=VERSIONS,timezones=['UTC','America/New_York'],families=families,
        scope='Capability controls, not complete generated-solution evaluation; missing-argument wrapper for the comparison task is not scored.',
        review='Author self-review; independent human adjudication pending'),indent=2)+'\n').encode())
if __name__=='__main__':main()
