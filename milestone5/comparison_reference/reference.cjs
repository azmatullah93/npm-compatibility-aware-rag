'use strict';

// Trusted reference implementation, not a model-generated result.
module.exports = function createComparison(dateFns) {
  return function isLater(first, second) {
    if (arguments.length < 2) {
      throw new TypeError('Two Date arguments are required');
    }
    return dateFns.isAfter(first, second);
  };
};
