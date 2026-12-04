'use strict';
// Trusted local fixtures. No networking, model APIs, or generated source loading.
const fs=require('node:fs'), path=require('node:path'), cp=require('node:child_process');
const crypto=require('node:crypto');
const {createRequire}=require('node:module');
const hash=x=>crypto.createHash('sha256').update(x).digest('hex');
const versions=['1.30.1','2.0.0','2.0.1'];
const zones=['UTC','America/New_York'];
function test(fn, fixtures) {
  const observations=fixtures.map(({input,expected})=>{
    const actual=fn(input);
    return {input,expected,actual,passed:JSON.stringify(actual)===JSON.stringify(expected)};
  });
  return {status:observations.every(o=>o.passed)?'PASS':'ASSERTION_FAILURE',observations};
}
function worker() {
  const benchmark=JSON.parse(fs.readFileSync(path.join(__dirname,'benchmark.json')));
  const provenance=JSON.parse(fs.readFileSync(path.join(__dirname,'provenance.json')));
  const rows=[];
  for(const version of versions) {
    const folder=path.join(__dirname,'../date_fns/packages',version);
    const req=createRequire(path.join(folder,'package.json'));
    if(req('date-fns/package.json').version!==version) throw Error('Wrong installed version');
    if(hash(fs.readFileSync(path.join(folder,'package-lock.json')))!==provenance.locks[version]) throw Error('Changed lock');
    for(const source of provenance.files.filter(s=>s.version===version)) {
      if(hash(fs.readFileSync(path.join(folder,'node_modules/date-fns',source.member)))!==source.sha256) throw Error('Changed installed source');
    }
    const lib=req('date-fns'),old=version==='1.30.1';
    for(const family of benchmark.families) {
      const fixtures=family.fixtures;
      for(const id of ['correct','migration','mutant-one','mutant-two']) {
        let result;
        if(family.id==='format-tokens') {
          const format=id==='migration'?'YYYY-MM-DD':id==='mutant-one'?(old?'YYYY-mm-DD':'yyyy-mm-dd'):(old?'YYYY-MM-DD':'yyyy-MM-dd');
          if(id==='migration'&&!old) {
            const observations=fixtures.map(({input})=>{
              try {return {input,error:null,actual:lib.format(new Date(...input),format)};}
              catch(e) {if(!(e instanceof RangeError))throw e; return {input,error:e.name,message:e.message};}
            });
            result={status:observations.every(o=>o.error==='RangeError')?'EXPECTED_RANGE_ERROR':'ASSERTION_FAILURE',observations};
          } else result=test(input=>id==='mutant-two'?'2020-02-29':lib.format(new Date(...input),format),fixtures);
        } else {
          if(id==='migration') {
            const observations=fixtures.map(({input})=>{
              try{return {input,actual:lib.isAfter(new Date(...input[0])),error:null};}
              catch(e){if(!(e instanceof TypeError))throw e;return {input,error:e.name,message:e.message};}
            });
            result={status:observations.every(o=>old?o.error===null&&o.actual===false:o.error==='TypeError')?(old?'LEGACY_FALSE':'EXPECTED_TYPE_ERROR'):'ASSERTION_FAILURE',observations};
          } else result=test(input=>id==='mutant-two'?true:id==='mutant-one'?lib.isAfter(new Date(...input[1]),new Date(...input[0])):lib.isAfter(new Date(...input[0]),new Date(...input[1])),fixtures);
        }
        const expected=family.expected[id][version];
        rows.push({family:family.id,id,version,timezone:process.env.TZ,expected,...result,matched:result.status===expected});
      }
    }
  }
  return {timezone:process.env.TZ,resolved_timezone:Intl.DateTimeFormat().resolvedOptions().timeZone,rows};
}
if(process.argv[2]==='--worker')console.log(JSON.stringify(worker()));
else {
  if(process.argv.length!==3)throw Error('Usage: node milestone5/extra_families/run.cjs NEW_REPORT.json');
  const output=process.argv[2];
  if(fs.existsSync(output))throw Error('Refusing to overwrite evidence');
  const runs=zones.map(zone=>{
    const result=cp.spawnSync(process.execPath,[__filename,'--worker'],{env:{...process.env,TZ:zone},encoding:'utf8',timeout:30000});
    if(result.error||result.status!==0)throw Error('Infrastructure/fixture failure: '+(result.error||result.stderr));
    const run=JSON.parse(result.stdout);
    if(run.resolved_timezone!==zone)throw Error('Timezone mismatch');
    return run;
  });
  const report={kind:'trusted-development-controls-not-model-results',node:process.version,platform:process.platform,
    timestamp:new Date().toISOString(),runner_sha256:hash(fs.readFileSync(__filename)),
    benchmark_sha256:hash(fs.readFileSync(path.join(__dirname,'benchmark.json'))),runs};
  fs.writeFileSync(output,JSON.stringify(report,null,2)+'\n',{flag:'wx'});
  const rows=runs.flatMap(r=>r.rows);
  console.log(JSON.stringify({controls:rows.length,matched:rows.filter(r=>r.matched).length}));
  if(rows.some(r=>!r.matched))process.exitCode=1;
}
