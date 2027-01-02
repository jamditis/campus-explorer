// The offline cache (sw.js): registered once the first view is up, so it never slows the first load; on lite once the
// campus round the visitor is in, since the worker's own download (7 MB) takes the slow wire from what is in view.
// ?sw=0 unregisters it and deletes its caches on this device. docs/STATE-MACHINES.md "Offline cache".

// bytes of the campus's model files kept on the device (Bloomfield and the kit have a budget of their own, sw.js ELSE_BUDGET). All that one visit loads has to fit (75 to 90 MB on a phone; on full 100 MB as the campus opens, and all of models/main but the phone's own files, 198 MB on 26 December 2026, for who goes everywhere): the worker drops what came first,
// the land and the last detail levels, and without those a visit offline has holes
export const MODEL_BUDGET = { lite: 100e6, full: 200e6 };

export const ASK_MS = 2500; // how long a start waits for the answer whether there is a new version
export const INSTALL_MS = 15000; // and how long for that version's changed files; after either it goes on with the stored one
const TAKEOVER_MS = 3000; // after the page's load: a new version that has not taken over by then waits for the next start

const within = (promise, ms) => Promise.race([promise, new Promise(done => setTimeout(done, ms))]);
/**
 * A new version, if there is one, stored and waiting. The stored code would draw the models of the new version, which
 * it does not know: on 23 December 2026 the rows of trees before New York stood as dark slabs on the first visit after
 * a deploy.
 */
async function askForNew(reg) {
  if (!reg.installing) await within(reg.update().catch(() => {}), ASK_MS); // no network: go on with what is stored
  const next = reg.installing;
  if (next) await within(new Promise(done => next.addEventListener('statechange', () => { if (next.state !== 'installing') done(); })), INSTALL_MS);
}

/** The addresses of the model files that this device keeps, and that a fetch of this page gets from there: none where the worker does not run. */
export async function keptFiles() {
  if (!navigator.serviceWorker?.controller || !await caches.has('models')) return new Set();
  return new Set((await (await caches.open('models')).keys()).map(r => r.url));
}

/** For the page after the reload: how long the loading screen has run and what was chosen on it, so that it goes on there (the first script of index.html). */
function carryOn(app) {
  if (!app.covered) return; // the campus is in view: the page starts anew
  const ran = document.querySelector('.load-body')?.getAnimations?.()[0]?.currentTime ?? 0;
  try { sessionStorage.setItem('campus-reload', JSON.stringify({ ran: Math.round(ran), way: window.campusAsked, day: window.campusDay })); } catch { /* storage is off: the words come a second time */ }
}

/** Resolves when the campus may start loading: at once, or after a new version took over (then the page reloads). */
export async function startOffline(app, params) {
  const sw = navigator.serviceWorker;
  if (!sw) return;
  if (params.get('sw') === '0') {
    // the worker keeps control of this page after unregistering: it stops storing first
    const c = sw.controller;
    if (c) await new Promise(done => { const ch = new MessageChannel(); ch.port1.onmessage = done; c.postMessage({ type: 'off' }, [ch.port2]); setTimeout(done, 2000); });
    for (const r of await sw.getRegistrations()) await r.unregister();
    for (const n of await globalThis.caches?.keys() ?? []) await caches.delete(n);
    return;
  }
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
      app.on('profile', () => reg.active?.postMessage(budget()));
      // tiles that arrived between this message and the worker taking control of the page
      sw.addEventListener('controllerchange', () => sw.controller?.postMessage(seen()), { once: true });
    }).catch(e => console.warn('offline cache not available', e));
  }
  // A new version takes over now, before the campus loads: the old worker must
  // have no requests in flight to hand over, and a loading page would keep it busy. Then one reload.
  // Chrome stops the old worker to switch once this page has loaded; a request that reaches it before the stop ends
  // starts it again, and the switch can then wait minutes. So the campus waits from `load`, not from now.
  const r = await sw.getRegistration().catch(() => null);
  if (!r || !sw.controller) return;
  if (!r.waiting) await askForNew(r);
  if (!r.waiting) return;
  await new Promise(done => {
    // written as the page goes, not as the reload is asked for: until the next page answers, this one is in view and its words still come
    sw.addEventListener('controllerchange', () => { addEventListener('pagehide', () => carryOn(app), { once: true }); location.reload(); }, { once: true });
    r.waiting.postMessage({ type: 'activate' });
    const wait = () => setTimeout(done, TAKEOVER_MS);
    if (document.readyState === 'complete') wait(); else addEventListener('load', wait, { once: true });
  });
}
