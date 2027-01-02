// Service worker: a second visit starts from this device, offline or on weak campus wifi. docs/areas/loading.md
// "Offline cache" has the states and the flow of a new release.
// - The files of the page (every served file outside models/, but the ending pictures of the trip film, viewer/ending-*.webp:
//   only a long download shows them) are stored by name and hash. tools/web-export/site.sh writes the list of them,
//   shell.json: { file: hash }. This file names no release, so a release does not change the worker.
// - A page that opens is the newest: index.html and the list come from the network, and the page gets exactly the files of
//   that list, from the device where the hash is stored, else from the network. Without an answer in time it is the last
//   release that is stored whole. Once the page is in, it asks for the rest of the newest release (`keep`).
// - Model files the visitor loads are kept up to a byte budget, least recently used first out: one for the campus (the
//   page sends it: smaller in the lite profile) and one for all else, so that no place takes the room of the other. Files
//   under tex/ and geo/ and addresses with ?v=HASH never change; the other model files keep their names across exports,
//   so a stored copy is shown and fetched again in the background.
// - KILL true (a deploy of this file) takes over, deletes every cache and unregisters; a page that registers it again gets
//   the same, so it stays gone until KILL is false.
const KILL = false;

const SHELL = 'shell', MODELS = 'models', META = 'models-meta';
const LIST = 'shell.json', ANSWER_MS = 2000; // how long a page that opens waits for the newest release, where another one is stored
const SHOWN_KEY = './__shown', WHOLE_KEY = './__whole'; // lists: of the page that opened last, and of the newest release that is stored whole
const INDEX_KEY = './__models-index', BUDGET_KEY = './__models-budget';
const MANIFEST = 'models/main/manifest.json', MANIFEST_WAIT_MS = 4000;
const scope = new URL(self.registration.scope);
// a worker a newer one replaced (or a kill switch removed), one the page switched off (?sw=0), and the kill switch
// itself store nothing: their late writes would bring back caches
let off = KILL;
const stopped = () => off || self.serviceWorker?.state === 'redundant';
// every cache write runs through `write`, so `off` can wait for those in flight before the page deletes the caches
const writes = new Set();
function write(fn) {
  const p = (async () => { if (!stopped()) await fn(); })();
  writes.add(p); p.finally(() => writes.delete(p)).catch(() => {});
  return p;
}
const HASHED = /^models\/main\/(tex|geo)\//, CAMPUS = /^models\/main\//;
const CHECKED = 'x-checked'; // header of a stored file whose content has the hash of its ?v=: a worker before this one stored them unchecked
const ELSE_BUDGET = 60e6; // bytes for Bloomfield, its rooms and the kit of both places: 51 MB on 2 January 2027
const versionOf = url => /^[0-9a-f]{12}$/.exec(new URL(url).searchParams.get('v') ?? '')?.[0] ?? null;
/** Whether what is at `url` never changes: its name or its ?v= is the hash of it. */
const lasts = url => HASHED.test(rel(new URL(url)) ?? '') || versionOf(url) !== null;
const ofCampus = url => CAMPUS.test(rel(new URL(url)) ?? '');
// the files the browser asks for on its own (the web app manifest and its icons) go straight to the network, so they
// never start the worker: Chrome downloads an install icon just after a page loads, the moment it stops an old worker
// for a new one, and a request then starts that worker again; the switch then waits for Chrome's 5-minute limit
const BROWSER_FILES = ['manifest.webmanifest', 'favicon.svg', 'icon-192.png', 'icon-512.png', 'apple-touch-icon.png'];
const rel = url => (url.pathname.startsWith(scope.pathname) ? url.pathname.slice(scope.pathname.length) : null);

