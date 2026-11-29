'use strict';
// Trusted fixtures only. No candidate loader, model calls, or pilot writes.
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {createRequire} = require('node:module');
const {once} = require('node:events');
const hash = x => crypto.createHash('sha256').update(x).digest('hex');
const versions = ['4.21.2', '5.1.0'];

async function exercise(express, method, mutation = 'none') {
  const app = express();
  try {
    app[method]('/items/:id', (req, res) => res.status(mutation === 'wrong-status' ? 200 : 204).end());
  } catch (error) {
    if (method === 'del' && typeof app.del === 'undefined' && error instanceof TypeError)
      return {status: 'API_UNAVAILABLE', error: error.message};
    throw error;
  }
  const server = app.listen(0, '127.0.0.1');
  try {
    await once(server, 'listening');
    const base = 'http://127.0.0.1:' + server.address().port;
    const observations = [];
    for (const [verb, url, expected] of [['DELETE','/items/7',204], ['DELETE','/items/abc',204], ['GET','/items/7',404], ['DELETE','/other',404]]) {
      const response = await fetch(base + url, {method: verb, signal: AbortSignal.timeout(4000)});
      const body = await response.text();
      observations.push({verb, url, expected, observed: response.status, body_bytes: Buffer.byteLength(body)});
    }
    return {status: observations.every(x => x.observed === x.expected && (x.expected !== 204 || x.body_bytes === 0)) ? 'PASS' : 'ASSERTION_FAILURE', observations};
  } finally {
    await new Promise((resolve, reject) => server.close(e => e ? reject(e) : resolve()));
  }
}

async function run(workspaces, output) {
  if (fs.existsSync(output)) throw Error('Refusing to overwrite evidence: ' + output);
  const report = {kind: 'trusted-control-validation-not-model-results', timestamp: new Date().toISOString(),
    node: process.version, platform: process.platform, runner_sha256: hash(fs.readFileSync(__filename)), releases: [], rows: []};
  for (const version of versions) {
    const folder = path.resolve(workspaces, 'express-' + version.replaceAll('.', '_'));
    const requirePinned = createRequire(path.join(folder, 'package.json'));
    const installed = requirePinned('express/package.json');
    if (installed.version !== version) throw Error('Wrong installed release');
    const lock = fs.readFileSync(path.join(folder, 'package-lock.json'));
    if (JSON.parse(lock).packages['node_modules/express'].version !== version) throw Error('Wrong lock release');
    report.releases.push({version, lock_sha256: hash(lock), application_sha256: hash(fs.readFileSync(path.join(folder, 'node_modules/express/lib/application.js')))});
    const express = requirePinned('express');
    for (const [id, method, mutation, expected] of [
      ['legacy', 'del', 'none', version === '4.21.2' ? 'PASS' : 'API_UNAVAILABLE'],
      ['stable', 'delete', 'none', 'PASS'],
      ['wrong-status', 'delete', 'wrong-status', 'ASSERTION_FAILURE'],
      ['wrong-verb', 'get', 'none', 'ASSERTION_FAILURE']]) {
      const actual = await exercise(express, method, mutation);
      report.rows.push({id, version, method, expected, ...actual, matched: actual.status === expected});
    }
  }
  report.passed = report.rows.every(x => x.matched);
  fs.writeFileSync(output, JSON.stringify(report, null, 2) + '\n', {flag: 'wx'});
  console.log(JSON.stringify({controls: report.rows.length, matched: report.rows.filter(x=>x.matched).length, output}));
  if (!report.passed) process.exitCode = 1;
}
if (require.main === module) {
  if (process.argv.length !== 4) throw Error('Usage: node milestone5/run_controls.cjs WORKSPACES OUTPUT.json');
  run(process.argv[2], process.argv[3]).catch(e => {console.error(e); process.exitCode = 1;});
}
module.exports = {exercise};
