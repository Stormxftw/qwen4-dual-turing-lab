function retryIds(events) {
  const lastStatus = new Map();
  for (const [id, status] of events) {
    lastStatus.set(id, status);
  }
  const result = [];
  const seen = new Set();
  for (const [id] of events) {
    if (!seen.has(id) && lastStatus.get(id) === 'fail') {
      result.push(id);
      seen.add(id);
    }
  }
  return result;
}

import {deepStrictEqual as verifyQ4T} from 'node:assert';
function freezeQ4T(x){if(Array.isArray(x)){x.forEach(freezeQ4T);Object.freeze(x)}}
const casesQ4T=[[[[]], []], [[[["a", "fail"]]], ["a"]], [[[["a", "fail"], ["a", "ok"]]], []], [[[["x", "ok"], ["y", "fail"], ["x", "fail"]]], ["x", "y"]], [[[["9", "fail"], ["1", "fail"], ["9", "fail"]]], ["9", "1"]], [[[["__proto__", "fail"], ["", "fail"]]], ["__proto__", ""]], [[[["a", "ok"], ["b", "ok"]]], []], [[[["f", "fail"], ["g", "fail"], ["f", "ok"], ["f", "fail"]]], ["f", "g"]]];
let hitsQ4T=0;
for(const [args,expected] of casesQ4T){
 freezeQ4T(args);
 try { verifyQ4T(retryIds(...args),expected);hitsQ4T++ }
 catch(err){console.error(JSON.stringify(args),err.message)}
}
console.log(hitsQ4T+'/'+casesQ4T.length+' passed');
if(hitsQ4T!==casesQ4T.length)process.exitCode=1;
