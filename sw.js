// Service worker: a second visit starts from this device, offline or on weak campus wifi. docs/STATE-MACHINES.md
// "Offline cache" has the states and the update flow.
// - The app shell (every served file outside models/, but the ending pictures of the trip film, viewer/ending-*.webp:
//   only a long download shows them) is stored once per shell version, all or nothing, at install.
//   tools/web-export/site.sh writes SHELL (each file with a hash of what is in it) and BUILD (a hash of all of them),
//   so a deploy that changes only models keeps this worker; one that changes the shell installs a new worker, which
//   downloads the changed files, takes the others from the stored shell, and waits. A page that starts asks for it, has
//   it take over and reloads once, before anything is drawn: old code never draws new models.
// - Model files the visitor loads are kept up to a byte budget, least recently used first out: one for the campus (the
//   page sends it: smaller in the lite profile) and one for all else, so that no place takes the room of the other. Files
//   under tex/ and geo/ and addresses with ?v=HASH never change; the other model files keep their names across exports,
//   so a stored copy is shown and fetched again in the background.
// - KILL true (a deploy of this file) takes over like a new version, deletes every cache and unregisters; a page
//   that registers it again gets the same, so it stays gone until KILL is false.
const BUILD = 'dev';
const SHELL = {};
const KILL = false;

const SHELL_CACHE = `shell-${BUILD}`, MODELS = 'models', META = 'models-meta';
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
// never start the worker: Chrome downloads an install icon just after a page loads, the moment it stops the old worker
// for an update, and a request then starts that worker again; the switch then waits for Chrome's 5-minute limit
const BROWSER_FILES = ['manifest.webmanifest', 'favicon.svg', 'icon-192.png', 'icon-512.png', 'apple-touch-icon.png'];
// what the first paint shows: a browser with static routes takes these from the shell's cache itself, and they do not wait for the worker
// to start or behind the scripts, which the page asks for at the same moment
const FIRST = ['style.css', 'viewer/crest.svg', 'viewer/poster-*.webp', 'viewer/place-*.webp'];
const rel = url => (url.pathname.startsWith(scope.pathname) ? url.pathname.slice(scope.pathname.length) : null);

// ---- the app shell ----
const HASH = 'x-hash';
/** The hash site.sh gives a file: the first 12 hex digits of its SHA-256. */
const hashOf = async body => [...new Uint8Array(await crypto.subtle.digest('SHA-256', body))].slice(0, 6).map(b => b.toString(16).padStart(2, '0')).join('');
/**
 * Every file of SHELL into this version's cache: one that a stored shell holds with the same hash is copied, the others
 * come from the server. One that fails, or that is not the file SHELL names (a deploy half way out), fails the install;
 * the browser tries again at the next visit.
 */
async function storeShell() {
  const to = await caches.open(SHELL_CACHE), older = (await caches.keys()).filter(n => n.startsWith('shell-') && n !== SHELL_CACHE);
  const stored = await Promise.all(older.map(n => caches.open(n)));
  await Promise.all(Object.entries(SHELL).map(async ([file, hash]) => {
    for (const c of stored) {
      const hit = await c.match(file);
      if (hit?.headers.get(HASH) === hash) return to.put(file, hit);
    }
    // no-cache: revalidate with the server, so a copy in the HTTP cache from the last version cannot slip in
    const res = await fetch(new Request(file, { cache: 'no-cache' }));
    if (!res.ok) throw new Error(`${file}: ${res.status}`);
    const body = await res.arrayBuffer();
    if (await hashOf(body) !== hash) throw new Error(`${file} is not of this version`);
    const headers = new Headers(res.headers); headers.set(HASH, hash);
    return to.put(file, new Response(body, { headers }));
  }));
}

self.addEventListener('install', e => {
  if (KILL) { self.skipWaiting(); return; }
  if (e.addRoutes && self.URLPattern) {
    const route = source => f => ({ condition: { urlPattern: new URLPattern({ pathname: scope.pathname + f }) }, source });
    const routes = [...BROWSER_FILES.map(route('network')), ...(BUILD === 'dev' ? [] : FIRST.map(route({ cacheName: SHELL_CACHE })))]; // not in that cache: the network
    e.waitUntil(e.addRoutes(routes).catch(() => {})); // a browser without static routes runs the fetch handler instead
  }
  e.waitUntil(storeShell());
  if (BUILD === 'dev') self.skipWaiting(); // an unbuilt checkout: nothing to keep consistent
});

self.addEventListener('activate', e => e.waitUntil((async () => {
  const names = await caches.keys();
  if (KILL) {
    await Promise.all(names.map(n => caches.delete(n)));
    await self.registration.unregister(); // open pages carry on from the network; no reload, which would register it again
    return;
  }
  await Promise.all(names.filter(n => n.startsWith('shell-') && n !== SHELL_CACHE).map(n => caches.delete(n)));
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
    e.respondWith(BUILD === 'dev' ? fetch(req) : caches.match('./index.html', { cacheName: SHELL_CACHE }).then(hit => hit ?? fetch(req)));
  } else if (path === MANIFEST) {
    e.respondWith(manifest(e));
  } else if (path.startsWith('models/')) {
    e.respondWith(model(e));
  } else if (BUILD === 'dev') {
    // an unbuilt checkout has no shell list, and its files change under the developer: network first, kept for offline
    e.respondWith(fetch(req).then(res => {
      if (res.ok) e.waitUntil(caches.open(SHELL_CACHE).then(c => c.put(req, res.clone())));
      return res;
    }, () => caches.match(req, { cacheName: SHELL_CACHE, ignoreSearch: true })));
  } else {
    // by the name without its search part, as it is stored: with `ignoreSearch` Chrome reads every entry of the cache for each of the page's 200 files
    e.respondWith(caches.match(url.origin + url.pathname, { cacheName: SHELL_CACHE }).then(hit => hit ?? fetch(req)));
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
    self.skipWaiting(); // a page starting up found this worker waiting (viewer/offline.js)
  } else if (stopped()) {
    // a page that this worker took over while it ran sends `seen` and `budget` again: opening a cache for them would
    // bring back a cache the kill switch deleted
  } else if (d?.type === 'budget') {
    budget = d.bytes;
    e.waitUntil(write(async () => (await caches.open(META)).put(BUDGET_KEY, new Response(String(budget)))).then(trim));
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
