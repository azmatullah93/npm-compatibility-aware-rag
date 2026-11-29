'use strict';
// Trusted fixtures only; no loading of model code and no network calls.
const fs = require('node:fs');
const path = require('node:path');
const cp = require('node:child_process');
const crypto = require('node:crypto');
const {createRequire} = require('node:module');
const root = __dirname;
const versions = ['1.30.1', '2.0.0', '2.0.1'];
const zones = ['UTC', 'America/New_York'];
const digest = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const fixtures = [
  ['2020-02-28', 1, [2020,2,29]], ['2020-02-29', 1, [2020,3,1]],
  ['2019-12-31', 1, [2020,1,1]], ['2020-03-01', -1, [2020,2,29]],
  ['2020-03-08', 1, [2020,3,9]] // DST boundary in New York
];
function parts(date) {return [date.getFullYear(),date.getMonth()+1,date.getDate(),date.getHours()];}
function probe(lib, id) {
  if (id === 'parse-iso' && typeof lib.parseISO !== 'function') return {status:'API_UNAVAILABLE', observations:[]};
  if (id === 'invalid-date') {
    const output = lib.addDays(new Date(NaN), 1);
    return {status: Number.isNaN(output.getTime()) ? 'INVALID_DATE' : 'ASSERTION_FAILURE', observations:[{invalid:Number.isNaN(output.getTime())}]};
  }
  const observations = fixtures.map(([text, amount, expected]) => {
    const [y,m,d] = text.split('-').map(Number);
    const input = id === 'legacy-string' ? text : id === 'parse-iso' ? lib.parseISO(text) : new Date(y,m-1,d,12);
    const before = input instanceof Date ? input.getTime() : null;
    const output = id === 'noop-mutant' ? input : lib.addDays(input, id === 'offset-mutant' ? amount+1 : amount);
    const unchanged = before === null || before === input.getTime();
    const want = [...expected, id === 'legacy-string' || id === 'parse-iso' ? 0 : 12];
    const actual = Number.isNaN(output.getTime()) ? null : parts(output);
    return {input:text, amount, expected:want, actual, input_unchanged:unchanged,
            passed:unchanged && JSON.stringify(actual) === JSON.stringify(want)};
  });
  const status = observations.every(x=>x.actual === null) ? 'INVALID_DATE' :
                 observations.every(x=>x.passed) ? 'PASS' : 'ASSERTION_FAILURE';
  return {status, observations};
}
function worker() {
  const rows = [], releases = [];
  for (const version of versions) {
    const folder = path.join(root,'packages',version);
    const req = createRequire(path.join(folder,'package.json'));
    if (req('date-fns/package.json').version !== version) throw Error('Installed release mismatch');
    const lock = fs.readFileSync(path.join(folder,'package-lock.json'));
    const entry = JSON.parse(lock).packages['node_modules/date-fns'];
    if (entry.version !== version || !entry.integrity) throw Error('Lock mismatch');
    const installedPath = path.join(folder,'node_modules/date-fns');
    const provenance = JSON.parse(fs.readFileSync(path.join(root,'provenance.json')));
    const source = provenance.releases.find(r=>r.version === version);
    if (entry.integrity !== source.integrity) throw Error('Install not bound to acquired archive');
    // Compare all retained historical docs/code/license bytes with the installed package.
    for (const file of source.files) {
      if (digest(fs.readFileSync(path.join(installedPath,file.member.replace('package/','')))) !== file.sha256)
        throw Error('Installed source differs: ' + file.member);
    }
    releases.push({version, lock_sha256:digest(lock), integrity:entry.integrity});
    const lib = req('date-fns');
    for (const id of ['legacy-string','date-object','parse-iso','invalid-date','offset-mutant','noop-mutant']) {
      const expected = id === 'invalid-date' ? 'INVALID_DATE' : id.endsWith('mutant') ? 'ASSERTION_FAILURE' :
        id === 'legacy-string' && version !== '1.30.1' ? 'INVALID_DATE' :
        id === 'parse-iso' && version === '1.30.1' ? 'API_UNAVAILABLE' : 'PASS';
      const observed = probe(lib,id);
      rows.push({id,version,timezone:process.env.TZ,expected,...observed,matched:expected === observed.status});
    }
  }
  return {timezone:process.env.TZ, resolved_timezone:Intl.DateTimeFormat().resolvedOptions().timeZone,releases,rows};
}
if (process.argv[2] === '--worker') {
  console.log(JSON.stringify(worker()));
} else {
  const output = process.argv[2];
  if (!output || process.argv.length !== 3) throw Error('Usage: node milestone5/date_fns/run_controls.cjs NEW_REPORT.json');
  if (fs.existsSync(output)) throw Error('Evidence output already exists');
  const runs = zones.map(zone => {
    const child = cp.spawnSync(process.execPath,[__filename,'--worker'], {env:{...process.env,TZ:zone},encoding:'utf8',timeout:30000,maxBuffer:2*1024*1024});
    if (child.error || child.status !== 0) throw Error('Infrastructure/fixture error: ' + (child.error || child.stderr));
    const result = JSON.parse(child.stdout);
    if (result.resolved_timezone !== zone) throw Error('Timezone not applied');
    return {...result,stderr:child.stderr};
  });
  const report = {kind:'trusted-control-validation-not-model-results',timestamp:new Date().toISOString(),
    node:process.version,platform:process.platform,runner_sha256:digest(fs.readFileSync(__filename)),
    benchmark_sha256:digest(fs.readFileSync(path.join(root,'benchmark.json'))),runs};
  report.passed = runs.every(r=>r.rows.every(x=>x.matched));
  fs.writeFileSync(output,JSON.stringify(report,null,2)+'\n',{flag:'wx'});
  console.log(JSON.stringify({controls:runs.flatMap(r=>r.rows).length,matched:runs.flatMap(r=>r.rows).filter(r=>r.matched).length,output}));
  if (!report.passed) process.exitCode=1;
}
