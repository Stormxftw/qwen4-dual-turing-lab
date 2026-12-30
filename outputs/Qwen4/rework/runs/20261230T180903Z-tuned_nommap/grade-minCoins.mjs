function minCoins(coins, total) {
  const dp = new Array(total + 1).fill(Infinity);
  dp[0] = 0;
  for (let i = 1; i <= total; i++) {
    for (let j = 0; j < coins.length; j++) {
      if (coins[j] <= i && dp[i - coins[j]] + 1 < dp[i]) {
        dp[i] = dp[i - coins[j]] + 1;
      }
    }
  }
  return dp[total] === Infinity ? -1 : dp[total];
}

import {deepStrictEqual as verifyQ4T} from 'node:assert';
function freezeQ4T(x){if(Array.isArray(x)){x.forEach(freezeQ4T);Object.freeze(x)}}
const casesQ4T=[[[[], 0], 0], [[[], 2], -1], [[[4, 1, 3], 6], 2], [[[2, 4], 3], -1], [[[2, 2, 5], 11], 4], [[[7], 21], 3], [[[3, 7], 0], 0], [[[9, 6, 5, 1], 11], 2]];
let hitsQ4T=0;
for(const [args,expected] of casesQ4T){
 freezeQ4T(args);
 try { verifyQ4T(minCoins(...args),expected);hitsQ4T++ }
 catch(err){console.error(JSON.stringify(args),err.message)}
}
console.log(hitsQ4T+'/'+casesQ4T.length+' passed');
if(hitsQ4T!==casesQ4T.length)process.exitCode=1;
