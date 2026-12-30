function unpack(s) {
  let i = 0;
  let result = '';
  while (i < s.length) {
    if (i + 1 >= s.length || s[i] < '1' || s[i] > '9') return null;
    const count = s.charCodeAt(i) - 48;
    let repeat;
    if (i + 2 < s.length && s[i + 1] >= '0' && s[i + 1] <= '9') {
      repeat = count * 10 + (s.charCodeAt(i + 1) - 48);
      i += 2;
    } else {
      repeat = count;
      i += 1;
    }
    if (i >= s.length || s[i] < 'a' || s[i] > 'z') return null;
    result += s[i].repeat(repeat);
    i += 1;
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
