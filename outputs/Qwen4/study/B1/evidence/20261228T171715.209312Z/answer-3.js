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
