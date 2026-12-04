'use strict';

const assert = require('node:assert/strict');
const {test} = require('node:test');
const path = require('node:path');
const {createRequire} = require('node:module');
const createComparison = require('./reference.cjs');

function verify(factory, library) {
  let calls = 0;
  const wrappedLibrary = {
    isAfter(...args) {
      calls++;
      return library.isAfter(...args);
    }
  };
  const compare = factory(wrappedLibrary);
  const first = new Date('2020-02-29T12:00:00Z');
  const second = new Date('2020-02-28T12:00:00Z');

  // Missing arguments must be rejected BEFORE calling date-fns.
  assert.throws(() => compare(), TypeError);
  assert.equal(calls, 0);
  assert.throws(() => compare(first), TypeError);
  assert.equal(calls, 0);

  const cases = [
    [first, second, true],
    [second, first, false],
    [first, new Date(first.getTime()), false],
    // Different written offsets, identical instant:
    [first, new Date('2020-02-29T07:00:00-05:00'), false],
    [new Date(first.getTime() + 1), first, true],
    [first, new Date(first.getTime() + 1), false]
  ];

  for (const [a, b, expected] of cases) {
    const before = [a.getTime(), b.getTime()];
    const previousCalls = calls;
    assert.equal(compare(a, b), expected);
    assert.equal(calls, previousCalls + 1, 'Must use date-fns');
    assert.deepEqual([a.getTime(), b.getTime()], before);
  }
}

for (const version of ['1.30.1', '2.0.0', '2.0.1']) {
  const folder = path.resolve(__dirname, '../date_fns/packages', version);
  const requirePinned = createRequire(path.join(folder, 'package.json'));
  const installed = requirePinned('date-fns/package.json');
  assert.equal(installed.version, version);
  const library = requirePinned('date-fns');

  test(`${version}: reference satisfies comparison contract`, () => {
    verify(createComparison, library);
  });

  test(`${version}: detects missing explicit argument guard`, () => {
    const unguarded = lib => function(first, second) {
      return lib.isAfter(first, second);
    };
    assert.throws(() => verify(unguarded, library), assert.AssertionError);
  });

  test(`${version}: detects equality incorrectly accepted`, () => {
    const nonStrict = lib => function(first, second) {
      if (arguments.length < 2) throw new TypeError('Missing argument');
      return lib.isAfter(first, second) ||
        first.getTime() === second.getTime();
    };
    assert.throws(() => verify(nonStrict, library), assert.AssertionError);
  });
}