// ---- the files of the page ----
/** The hash site.sh gives a file: the first 12 hex digits of its SHA-256. */
const hashOf = async body => [...new Uint8Array(await crypto.subtle.digest('SHA-256', body))].slice(0, 6).map(b => b.toString(16).padStart(2, '0')).join('');
const placeOf = (file, hash) => `${scope.href}${file}?hash=${hash}`;
const stored = async key => (await caches.match(key, { cacheName: META }))?.json();
let shown, asking = null; // shown: the list of the page that opened last; null for one that came without it (a first visit, a checkout without the site build)
const listShown = async () => (shown !== undefined ? shown : await (asking ??= stored(SHOWN_KEY).then(list => { if (shown === undefined) shown = list ?? null; return shown; })));
// for some seconds after a release the server gives files of the one before beside new ones (seen on January 2, 2027; 11 s later all were new): ask again until they fit
const AGAIN_MS = 1000, TRIES = 12;
async function fitting(get) {
  for (let n = 1; ; n++) { const got = await get(); if (got) return got; if (n === TRIES) throw new Error('a release half way out'); await new Promise(done => setTimeout(done, AGAIN_MS)); }
}
const ask = (file, how) => fetch(new Request(scope.href + file, { cache: 'no-cache', ...how })); // the browser may hold that of an earlier release
/** The newest release: { list, page }, page as { body, headers }. It fails without a network, and when the page and the list do not get to be of one release. */
const newest = () => fitting(async () => {
  const [page, answer] = await Promise.all([ask(''), ask(LIST)]); if (!page.ok) throw new Error(`no page: ${page.status}`);
  const body = await page.arrayBuffer();
  if (answer.status === 404) return { list: null, page: { body, headers: page.headers } }; // a checkout
  if (!answer.ok) throw new Error(`no list: ${answer.status}`);
  const list = await answer.json(); return await hashOf(body) === list['index.html'] && { list, page: { body, headers: page.headers } };
});
const answerOf = ({ body, headers }) => new Response(body, { headers });
async function openPage(e) {
  const show = list => { shown = list; e.waitUntil(write(async () => (await caches.open(META)).put(SHOWN_KEY, new Response(JSON.stringify(list)))).catch(() => {})); };
  const net = newest().catch(() => null), whole = await stored(WHOLE_KEY);
  const kept = whole && await caches.match(placeOf('index.html', whole['index.html']), { cacheName: SHELL });
  const now = await (kept ? Promise.race([net, new Promise(done => setTimeout(done, ANSWER_MS))]) : net);
  if (now) { show(now.list); return answerOf(now.page); }
  if (kept) { show(whole); return kept; }
  show(null); return fetch(e.request);
}
/** A file of a release from the network, as { body, headers }. It fails when what comes stays another: a newer release has it. */
const bring = (file, hash, how) => fitting(async () => { const res = await ask(file, how), body = await res.arrayBuffer(); return res.status === 200 && await hashOf(body) === hash && { body, headers: res.headers }; });
const keepFile = (file, hash, came) => write(async () => (await caches.open(SHELL)).put(placeOf(file, hash), answerOf(came)));
async function fileOf(e, file) {
  const hash = (await listShown())?.[file]; if (!hash) return fetch(e.request);
  const hit = await caches.match(placeOf(file, hash), { cacheName: SHELL }); if (hit) return hit;
  const came = await bring(file, hash).catch(() => null); if (!came) return fetch(e.request); // its file may still do
  e.waitUntil(keepFile(file, hash, came).catch(() => {}));
  return answerOf(came);
}
/** The whole newest release on this device, six files at a time; then those of earlier ones go, but not what the page in view is of. What came stays when one fails: the next visit goes on from there. */
let keeping = null;
const keepRelease = () => (keeping ??= bringRelease().finally(() => { keeping = null; }));
async function bringRelease() {
  const { list, page } = await newest(); if (!list || stopped()) return;
  const cache = await caches.open(SHELL), here = new Set((await cache.keys()).map(r => r.url)), all = Object.entries(list), left = all.filter(([file, hash]) => !here.has(placeOf(file, hash)));
  const lane = async () => { for (let next; (next = left.pop()) && !stopped();) { const [file, hash] = next; await keepFile(file, hash, file === 'index.html' ? page : await bring(file, hash, { priority: 'low' })); } };
  await Promise.all(Array.from({ length: 6 }, lane)); if (stopped()) return;
  await write(async () => (await caches.open(META)).put(WHOLE_KEY, new Response(JSON.stringify(list))));
  const wanted = new Set([list, await listShown() ?? {}].flatMap(l => Object.entries(l)).map(([file, hash]) => placeOf(file, hash)));
  await write(() => Promise.all([...here].filter(url => !wanted.has(url)).map(url => cache.delete(url))));
}

// until January 2, 2027 a worker stored each release in a cache of its own (shell-BUILD), and its page reloads when a new worker takes over, which it asks for itself
const before = name => name.startsWith('shell-');
self.addEventListener('install', e => {
  if (KILL) { self.skipWaiting(); return; }
  if (e.addRoutes && self.URLPattern) e.waitUntil(e.addRoutes(BROWSER_FILES.map(f => ({ condition: { urlPattern: new URLPattern({ pathname: scope.pathname + f }) }, source: 'network' }))).catch(() => {})); // a browser without static routes runs the fetch handler instead
  e.waitUntil(caches.keys().then(names => { if (!names.some(before)) self.skipWaiting(); }));
});

