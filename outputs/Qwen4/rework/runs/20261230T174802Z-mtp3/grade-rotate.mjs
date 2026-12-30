function rotate(grid) {
  if (!grid || grid.length === 0 || grid[0].length === 0) return [];
  const rows = grid.length;
  const cols = grid[0].length;
  const result = [];
  for (let c = 0; c < cols; c++) {
    const row = [];
    for (let r = rows - 1; r >= 0; r--) {
      row.push(grid[r][c]);
    }
    result.push(row);
  }
  return result;
}

import {deepStrictEqual as verifyQ4T} from 'node:assert';
function freezeQ4T(x){if(Array.isArray(x)){x.forEach(freezeQ4T);Object.freeze(x)}}
const casesQ4T=[[[[]], []], [[[[], []]], []], [[[[1]]], [[1]]], [[[[1, 2, 3]]], [[1], [2], [3]]], [[[[1], [2]]], [[2, 1]]], [[[[1, 2], [3, 4]]], [[3, 1], [4, 2]]], [[[[1, 2, 3], [4, 5, 6]]], [[4, 1], [5, 2], [6, 3]]], [[[[0, -1], [2, 3], [4, 5]]], [[4, 2, 0], [5, 3, -1]]]];
let hitsQ4T=0;
for(const [args,expected] of casesQ4T){
 freezeQ4T(args);
 try { verifyQ4T(rotate(...args),expected);hitsQ4T++ }
 catch(err){console.error(JSON.stringify(args),err.message)}
}
console.log(hitsQ4T+'/'+casesQ4T.length+' passed');
if(hitsQ4T!==casesQ4T.length)process.exitCode=1;
