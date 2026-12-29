function retryIds(events) {
  const seen = new Map();
  for (const [id, status] of events) {
    if (!seen.has(id)) {
      seen.set(id, status);
    } else {
      seen.set(id, status);
    }
  }
  const result = [];
  for (const [id, status] of seen) {
    if (status === 'fail') {
      result.push(id);
    }
  }
  return result;
}