self.addEventListener('activate', e => e.waitUntil((async () => {
  const names = await caches.keys();
  if (KILL) {
    await Promise.all(names.map(n => caches.delete(n)));
    await self.registration.unregister(); // open pages carry on from the network; no reload, which would register it again
    return;
  }
  await Promise.all(names.filter(before).map(n => caches.delete(n)));
  await self.clients.claim(); // the first visit's later tiles are stored too
})()));

// ---- model files: least recently used out past the budget ----
let index = null, indexing = null, budget = 100e6, saveTimer = 0; // index: url -> [bytes, last used ms]
const loadIndex = () => (indexing ??= readIndex());
async function readIndex() {
  const meta = await caches.open(META), models = await caches.open(MODELS);
  const saved = await meta.match(INDEX_KEY), b = await meta.match(BUDGET_KEY);
  if (b) budget = Number(await b.text()) || budget;
  const map = new Map(saved ? Object.entries(await saved.json()) : []);
  // the index is saved a moment after a change, so a stopped worker can leave it behind the cache: the cache wins
  const keys = new Set((await models.keys()).map(r => r.url));
  for (const k of map.keys()) if (!keys.has(k)) map.delete(k);
  for (const k of keys) if (!map.has(k)) map.set(k, [Number((await models.match(k))?.headers.get('x-bytes')) || 0, 0]);
  return (index = map);
}
function saveIndex() {
  clearTimeout(saveTimer);
  saveTimer = setTimeout(async () => {
    await write(async () => (await caches.open(META)).put(INDEX_KEY, new Response(JSON.stringify(Object.fromEntries(index)))));
  }, 2000);
}
/** The urls to drop, oldest use first, until the total is at most `keep` bytes. */
function overBudget(map, keep) {
  let total = 0; for (const [b] of map.values()) total += b;
  const out = [];
  for (const [url, [b]] of [...map].sort((x, y) => x[1][1] - y[1][1])) { if (total <= keep) break; out.push(url); total -= b; }
  return out;
}
/** The stored addresses of the same file with another ?v=. */
const earlier = (map, url) => [...map.keys()].filter(u => u !== url && u.split('?')[0] === url.split('?')[0]);
async function trim() {
  const map = await loadIndex(), models = await caches.open(MODELS), part = campus => new Map([...map].filter(([url]) => ofCampus(url) === campus));
  for (const url of [...overBudget(part(true), budget), ...overBudget(part(false), ELSE_BUDGET)]) { map.delete(url); await models.delete(url); }
  saveIndex();
}
async function forget(url) {
  await (await caches.open(MODELS)).delete(url);
  (await loadIndex()).delete(url); saveIndex();
}
async function touch(url) { const map = await loadIndex(); const e = map.get(url); if (e) { e[1] = Date.now(); saveIndex(); } }
async function store(req, res) {
  const body = await res.arrayBuffer(), version = versionOf(req.url);
  if (version && await hashOf(body) !== version) { await forget(req.url); return; } // a release half way out gave another version: shown, not kept
  if (body.byteLength > (ofCampus(req.url) ? budget : ELSE_BUDGET)) { await forget(req.url); return; } // never fits: no copy, not even an old one
  const headers = new Headers(res.headers); headers.set('x-bytes', String(body.byteLength)); if (version) headers.set(CHECKED, '1');
  await write(async () => (await caches.open(MODELS)).put(req.url, new Response(body, { status: res.status, statusText: res.statusText, headers })));
  if (stopped()) return;
  const map = await loadIndex(); map.set(req.url, [body.byteLength, Date.now()]);
  if (version) for (const url of earlier(map, req.url)) await forget(url);
  await trim();
}
async function fetchAndStore(req) {
  const res = await fetch(req.url);
  if (res.ok) await store(req, res.clone());
  return res;
}
// asks with the stored copy's ETag: an unchanged file costs a 304, never a second download
async function refresh(req, stored) {
  const tag = stored.headers.get('etag');
  const res = await fetch(req.url, { cache: 'no-store', headers: tag ? { 'if-none-match': tag } : {} });
  if (res.status === 200) await store(req, res);
}
async function model(e) {
  const hit = await caches.match(e.request.url, { cacheName: MODELS });
  if (hit) {
    e.waitUntil(touch(e.request.url));
    if (!lasts(e.request.url)) e.waitUntil(refresh(e.request, hit).catch(() => {})); // shown now, fresh next time
    else if (versionOf(e.request.url) && !hit.headers.has(CHECKED)) e.waitUntil(store(e.request, hit.clone()).catch(() => {})); // stays if it is right, else it is asked for next time
    return hit;
  }
  const res = await fetch(e.request);
  if (res.ok && res.status === 200) e.waitUntil(store(e.request, res.clone()).catch(() => {}));
  return res;
}
// The manifest names every tile: from the network when it answers well in time, else the stored copy. A changed
// manifest (its build time aside) is a new export: the stored model files whose names stay across exports go, so a
// tile never meets the shared files (tex/, geo/: content-hash names) of another export; those stay, and so does what has ?v=.
// what identifies the models of a manifest: all of it but the time the site was built (`exported`)
function modelVersion(text) {
  try { const m = JSON.parse(text); delete m.exported; return JSON.stringify(m); } catch { return text; }
}
async function adopt(res) {
  const text = await res.text();
  await write(async () => {
    const meta = await caches.open(META), old = await meta.match(MANIFEST);
    if (old && modelVersion(await old.text()) !== modelVersion(text)) {
      const models = await caches.open(MODELS), map = await loadIndex();
      for (const req of await models.keys()) {
        if (lasts(req.url)) continue;
        await models.delete(req); map.delete(req.url);
      }
      saveIndex();
    }
    await meta.put(MANIFEST, new Response(text, { headers: res.headers }));
  });
}
async function manifest(e) {
  let failed = null;
  const net = fetch(e.request.url, { cache: 'no-cache' }).then(async res => {
    if (!res.ok) { failed = res; return null; }
    await adopt(res.clone()).catch(() => {}); // storing it is best effort: the page gets it either way
    return res;
  }, () => null);
  const first = await Promise.race([net, new Promise(r => setTimeout(r, MANIFEST_WAIT_MS))]);
  if (first) return first;
  return (await caches.match(MANIFEST, { cacheName: META })) ?? (await net) ?? failed ?? Response.error();
}

