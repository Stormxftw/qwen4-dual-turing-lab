function unpack(s) {
  if (s === '') return '';
  let result = '';
  let i = 0;
  while (i < s.length) {
    if (i >= s.length - 1) return null;
    if (s[i] < '1' || s[i] > '9') return null;
    let count = (s.charCodeAt(i) - 48) * 10;
    i++;
    if (i < s.length && s[i] >= '0' && s[i] <= '9') {
      count += s.charCodeAt(i) - 48;
      i++;
    }
    if (count < 1 || count > 99) return null;
    if (i >= s.length || s[i] < 'a' || s[i] > 'z') return null;
    for (let j = 0; j < count; j++) result += s[i];
    i++;
  }
  return result;
}

import {deepStrictEqual as verifyQ4T} from 'node:assert';
function freezeQ4T(x){if(Array.isArray(x)){x.forEach(freezeQ4T);Object.freeze(x)}}
const casesQ4T=[[[""], ""], [["1a2b"], "abb"], [["12z"], "zzzzzzzzzzzz"], [["99a1z"], "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaz"], [["0b"], null], [["01a"], null], [["100x"], null], [["2b3"], null], [["3A"], null], [["1a\n"], null], [["aa"], null], [["2a1a"], "aaa"]];
let hitsQ4T=0;
for(const [args,expected] of casesQ4T){
 freezeQ4T(args);
 try { verifyQ4T(unpack(...args),expected);hitsQ4T++ }
 catch(err){console.error(JSON.stringify(args),err.message)}
}
console.log(hitsQ4T+'/'+casesQ4T.length+' passed');
if(hitsQ4T!==casesQ4T.length)process.exitCode=1;
