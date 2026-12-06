'use strict';
// Only fixed, human-authored fixtures. Never loads generated candidates.
const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict');
const [pkgRoot, protocolFile]=process.argv.slice(2);
const protocol=JSON.parse(fs.readFileSync(protocolFile));
const rows=[];
function check(lib, doc, mutant=false) {
  const fn=lib[doc.api];
  if(typeof fn!=='function') return 'UNAVAILABLE';
  const date=(day)=>new Date(2020,1,day,12);
  if(doc.family==='within') {
    for(const [day,want] of [[27,false],[28,true],[29,true],[30,true],[31,false]]) {
      const args=[date(day),date(28),date(30)], before=args.map(Number);
      const got=mutant?false:doc.api==='isWithinRange'?fn(...args):fn(args[0],{start:args[1],end:args[2]});
      assert.equal(got,want); assert.deepEqual(args.map(Number),before);
    }
  } else if(doc.family==='days') {
    for(const [a,b,want] of [[28,30,[[2020,2,28],[2020,2,29],[2020,3,1]]],[29,29,[[2020,2,29]]]]) {
      const start=date(a),end=date(b),before=[+start,+end];
      const got=mutant?[]:doc.api==='eachDay'?fn(start,end):fn({start,end});
      assert.deepEqual(got.map(d=>[d.getFullYear(),d.getMonth()+1,d.getDate()]),want);
      assert.ok(got.every(d=>d.getHours()===0)); assert.deepEqual([+start,+end],before);
    }
  } else {
    for(const [day,want] of [[28,false],[29,true],[30,true],[31,false]]) {
      const input=date(day),before=+input;
      assert.equal(mutant?false:fn(input),want); assert.equal(+input,before);
    }
  }
  return 'PASS';
}
for(const version of protocol.versions) {
  const dir=path.resolve(pkgRoot,version,'node_modules/date-fns');
  assert.equal(JSON.parse(fs.readFileSync(path.join(dir,'package.json'))).version,version);
  const lib=require(dir);
  for(const doc of protocol.documents) {
    const expected=doc.valid_versions.includes(version)?'PASS':'UNAVAILABLE';
    let actual;
    try {actual=check(lib,doc);} catch(e) {actual='FAIL';}
    rows.push({doc_id:doc.id,version,timezone:process.env.TZ,expected,actual,kind:'api'});
    assert.equal(actual,expected,doc.id+' at '+version);
  }
  for(const family of ['within','days','weekend']) {
    const doc=protocol.documents.find(d=>d.family===family&&d.version===version);
    let rejected=false;
    try {check(lib,doc,true);} catch(e) {if(e.code==='ERR_ASSERTION') rejected=true; else throw e;}
    assert.ok(rejected,'Mutant survived: '+family);
    rows.push({family,version,timezone:process.env.TZ,kind:'mutant',expected:'REJECT',actual:'REJECT'});
  }
}
process.stdout.write(JSON.stringify(rows));
