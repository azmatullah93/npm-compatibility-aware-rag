'use strict';

// Trusted reference for the three benchmark releases only.
module.exports = function createFormatter(dateFns, version) {
  const tokens = {
    '1.30.1': 'YYYY-MM-DD',
    '2.0.0': 'yyyy-MM-dd',
    '2.0.1': 'yyyy-MM-dd'
  };
  if (!Object.hasOwn(tokens, version)) {
    throw new Error('Untested release: ' + version);
  }
  return function formatCalendarDate(date) {
    return dateFns.format(date, tokens[version]);
  };
};
