// The offline cache (sw.js): registered once the first view is up, so it never slows the first load; on lite once the
// campus round the visitor is in, since the worker's own download (7 MB) takes the slow wire from what is in view.
// A page never waits for it and never reloads for it: what opens is the newest release (sw.js `openPage`).
// ?sw=0 unregisters it and deletes its caches on this device. docs/areas/loading.md "Offline cache".

// bytes of the campus's model files kept on the device (Bloomfield and the kit have a budget of their own, sw.js ELSE_BUDGET). All that one visit loads has to fit (75 to 90 MB on a phone; on full 100 MB as the campus opens, and all of models/main but the phone's own files, 198 MB on 26 December 2026, for who goes everywhere): the worker drops what came first,
// the land and the last detail levels, and without those a visit offline has holes
export const MODEL_BUDGET = { lite: 100e6, full: 200e6 };

/** The addresses of the model files that this device keeps, and that a fetch of this page gets from there: none where the worker does not run. */
export async function keptFiles() {
  if (!navigator.serviceWorker?.controller || !await caches.has('models')) return new Set();
  return new Set((await (await caches.open('models')).keys()).map(r => r.url));
}

/** The worker keeps control of this page after unregistering: it stops storing first. */
async function switchOff(sw) {
  const c = sw.controller;
  if (c) { const ch = new MessageChannel(); await new Promise(done => { ch.port1.onmessage = done; c.postMessage({ type: 'off' }, [ch.port2]); setTimeout(done, 2000); }); ch.port1.close(); }
  for (const r of await sw.getRegistrations()) await r.unregister();
  for (const n of await globalThis.caches?.keys() ?? []) await caches.delete(n);
}

/** Resolves at once: no start waits for the cache. */
export async function startOffline(app, params) {
  const sw = navigator.serviceWorker;
  if (!sw) return;
  if (params.get('sw') === '0') { switchOff(sw).catch(e => console.warn('offline cache not removed', e)); return; }
  const budget = () => ({ type: 'budget', bytes: MODEL_BUDGET[app.world.profile] ?? MODEL_BUDGET.lite });
  // model files this page loaded before the worker controlled it (the first visit): the worker stores them too
  const seen = () => ({ type: 'seen', urls: performance.getEntriesByType('resource').map(r => r.name).filter(u => u.includes('/models/')) });
  performance.setResourceTimingBufferSize?.(2000); // the default 250 entries run out before the first tiles are in
  const offReady = app.on('scene:ready', () => { offReady(); if (app.world.profile !== 'lite') register(); });
  const offComplete = app.on('scene:complete', () => { offComplete(); register(); });
  const offTown = app.on('town:complete', () => { offTown(); register(); }); // a visit that begins in the town: the campus comes only with the way back
  let registered = false;
  function register() {
    if (registered) return;
    registered = true;
    sw.register('./sw.js').then(() => sw.ready).then(reg => {
      reg.active.postMessage(budget());
      reg.active.postMessage(seen());
      reg.active.postMessage({ type: 'keep' }); // the newest release, whole, for a start without a network
      app.on('profile', () => reg.active?.postMessage(budget()));
      // tiles that arrived between this message and the worker taking control of the page
      sw.addEventListener('controllerchange', () => sw.controller?.postMessage(seen()), { once: true });
    }).catch(e => console.warn('offline cache not available', e));
  }
}