// ---- requests ----
self.addEventListener('fetch', e => {
  const req = e.request, url = new URL(req.url);
  if (KILL || off || req.method !== 'GET' || url.origin !== scope.origin) return;
  const path = rel(url);
  if (path === null) return;
  if (req.mode === 'navigate') {
    if (path === '' || path === 'index.html') e.respondWith(openPage(e));
  } else if (path === MANIFEST) {
    e.respondWith(manifest(e));
  } else if (path.startsWith('models/')) {
    e.respondWith(model(e));
  } else if (path !== LIST) {
    e.respondWith(fileOf(e, path)); // by the name without its search part
  }
});

// The ready and controllerchange reports can overlap while copying the same file.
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

// the page sends its budget, and the model files it loaded before this worker controlled it (the first visit's
// first tiles): those come from the browser's HTTP cache, in the order the page loaded them
self.addEventListener('message', e => {
  const d = e.data;
  if (d?.type === 'off') {
    off = true; // no new writes; the page clears the caches and unregisters once those in flight are done
    e.waitUntil(Promise.allSettled([...writes]).then(() => e.ports[0]?.postMessage('off')));
  } else if (d?.type === 'activate') {
    self.skipWaiting(); // a page of a release before January 2, 2027 found this worker waiting
  } else if (stopped()) {
    // a page that this worker took over while it ran sends `seen` and `budget` again: opening a cache for them would
    // bring back a cache the kill switch deleted
  } else if (d?.type === 'budget') {
    budget = d.bytes;
    e.waitUntil(write(async () => (await caches.open(META)).put(BUDGET_KEY, new Response(String(budget)))).then(trim));
  } else if (d?.type === 'keep') {
    e.waitUntil(keepRelease().catch(() => {})); // no network, or a release half way out: the next visit asks again
  } else if (d?.type === 'seen') {
    e.waitUntil((async () => {
      const models = await caches.open(MODELS);
      for (const url of d.urls) {
        const path = rel(new URL(url));
        if (path === MANIFEST) {
          const res = await fetch(url).catch(() => null); // the browser asked with no-cache: this copy is current
          if (res?.ok) await adopt(res).catch(() => {});
          continue;
        }
        if (!path?.startsWith('models/')) continue;
        await seedSeenModel(models, url).catch(() => {});
      }
    })());
  }
});
