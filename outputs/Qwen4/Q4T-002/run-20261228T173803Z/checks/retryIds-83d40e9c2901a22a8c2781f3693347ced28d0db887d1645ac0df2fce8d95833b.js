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