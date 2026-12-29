function retryIds(events) {
  const lastStatus = new Map();
  const firstSeen = [];
  for (const [id, status] of events) {
    if (!lastStatus.has(id)) {
      firstSeen.push(id);
    }
    lastStatus.set(id, status);
  }
  return firstSeen.filter(id => lastStatus.get(id) === 'fail');
}