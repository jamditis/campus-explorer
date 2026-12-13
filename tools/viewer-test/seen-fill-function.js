const seenFills = new Map();
async function seedSeenModel(models, url) {
  if (stopped()) return;
  const pending = seenFills.get(url);
  if (pending) return pending;
  const work = (async () => {
    if (await models.match(url) || stopped()) return;
    await fetchAndStore(new Request(url));
  })();
  seenFills.set(url, work);
  try { await work; }
  finally { seenFills.delete(url); }
}
