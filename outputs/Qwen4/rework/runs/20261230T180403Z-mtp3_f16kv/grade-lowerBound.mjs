function lowerBound(a, x) {
  let lo = 0;
  let hi = a.length;
  while (lo < hi) {
    const mid = (lo + hi) >>> 1;
    if (a[mid] < x) {
      lo = mid + 1;
    } else {
      hi = mid;
    }
  }
  return lo;
}

import {deepStrictEqual as verifyQ4T} from 'node:assert';
function freezeQ4T(x){if(Array.isArray(x)){x.forEach(freezeQ4T);Object.freeze(x)}}
const casesQ4T=[[[[], 0], 0], [[[1], 1], 0], [[[1, 2, 2, 2, 4], 2], 1], [[[-4, -2, 0], -3], 1], [[[1, 2], 4], 2], [[[0, 0], -1], 0], [[[3, 6, 9], 8], 2], [[[1, 1, 1], 2], 3]];
let hitsQ4T=0;
for(const [args,expected] of casesQ4T){
 freezeQ4T(args);
 try { verifyQ4T(lowerBound(...args),expected);hitsQ4T++ }
 catch(err){console.error(JSON.stringify(args),err.message)}
}
console.log(hitsQ4T+'/'+casesQ4T.length+' passed');
if(hitsQ4T!==casesQ4T.length)process.exitCode=1;
