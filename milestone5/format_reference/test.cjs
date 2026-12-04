'use strict';

const assert = require('node:assert/strict');
const {test} = require('node:test');
const path = require('node:path');
const {createRequire} = require('node:module');
const createFormatter = require('./reference.cjs');

function verify(factory, library, version) {
  let calls = 0;
  const format = factory({
    format(...args) {
      calls++;
      return library.format(...args);
    }
  }, version);

  // Local Date construction; fixed calendar expectations.
  const fixtures = [
    [[2020, 1, 29, 12, 7], '2020-02-29'],
    [[2019, 11, 31, 12, 7], '2019-12-31'],
    [[2021, 0, 1, 12, 7], '2021-01-01'],
    [[2018, 11, 31, 12, 7], '2018-12-31'],
    [[2020, 2, 8, 0, 7], '2020-03-08']
  ];

  for (const [parts, expected] of fixtures) {
    const date = new Date(...parts);
    const before = date.getTime();
    const previousCalls = calls;
    assert.equal(format(date), expected);
    assert.equal(calls, previousCalls + 1, 'Must use date-fns');
    assert.equal(date.getTime(), before, 'Must preserve input');
  }
}

for (const version of ['1.30.1', '2.0.0', '2.0.1']) {
  const folder = path.resolve(__dirname, '../date_fns/packages', version);
  const requirePinned = createRequire(path.join(folder, 'package.json'));
  assert.equal(requirePinned('date-fns/package.json').version, version);
  const library = requirePinned('date-fns');

  test(`${version}: reference satisfies formatting contract`, () => {
    verify(createFormatter, library, version);
  });

  test(`${version}: detects minutes used instead of month`, () => {
    const wrongMonth = (lib, release) => date =>
      lib.format(date, release === '1.30.1' ? 'YYYY-mm-DD' : 'yyyy-mm-dd');
    assert.throws(
      () => verify(wrongMonth, library, version),
      assert.AssertionError
    );
  });

  test(`${version}: detects constant output`, () => {
    const constant = (lib, release) => date => {
      lib.format(date, release === '1.30.1' ? 'YYYY-MM-DD' : 'yyyy-MM-dd');
      return '2020-02-29';
    };
    assert.throws(
      () => verify(constant, library, version),
      assert.AssertionError
    );
  });
}
