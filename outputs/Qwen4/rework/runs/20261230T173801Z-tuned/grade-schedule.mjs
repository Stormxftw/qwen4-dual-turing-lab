function findFreeSlots(bookings, dayStart, dayEnd, minimumLength) {
  if (dayEnd <= dayStart) return [];

  const valid = [];
  for (let i = 0; i < bookings.length; i++) {
    const b = bookings[i];
    if (Array.isArray(b) && b.length >= 2 && b[0] < b[1]) {
      valid.push([b[0], b[1]]);
    }
  }

  valid.sort((a, b) => a[0] - b[0] || a[1] - b[1]);

  const merged = [];
  for (let i = 0; i < valid.length; i++) {
    if (merged.length === 0 || valid[i][0] > merged[merged.length - 1][1]) {
      merged.push([valid[i][0], valid[i][1]]);
    } else {
      merged[merged.length - 1][1] = Math.max(merged[merged.length - 1][1], valid[i][1]);
    }
  }

  const free = [];
  let cursor = dayStart;
  for (let i = 0; i < merged.length; i++) {
    const bs = Math.max(merged[i][0], dayStart);
    const be = Math.min(merged[i][1], dayEnd);
    if (bs >= dayEnd) break;
    if (cursor < bs) {
      if (bs - cursor >= minimumLength) {
        free.push([cursor, bs]);
      }
    }
    cursor = Math.max(cursor, be);
  }
  if (cursor < dayEnd && dayEnd - cursor >= minimumLength) {
    free.push([cursor, dayEnd]);
  }

  return free;
}

import assert from 'node:assert/strict';
const cases = [
    ['empty day', [], 0, 60, 0, [[0, 60]]],
    ['overlaps and touching', [[30, 50], [10, 20], [18, 30], [40, 45]], 0, 60, 0, [[0, 10], [50, 60]]],
    ['clipped ends and short gaps', [[-20, 10], [20, 30], [40, 100]], 0, 60, 11, []],
    ['inclusive minimum', [[20, 30], [0, 10]], 0, 40, 10, [[10, 20], [30, 40]]],
    ['out of range and invalid bookings', [[62, 70], [28, 27], [-5, 0], [12, 12], [30, 40]], 0, 60, 0, [[0, 30], [40, 60]]],
    ['fully booked', [[60, 120], [0, 60]], 10, 100, 0, []],
    ['reversed day', [[0, 60]], 20, 10, 0, []],
    ['duplicates and nested booking', [[30, 50], [10, 40], [10, 40], [20, 30]], 0, 60, 5, [[0, 10], [50, 60]]],
];
let passed = 0;
for (const [name, bookings, start, end, minimum, expected] of cases) {
    for (const booking of bookings) Object.freeze(booking);
    Object.freeze(bookings);
    try {
        assert.deepEqual(findFreeSlots(bookings, start, end, minimum), expected);
        console.log(`PASS ${name}`);
        passed++;
    } catch (error) {
        console.log(`FAIL ${name} ${error.message}`);
    }
}
console.log(`${passed}/${cases.length} passed`);
process.exitCode = passed === cases.length ? 0 : 1;
